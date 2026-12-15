"""Fábrica: funcionalidades en lenguaje natural -> aplicación probada y lista para desplegar.

    python harness/orquestador.py --entrada funcionalidades.md --salida apps/mi-app

Cada etapa la hace un agente y la aprueba una compuerta determinista. Si la compuerta falla, el
agente recibe los errores y corrige, con un número limitado de intentos. Sale con código 0 solo si
cada criterio de aceptación quedó demostrado por una prueba.
"""

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import compuertas as c
from agentes import AgenteClaude, AgenteSimulado, FalloAgente

ESQUEMA_REVISION = json.loads((c.HARNESS / "revision_schema.json").read_text(encoding="utf-8"))
INTENTOS_SPEC = 3
INTENTOS_QA = 3
INTENTOS_IMPLEMENTACION = 4
INTENTOS_CORRECCION = 2
RONDAS_REVISION = 2
MAX_PEDIDO = 12_000


class CompuertaCerrada(RuntimeError):
    """Una etapa no se aprobó y se agotaron los intentos."""


def lista(errores: list[str]) -> str:
    return "\n".join(f"- {e}" for e in errores)


class Fabrica:
    def __init__(self, pedido: str, trabajo: Path, agente):
        self.pedido = c.numerar(pedido)
        if not self.pedido:
            raise CompuertaCerrada("El pedido no contiene ninguna funcionalidad")
        if len(pedido) > MAX_PEDIDO:
            raise CompuertaCerrada(f"El pedido supera los {MAX_PEDIDO} caracteres")
        self.trabajo, self.agente = trabajo, agente
        self.spec: dict = {}
        self.corrida: c.Corrida | None = None
        self.revision: dict = {}
        self.bitacora: list[dict] = []
        self.inicio = time.monotonic()

    def anotar(self, etapa: str, intento: int, errores: list[str]) -> None:
        segundos = round(time.monotonic() - self.inicio)
        self.bitacora.append({
            "etapa": etapa,
            "intento": intento,
            "ok": not errores,
            "errores": [e[:2000] for e in errores],
            "segundos": segundos,
            "costo_usd": round(self.agente.costo, 4),
        })
        estado = f"{len(errores)} error(es)" if errores else "pasa"
        print(f"[{segundos:>5}s] {etapa} (intento {intento}): {estado}", flush=True)
        for e in errores:
            print("        " + e[:1500].replace("\n", "\n        "), flush=True)

    # 1. Lenguaje natural -> spec
    def especificar(self) -> None:
        numeradas = "\n".join(f"{i}. {linea}" for i, linea in enumerate(self.pedido, 1))
        prompt = f"Escribe la spec de la aplicación que pide el usuario.\n\n<pedido>\n{numeradas}\n</pedido>"
        sesion = None
        for intento in range(1, INTENTOS_SPEC + 1):
            r = self.agente.ejecutar("especificador", prompt, c.ESQUEMA_SPEC, sesion)
            sesion = r.sesion
            errores = (
                c.validar_spec(r.datos, len(self.pedido)) if r.datos else ["No entregaste la spec estructurada"]
            )
            self.anotar("Spec", intento, errores)
            if not errores:
                self.guardar_spec(r.datos)
                return
            prompt = f"La spec no pasó la validación. Corrige y entrégala completa:\n{lista(errores)}"
        raise CompuertaCerrada("No se obtuvo una spec válida")

    def guardar_spec(self, spec: dict) -> None:
        self.spec = spec
        carpeta = self.trabajo / "specs"
        carpeta.mkdir(exist_ok=True)
        (carpeta / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        (carpeta / "spec.md").write_text(c.spec_a_markdown(spec, self.pedido), encoding="utf-8")

    # 2. Spec -> pruebas que fallan
    def escribir_pruebas(self, prompt: str, etapa: str) -> None:
        candado = c.Candado(self.trabajo, "qa")
        sesion = None
        for intento in range(1, INTENTOS_QA + 1):
            sesion = self.agente.ejecutar("qa", prompt, sesion=sesion).sesion
            candado.verificar()
            errores = c.validar_trazabilidad(self.trabajo, self.spec) or c.fase_roja(self.trabajo, self.spec)
            self.anotar(etapa, intento, errores)
            if not errores:
                return
            prompt = f"Las pruebas no pasaron la compuerta. Corrígelas:\n{lista(errores)}"
        raise CompuertaCerrada("No se obtuvieron pruebas de aceptación válidas")

    # 3. Pruebas -> código que las pasa
    def implementar(
        self, prompt: str, intentos: int, sesion: str | None = None
    ) -> tuple[list[str], str | None, str]:
        """Devuelve (errores pendientes, sesión, última explicación del agente)."""
        candado = c.Candado(self.trabajo, "implementador")
        fallos: list[str] = []
        explicacion = ""
        for intento in range(1, intentos + 1):
            r = self.agente.ejecutar("implementador", prompt, sesion=sesion)
            sesion, explicacion = r.sesion, r.texto
            alterados = candado.verificar()  # antes de probar: se evalúa con los archivos originales
            fallos, self.corrida = c.validar_implementacion(self.trabajo, self.spec)
            self.anotar("Implementación y QA", intento, fallos)
            if not fallos:
                break
            prompt = f"La verificación del harness encontró esto. Corrígelo:\n{lista(alterados + fallos)}"
        return fallos, sesion, explicacion

    def construir(self) -> str | None:
        fallos, sesion, explicacion = self.implementar(
            "Implementa la aplicación de specs/spec.md hasta que pasen todas las pruebas.",
            INTENTOS_IMPLEMENTACION,
        )
        if fallos:
            # Puede que la prueba esté mal y no el código: QA lo decide con la spec en la mano.
            self.escribir_pruebas(
                "El implementador no logra pasar algunas pruebas. Compara cada fallo con specs/spec.md. "
                "Corrige solo las pruebas que contradicen la spec o exigen algo que no dice; las que son "
                "correctas déjalas intactas, aunque fallen.\n\n"
                f"Fallos:\n{lista(fallos)[-10000:]}\n\nExplicación del implementador:\n{explicacion[-3000:]}",
                "Arbitraje de pruebas",
            )
            fallos, sesion, _ = self.implementar(
                "QA revisó las pruebas contra la spec. Vuelve a leerlas y termina la implementación.",
                INTENTOS_CORRECCION,
                sesion,
            )
        if fallos:
            raise CompuertaCerrada("La implementación no pasa las pruebas de aceptación")
        return sesion

    # 4. Revisión independiente
    def revisar(self, sesion: str | None) -> None:
        for ronda in range(1, RONDAS_REVISION + 1):
            r = self.agente.ejecutar(
                "revisor", "Revisa la aplicación de app/ contra specs/spec.md.", ESQUEMA_REVISION
            )
            if not r.datos:
                raise CompuertaCerrada("El revisor no entregó su informe")
            self.revision = r.datos
            graves = [
                f"{h['archivo']}: {h['problema']} Escenario: {h['escenario']}"
                for h in r.datos["hallazgos"]
                if h["severidad"] == "bloqueante"
            ]
            self.anotar("Revisión", ronda, graves)
            if not graves:
                return
            if ronda < RONDAS_REVISION:
                fallos, sesion, _ = self.implementar(
                    "Un revisor independiente encontró estos problemas. Comprueba cada uno y corrígelo sin "
                    f"romper las pruebas:\n{lista(graves)}",
                    INTENTOS_CORRECCION,
                    sesion,
                )
                if fallos:
                    raise CompuertaCerrada("Las correcciones de la revisión rompieron las pruebas")
        raise CompuertaCerrada("Quedan problemas bloqueantes tras la revisión")

    def correr(self) -> None:
        self.especificar()
        self.escribir_pruebas("Escribe las pruebas de aceptación de specs/spec.md.", "Pruebas (fase roja)")
        self.revisar(self.construir())

    def informe(self, fallo: str | None) -> str:
        minutos = (time.monotonic() - self.inicio) / 60
        s = [f"# Informe de fabricación: {self.spec.get('nombre', 'sin spec')}", ""]
        s.append(f"**Resultado:** {'❌ ' + fallo if fallo else '✅ lista para desplegar'}  ")
        s.append(f"**Costo estimado de IA:** US$ {self.agente.costo:.2f} · **Duración:** {minutos:.1f} min")
        if self.spec.get("no_cubiertas"):
            s += ["", "## Lo que no se construyó", ""]
            s += [f"- «{self.pedido[n['numero'] - 1]}»: {n['motivo']}" for n in self.spec["no_cubiertas"]]
        if self.spec and self.corrida:
            resultados = self.corrida.por_criterio()
            s += ["", "## Criterios de aceptación", ""]
            s += ["| Criterio | Resultado esperado | Pruebas | Estado |", "|---|---|---|---|"]
            for i, criterio in c.criterios(self.spec).items():
                r = resultados.get(i, [])
                ok = bool(r) and all(paso for _, paso in r)
                esperado = criterio["entonces"].replace("|", "/")
                s.append(f"| {i} ({criterio['via']}) | {esperado} | {len(r)} | {'✅' if ok else '❌'} |")
        s += ["", "## Etapas", ""]
        s += ["| Etapa | Intento | Resultado | Segundo | US$ acumulado |", "|---|---|---|---|---|"]
        for b in self.bitacora:
            resultado = "✅" if b["ok"] else f"🔁 {len(b['errores'])} error(es)"
            s.append(f"| {b['etapa']} | {b['intento']} | {resultado} | {b['segundos']} | {b['costo_usd']:.2f} |")
        if self.revision:
            s += ["", "## Revisión independiente", "", self.revision["resumen"], ""]
            s += [f"- **{h['severidad']}** · `{h['archivo']}`: {h['problema']}" for h in self.revision["hallazgos"]]
        return "\n".join(s) + "\n"

    def evidencia(self, fallo: str | None) -> dict:
        return {
            "ok": fallo is None,
            "fallo": fallo,
            "nombre": self.spec.get("nombre"),
            "slug": self.spec.get("slug"),
            "costo_usd": round(self.agente.costo, 4),
            "pedido": self.pedido,
            "etapas": self.bitacora,
            "revision": self.revision,
            "pruebas": self.corrida.pruebas if self.corrida else {},
        }


def fabricar(pedido: str, salida: Path, crear_agente) -> str | None:
    """Corre la fábrica y deja el resultado en `salida`. Devuelve el motivo del fallo, o None."""
    fallo = fabrica = None
    # Se trabaja fuera del repositorio para que los agentes no vean ni el harness ni otras apps.
    with tempfile.TemporaryDirectory(prefix="fabrica-", ignore_cleanup_errors=True) as tmp:
        trabajo = Path(tmp).resolve() / "app"
        shutil.copytree(c.PLANTILLA, trabajo, ignore=shutil.ignore_patterns(*c.IGNORADOS))
        try:
            fabrica = Fabrica(pedido, trabajo, crear_agente(trabajo))
            fabrica.correr()
        except (CompuertaCerrada, FalloAgente) as e:
            fallo = str(e)
        if fabrica:
            (trabajo / "INFORME.md").write_text(fabrica.informe(fallo), encoding="utf-8")
            (trabajo / "evidencia.json").write_text(
                json.dumps(fabrica.evidencia(fallo), ensure_ascii=False, indent=2), encoding="utf-8"
            )
            ignorar = shutil.ignore_patterns(*c.IGNORADOS, "*.db", "*.db-*")
            shutil.copytree(trabajo, salida, dirs_exist_ok=True, ignore=ignorar)
    return fallo


def main() -> int:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--entrada", type=Path, required=True, help="archivo con las funcionalidades, una por línea")
    p.add_argument("--salida", type=Path, required=True, help="carpeta nueva donde dejar la aplicación")
    p.add_argument("--presupuesto", type=float, default=15.0, help="tope de gasto en IA, en US$")
    p.add_argument("--simulado", type=Path, help="carpeta con una solución ya escrita; no usa IA")
    a = p.parse_args()
    if a.salida.exists() and any(a.salida.iterdir()):
        p.error(f"{a.salida} ya existe y no está vacía")

    def crear_agente(trabajo: Path):
        return AgenteSimulado(trabajo, a.simulado) if a.simulado else AgenteClaude(trabajo, a.presupuesto)

    fallo = fabricar(a.entrada.read_text(encoding="utf-8-sig"), a.salida, crear_agente)
    if fallo:
        print(f"\nFALLO: {fallo}", file=sys.stderr)
        return 1
    print(f"\nAplicación lista en {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
