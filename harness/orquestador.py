"""Fábrica: funcionalidades en lenguaje natural -> aplicación probada y lista para desplegar.

    python harness/orquestador.py --entrada funcionalidades.md --salida nueva
    python harness/orquestador.py --entrada cambios.md --base apps/gastos-12 --salida modificada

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
    def __init__(self, pedido: str, trabajo: Path, agente, base: Path | None = None):
        self.nuevo = c.numerar(pedido)
        if not self.nuevo:
            raise CompuertaCerrada("El pedido no contiene ninguna funcionalidad")
        if len(pedido) > MAX_PEDIDO:
            raise CompuertaCerrada(f"El pedido supera los {MAX_PEDIDO} caracteres")
        self.trabajo, self.agente, self.base = trabajo, agente, base
        self.spec: dict = {}
        self.anterior: dict = {}
        self.reemplazados: list[dict] = []
        self.cambiados: set[str] | None = None  # None = app nueva: todo es nuevo
        self.rectificados: set[str] = set()
        self.liberadas: set[tuple[str, str]] = set()
        self.congelados: list[str] = []
        self.bases: Path | None = None
        self.pedido = self.nuevo
        if base:
            self.anterior = json.loads((base / "specs" / "spec.json").read_text(encoding="utf-8"))
            previo = json.loads((base / "evidencia.json").read_text(encoding="utf-8"))["pedido"]
            self.pedido = previo + self.nuevo
            self.bases = trabajo.parent / "bases"
            # La base desplegada ya pasó por estos archivos: cambiarlos no tendría efecto en ella.
            migraciones = sorted((base / "app" / "migraciones").glob("*.sql"))
            self.congelados = ["app/esquema.sql", *(f"app/migraciones/{m.name}" for m in migraciones)]
            agente.congelados = self.congelados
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
        inicio = len(self.pedido) - len(self.nuevo) + 1
        numeradas = "\n".join(f"{i}. {linea}" for i, linea in enumerate(self.nuevo, inicio))
        prompt = f"Escribe la spec de la aplicación que pide el usuario.\n\n<pedido>\n{numeradas}\n</pedido>"
        esquema = c.ESQUEMA_SPEC
        if self.base:
            esquema = c.ESQUEMA_MODIFICACION
            actual = json.dumps(self.anterior, ensure_ascii=False)
            prompt = (
                "Modifica una aplicación que ya está en uso. Entrega la spec completa resultante: la actual más "
                f"los cambios pedidos.\n\n<spec_actual>\n{actual}\n</spec_actual>\n\n"
                f"<cambios_pedidos>\n{numeradas}\n</cambios_pedidos>"
            )
        sesion = None
        for intento in range(1, INTENTOS_SPEC + 1):
            r = self.agente.ejecutar("especificador", prompt, esquema, sesion)
            sesion = r.sesion
            if r.datos:
                errores = c.validar_spec(r.datos, len(self.pedido), esquema)
                if self.base and not errores:
                    errores = c.validar_continuidad(self.anterior, r.datos)
            else:
                errores = ["No entregaste la spec estructurada"]
            self.anotar("Spec", intento, errores)
            if not errores:
                self.guardar_spec(r.datos)
                return
            prompt = f"La spec no pasó la validación. Corrige y entrégala completa:\n{lista(errores)}"
        raise CompuertaCerrada("No se obtuvo una spec válida")

    def guardar_spec(self, spec: dict) -> None:
        if self.base:
            self.reemplazados = spec.pop("criterios_reemplazados")
            self.cambiados = c.cambiados(self.anterior, spec)
        self.spec = spec
        self.escribir_spec()

    def escribir_spec(self) -> None:
        carpeta = self.trabajo / "specs"
        carpeta.mkdir(exist_ok=True)
        (carpeta / "spec.json").write_text(json.dumps(self.spec, ensure_ascii=False, indent=2), encoding="utf-8")
        (carpeta / "spec.md").write_text(c.spec_a_markdown(self.spec, self.pedido), encoding="utf-8")

    # 2. Spec -> pruebas que fallan
    def escribir_pruebas(self, prompt: str, etapa: str) -> None:
        candado = c.Candado(self.trabajo, "qa")
        sesion = None
        for intento in range(1, INTENTOS_QA + 1):
            sesion = self.agente.ejecutar("qa", prompt, sesion=sesion).sesion
            candado.verificar()
            errores = c.validar_trazabilidad(self.trabajo, self.spec)
            if self.base and not errores:
                errores = c.validar_conservadas(
                    self.base, self.trabajo, self.spec, self.cambiados - self.rectificados, self.liberadas
                )
            errores = errores or c.fase_roja(
                self.trabajo, self.spec, self.base, self.cambiados, self.bases, self.rectificados
            )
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
        candado = c.Candado(self.trabajo, "implementador", self.congelados)
        fallos: list[str] = []
        explicacion = ""
        for intento in range(1, intentos + 1):
            r = self.agente.ejecutar("implementador", prompt, sesion=sesion)
            sesion, explicacion = r.sesion, r.texto
            alterados = candado.verificar()  # antes de probar: se evalúa con los archivos originales
            fallos, self.corrida = c.validar_implementacion(self.trabajo, self.spec, self.bases)
            self.anotar("Implementación y QA", intento, fallos)
            if not fallos:
                break
            prompt = f"La verificación del harness encontró esto. Corrígelo:\n{lista(alterados + fallos)}"
        return fallos, sesion, explicacion

    def rectificar(self, fallos: list[str]) -> str:
        """Si el cambio choca con pruebas anteriores, el especificador decide si su criterio también cambia.

        Sin esto no hay salida cuando la spec olvidó declararlo: el código no puede cumplir las dos cosas y
        QA tiene prohibido tocar esas pruebas. Devuelve lo que QA debe saber, o "" si no hubo ajustes.
        """
        vigentes = set(c.criterios(self.spec)) - self.cambiados
        chocan = c.congeladas_que_fallan(self.base, self.corrida, vigentes)
        if not chocan:
            return ""
        permitidos = set().union(*chocan.values())
        pruebas = [f"{archivo}: {nombre} ({', '.join(sorted(ids))})" for (archivo, nombre), ids in chocan.items()]
        prompt = (
            "La app se está modificando según specs/spec.md. Estas pruebas de la versión anterior fallan con la nueva "
            "y están bloqueadas porque la spec dice que su criterio no cambia. Léelas en tests/ y decide caso por "
            "caso:\n"
            "- Si la prueba, incluida su preparación, es incompatible con los cambios pedidos, devuelve su criterio: "
            "el motivo y el texto ajustado con lo mínimo (normalmente, la preparación en «dado»). Conserva lo que "
            "el criterio comprueba.\n"
            "- Si la app podría cumplir a la vez la prueba y el cambio pedido, el fallo es del código: no la "
            f"incluyas.\n\nPruebas:\n{lista(pruebas)}\n\nFallos:\n{lista(fallos)[-10000:]}"
        )
        sesion = None
        for intento in range(1, INTENTOS_SPEC + 1):
            r = self.agente.ejecutar("especificador", prompt, c.ESQUEMA_RECTIFICACION, sesion)
            sesion = r.sesion
            errores = c.validar_rectificacion(r.datos or {}, permitidos)
            self.anotar("Rectificación de la spec", intento, errores)
            if not errores:
                break
            prompt = f"La respuesta no pasó la validación. Corrígela:\n{lista(errores)}"
        else:
            raise CompuertaCerrada("No se obtuvo una rectificación válida de la spec")
        ajustes = r.datos["criterios"]
        if not ajustes:
            return ""
        actuales = c.criterios(self.spec)
        for a in ajustes:
            actuales[a["id"]].update({k: a[k] for k in ("dado", "cuando", "entonces")})
            self.reemplazados.append({"id": a["id"], "motivo": a["motivo"]})
        self.rectificados = {a["id"] for a in ajustes}
        self.cambiados |= self.rectificados
        self.liberadas = {prueba for prueba, ids in chocan.items() if ids & self.rectificados}
        self.escribir_spec()
        nombres = ", ".join(sorted(nombre for _, nombre in self.liberadas))
        return (
            f"El especificador ajustó {', '.join(sorted(self.rectificados))} en specs/spec.md porque el cambio pedido "
            f"los altera. Adapta estas pruebas y conserva lo que comprueban: {nombres}. "
            "Las demás pruebas anteriores siguen bloqueadas.\n\n"
        )

    def construir(self) -> str | None:
        prompt = "Implementa la aplicación de specs/spec.md hasta que pasen todas las pruebas."
        if self.base:
            prompt = (
                "Modifica la aplicación existente para que cumpla la versión actual de specs/spec.md y pasen todas "
                f"las pruebas. Criterios nuevos o distintos: {', '.join(sorted(self.cambiados)) or 'ninguno'}. "
                "La app está en uso y su base de datos tiene información: app/esquema.sql y las migraciones "
                "existentes están congelados; los cambios de tablas van en una migración nueva. Conserva el "
                "diseño y el código que no tengan que ver con el cambio."
            )
        fallos, sesion, explicacion = self.implementar(prompt, INTENTOS_IMPLEMENTACION)
        if fallos:
            # Puede que la prueba esté mal y no el código: QA lo decide con la spec en la mano.
            ajuste = self.rectificar(fallos) if self.base else ""
            self.escribir_pruebas(
                ajuste + "El implementador no logra pasar algunas pruebas. Compara cada fallo con specs/spec.md. "
                "Corrige solo las pruebas que contradicen la spec o exigen algo que no dice; las que son "
                "correctas déjalas intactas, aunque fallen.\n\n"
                f"Fallos:\n{lista(fallos)[-10000:]}\n\nExplicación del implementador:\n{explicacion[-3000:]}",
                "Arbitraje de pruebas",
            )
            fallos, sesion, _ = self.implementar(
                "QA revisó las pruebas contra la spec. Vuelve a leer ambas y termina la implementación.",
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
        prompt = "Escribe las pruebas de aceptación de specs/spec.md."
        if self.base:
            retirados = set(c.criterios(self.anterior)) - set(c.criterios(self.spec))
            prompt = (
                "specs/spec.md tiene una versión nueva de una aplicación existente. Actualiza las pruebas.\n"
                f"- Criterios nuevos o distintos (necesitan prueba): {', '.join(sorted(self.cambiados)) or 'ninguno'}\n"
                f"- Criterios retirados (quita sus pruebas): {', '.join(sorted(retirados)) or 'ninguno'}\n"
                "Las pruebas de los demás criterios quedan exactamente como están: protegen contra regresiones."
            )
        self.escribir_pruebas(prompt, "Pruebas (fase roja)")
        self.revisar(self.construir())

    def informe(self, fallo: str | None) -> str:
        minutos = (time.monotonic() - self.inicio) / 60
        nombre = (self.spec or self.anterior).get("nombre", "sin spec")
        s = [f"# Informe de {'modificación' if self.base else 'fabricación'}: {nombre}", ""]
        s.append(f"**Resultado:** {'❌ ' + fallo if fallo else '✅ lista para desplegar'}  ")
        s.append(f"**Costo estimado de IA:** US$ {self.agente.costo:.2f} · **Duración:** {minutos:.1f} min")
        if self.base:
            s += ["", "## Cambio pedido", ""] + [f"- {linea}" for linea in self.nuevo]
            s += [f"- Cambia {r['id']}: {r['motivo']}" for r in self.reemplazados]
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
                marca = " 🆕" if self.base and i in self.cambiados else ""
                s.append(f"| {i} ({criterio['via']}){marca} | {esperado} | {len(r)} | {'✅' if ok else '❌'} |")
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
            "cambio": self.nuevo if self.base else [],
            "etapas": self.bitacora,
            "revision": self.revision,
            "pruebas": self.corrida.pruebas if self.corrida else {},
        }


def fabricar(pedido: str, salida: Path, crear_agente, base: Path | None = None) -> str | None:
    """Corre la fábrica y deja el resultado en `salida`. Devuelve el motivo del fallo, o None."""
    fallo = fabrica = None
    # Se trabaja fuera del repositorio para que los agentes no vean ni el harness ni otras apps.
    with tempfile.TemporaryDirectory(prefix="fabrica-", ignore_cleanup_errors=True) as tmp:
        trabajo = Path(tmp).resolve() / "app"
        c.montar(trabajo, base)
        try:
            fabrica = Fabrica(pedido, trabajo, crear_agente(trabajo), base)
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
    p.add_argument("--base", type=Path, help="carpeta de una app de la fábrica que se quiere modificar")
    p.add_argument("--presupuesto", type=float, default=15.0, help="tope de gasto en IA, en US$")
    p.add_argument("--simulado", type=Path, help="carpeta con una solución ya escrita; no usa IA")
    a = p.parse_args()
    if a.salida.exists() and any(a.salida.iterdir()):
        p.error(f"{a.salida} ya existe y no está vacía")
    if a.base and not (a.base / "evidencia.json").exists():
        p.error(f"{a.base} no es una aplicación de la fábrica")

    def crear_agente(trabajo: Path):
        return AgenteSimulado(trabajo, a.simulado) if a.simulado else AgenteClaude(trabajo, a.presupuesto)

    fallo = fabricar(a.entrada.read_text(encoding="utf-8-sig"), a.salida, crear_agente, a.base)
    if fallo:
        print(f"\nFALLO: {fallo}", file=sys.stderr)
        return 1
    print(f"\nAplicación lista en {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
