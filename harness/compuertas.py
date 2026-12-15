"""Compuertas: comprobaciones deterministas entre etapas.

Ninguna usa IA. Cada función devuelve una lista de errores en texto; lista vacía = pasa.
Ese texto se le devuelve al agente para que corrija.
"""

import ast
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Collection
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema

from permisos import BASE_FIJA, PRUEBAS, VENDOR, puede_escribir

HARNESS = Path(__file__).resolve().parent
PLANTILLA = HARNESS.parent / "plantilla"
ESQUEMA_SPEC = json.loads((HARNESS / "spec_schema.json").read_text(encoding="utf-8"))
# Al modificar una app, la spec declara qué criterios anteriores cambian o desaparecen, y por qué.
ESQUEMA_MODIFICACION = copy.deepcopy(ESQUEMA_SPEC)
ESQUEMA_MODIFICACION["required"].append("criterios_reemplazados")
ESQUEMA_MODIFICACION["properties"]["criterios_reemplazados"] = {
    "type": "array",
    "description": "Criterios de la versión anterior que este pedido obliga a cambiar o quitar",
    "items": {
        "type": "object",
        "additionalProperties": False,
        "required": ["id", "motivo"],
        "properties": {"id": {"type": "string"}, "motivo": {"type": "string"}},
    },
}
# Si una prueba anterior choca con el cambio, el especificador puede declarar que su criterio también cambia.
ESQUEMA_RECTIFICACION = {
    "type": "object",
    "additionalProperties": False,
    "required": ["criterios"],
    "properties": {
        "criterios": {
            "type": "array",
            "description": "Criterios que el cambio pedido obliga a ajustar; vacío si el fallo es del código",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "motivo", "dado", "cuando", "entonces"],
                "properties": {k: {"type": "string"} for k in ("id", "motivo", "dado", "cuando", "entonces")},
            },
        }
    },
}
IGNORADOS = {"__pycache__", ".ruff_cache", ".pytest_cache"}
SECRETOS = re.compile(r"ANTHROPIC|CLAUDE|TOKEN|SECRET|PASSWORD|_KEY|^AWS_|^ACTIONS_|^GH_", re.I)
RECURSO_EXTERNO = re.compile(
    r"""(?:src|href)\s*=\s*["'](?:https?:)?//|url\(\s*["']?(?:https?:)?//|from\s+["']https?://"""
)


def entorno_limpio(**extra: str) -> dict[str, str]:
    """Entorno sin credenciales, para ejecutar código escrito por los agentes."""
    return {k: v for k, v in os.environ.items() if not SECRETOS.search(k)} | extra


# --- Compuerta 1: la spec ---------------------------------------------------------------


def numerar(texto: str) -> list[str]:
    """Separa el pedido en funcionalidades: una por línea, con o sin viñeta.

    Se ignoran títulos (#) y líneas vacías; una línea con sangría y sin viñeta continúa la anterior.
    """
    lineas: list[str] = []
    for cruda in texto.splitlines():
        limpia = cruda.strip()
        if not limpia or limpia.startswith("#"):
            continue
        sin_vineta = re.sub(r"^([-*+•]|\d+[.)])\s+", "", limpia)
        if cruda[0].isspace() and sin_vineta == limpia and lineas:
            lineas[-1] += " " + limpia
        else:
            lineas.append(sin_vineta)
    return lineas


def repetidos(valores: list[str]) -> list[str]:
    return sorted({v for v in valores if valores.count(v) > 1})


def montar(destino: Path, base: Path | None = None) -> None:
    """Deja en `destino` la plantilla y, si se modifica una app, encima lo que escribieron los agentes.

    Los archivos fijos salen siempre de la plantilla actual.
    """
    ignorar = shutil.ignore_patterns(*IGNORADOS)
    shutil.copytree(PLANTILLA, destino, ignore=ignorar)
    if base:
        for carpeta in ("app", "tests", "specs"):
            shutil.copytree(base / carpeta, destino / carpeta, dirs_exist_ok=True, ignore=ignorar)
        for fijo in (*BASE_FIJA, "tests/conftest.py"):
            shutil.copy2(PLANTILLA / fijo, destino / fijo)
        shutil.rmtree(destino / VENDOR, ignore_errors=True)
        shutil.copytree(PLANTILLA / VENDOR, destino / VENDOR)


def validar_continuidad(anterior: dict, nueva: dict) -> list[str]:
    """Una modificación conserva lo que había, salvo lo que declara en criterios_reemplazados."""
    antes, despues = criterios(anterior), criterios(nueva)
    reemplazados = {r["id"] for r in nueva["criterios_reemplazados"]}
    errores = [f"criterios_reemplazados cita {i}, que no existía" for i in sorted(reemplazados - set(antes))]
    if nueva["slug"] != anterior["slug"]:
        errores.append(f"El slug debe seguir siendo {anterior['slug']}")
    errores += [
        f"El criterio {i} cambió o desapareció sin declararse en criterios_reemplazados"
        for i, c in antes.items()
        if i not in reemplazados and despues.get(i) != c
    ]
    if not cambiados(anterior, nueva):
        errores.append("La spec no agrega ni cambia ningún criterio")
    return errores


def cambiados(anterior: dict, nueva: dict) -> set[str]:
    """Criterios nuevos o distintos respecto de la versión anterior."""
    antes = criterios(anterior)
    return {i for i, c in criterios(nueva).items() if antes.get(i) != c}


def validar_spec(spec: dict, total: int, esquema: dict = ESQUEMA_SPEC) -> list[str]:
    try:
        jsonschema.validate(spec, esquema)
    except jsonschema.ValidationError as e:
        return [f"La spec no cumple el esquema en {e.json_path}: {e.message}"]

    errores = []
    ids = [f["id"] for f in spec["funcionalidades"]]
    ids += [c["id"] for f in spec["funcionalidades"] for c in f["criterios"]]
    errores += [f"Id repetido: {i}" for i in repetidos(ids)]
    errores += [f"data-testid repetido: {t}" for t in repetidos([u["testid"] for u in spec["ui"]])]
    for f in spec["funcionalidades"]:
        errores += [
            f"El criterio {c['id']} no pertenece a {f['id']}"
            for c in f["criterios"]
            if not c["id"].startswith(f["id"] + "-")
        ]
        if not any(c["via"] == "ui" for c in f["criterios"]):
            errores.append(f"{f['id']} no tiene ningún criterio comprobable en la interfaz (via: ui)")

    atendidas = {n for f in spec["funcionalidades"] for n in f["cubre"]}
    atendidas |= {n["numero"] for n in spec["no_cubiertas"]}
    errores += [
        f"La línea {n} del pedido no está cubierta ni declarada en no_cubiertas"
        for n in range(1, total + 1)
        if n not in atendidas
    ]
    errores += [
        f"Se menciona la línea {n}, pero el pedido solo tiene {total}" for n in sorted(atendidas) if n > total
    ]
    return errores


def criterios(spec: dict) -> dict[str, dict]:
    return {c["id"]: c for f in spec["funcionalidades"] for c in f["criterios"]}


def spec_a_markdown(spec: dict, pedido: list[str]) -> str:
    s = [f"# {spec['nombre']}", "", spec["resumen"], "", "## Pedido original", ""]
    s += [f"{i}. {linea}" for i, linea in enumerate(pedido, 1)]
    for f in spec["funcionalidades"]:
        cubre = ", ".join(map(str, f["cubre"]))
        s += ["", f"## {f['id']} · {f['titulo']}", "", f"{f['historia']} _(líneas {cubre})_", ""]
        for c in f["criterios"]:
            s.append(
                f"- **{c['id']}** ({c['via']}) — **Dado** {c['dado']}, **cuando** {c['cuando']}, "
                f"**entonces** {c['entonces']}"
            )
    s += ["", "## Datos", ""]
    for e in spec["entidades"]:
        s += [f"### {e['nombre']}", "", "| Campo | Tipo | Reglas |", "|---|---|---|"]
        s += [f"| {c['nombre']} | {c['tipo']} | {c['reglas']} |" for c in e["campos"]] + [""]
    s += ["## API", ""]
    for e in spec["endpoints"]:
        s += [f"### {e['metodo']} {e['ruta']}", "", e["proposito"], ""]
        s += [f"- Entrada: {e['entrada']}", f"- Respuesta: {e['respuesta']}", f"- Errores: {e['errores']}", ""]
    s += ["## Interfaz", "", "| data-testid | Elemento | Comportamiento |", "|---|---|---|"]
    s += [f"| `{u['testid']}` | {u['elemento']} | {u['comportamiento']} |" for u in spec["ui"]]
    s += ["", "## Supuestos", ""] + [f"- {x}" for x in spec["supuestos"]]
    s += ["", "## Fuera de alcance", ""] + [f"- {x}" for x in spec["fuera_de_alcance"]]
    s += [f"- Línea {n['numero']} del pedido: {n['motivo']}" for n in spec["no_cubiertas"]]
    return "\n".join(s) + "\n"


# --- Compuerta 2: las pruebas (trazabilidad y fase roja) ---------------------------------


def validar_trazabilidad(trabajo: Path, spec: dict) -> list[str]:
    """Cada criterio tiene prueba, ninguna prueba se salta y los criterios ui usan el navegador."""
    errores: list[str] = []
    cubiertos: set[str] = set()
    en_navegador: set[str] = set()
    esperados = criterios(spec)
    for relativa in sorted(PRUEBAS):
        archivo = trabajo / relativa
        if not archivo.exists():
            continue
        try:
            arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        except SyntaxError as e:
            errores.append(f"{relativa}: error de sintaxis en la línea {e.lineno}: {e.msg}")
            continue
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Attribute) and nodo.attr in {"skip", "skipif", "xfail", "importorskip"}:
                errores.append(f"{relativa}:{nodo.lineno}: no se permite {nodo.attr}")
            modulos = []
            if isinstance(nodo, ast.Import):
                modulos = [a.name for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                modulos = [nodo.module or ""]
            if any(m.split(".")[0] == "app" for m in modulos):
                errores.append(f"{relativa}:{nodo.lineno}: las pruebas no pueden importar la aplicación")
            if not (isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test")):
                continue
            ids = {
                a.value
                for d in nodo.decorator_list
                if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "criterio"
                for a in d.args
                if isinstance(a, ast.Constant)
            }
            if not ids:
                errores.append(f"{relativa}: {nodo.name} no tiene @pytest.mark.criterio(...)")
            errores += [f"{relativa}: {nodo.name} cita el criterio inexistente {i}" for i in ids - set(esperados)]
            cubiertos |= ids
            if any(a.arg == "pagina" for a in nodo.args.args):
                en_navegador |= ids
    for i, c in esperados.items():
        if i not in cubiertos:
            errores.append(f"El criterio {i} no tiene ninguna prueba")
        elif c["via"] == "ui" and i not in en_navegador:
            errores.append(f"El criterio {i} es de interfaz y ninguna prueba suya usa la fixture 'pagina'")
    return errores


def funciones_de_prueba(raiz: Path) -> dict[tuple[str, str], tuple[set[str], str]]:
    """(archivo, nombre) -> (criterios que cita, contenido sin formato ni comentarios)."""
    mapa = {}
    for relativa in sorted(PRUEBAS):
        if (raiz / relativa).exists():
            for nodo in ast.parse((raiz / relativa).read_text(encoding="utf-8")).body:
                if isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test"):
                    ids = {
                        a.value
                        for d in nodo.decorator_list
                        if isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "criterio"
                        for a in d.args
                        if isinstance(a, ast.Constant)
                    }
                    mapa[relativa, nodo.name] = (ids, ast.dump(nodo))
    return mapa


def validar_conservadas(
    base: Path, trabajo: Path, spec: dict, nuevos: set[str], liberadas: Collection[tuple[str, str]] = ()
) -> list[str]:
    """Las pruebas de lo que no cambia son la red contra regresiones: siguen iguales.

    `liberadas`: pruebas (archivo, nombre) que el especificador autorizó a ajustar.
    """
    vigentes = set(criterios(spec)) - nuevos
    ahora = funciones_de_prueba(trabajo)
    errores = [f"{a}: ajusta {n}, pero no la borres ni la renombres" for a, n in sorted(set(liberadas) - set(ahora))]
    return errores + [
        f"{archivo}: {nombre} comprueba {', '.join(sorted(ids))}, que no cambia: déjala como estaba"
        for (archivo, nombre), (ids, cuerpo) in funciones_de_prueba(base).items()
        if ids and ids <= vigentes and (archivo, nombre) not in liberadas
        and ahora.get((archivo, nombre), (ids, ""))[1] != cuerpo
    ]


@dataclass
class Corrida:
    codigo: int
    salida: str
    pruebas: dict[str, dict] = field(default_factory=dict)

    def por_criterio(self) -> dict[str, list[tuple[str, bool]]]:
        mapa: dict[str, list[tuple[str, bool]]] = {}
        for nombre, r in self.pruebas.items():
            for c in r["criterios"]:
                mapa.setdefault(c, []).append((nombre, r["ok"] and not r["fallo"]))
        return mapa


def congeladas_que_fallan(base: Path, corrida: Corrida, vigentes: set[str]) -> dict[tuple[str, str], set[str]]:
    """Pruebas de la versión anterior que nadie puede tocar y que fallan con la nueva."""
    fallidas = {n.split("[")[0] for n, r in corrida.pruebas.items() if r["fallo"] or not r["ok"]}
    return {
        (archivo, nombre): ids
        for (archivo, nombre), (ids, _) in funciones_de_prueba(base).items()
        if ids and ids <= vigentes and f"{archivo}::{nombre}" in fallidas
    }


def validar_rectificacion(datos: dict, permitidos: set[str]) -> list[str]:
    """Solo se pueden ajustar criterios cuyas pruebas anteriores están fallando."""
    try:
        jsonschema.validate(datos, ESQUEMA_RECTIFICACION)
    except jsonschema.ValidationError as e:
        return [f"La respuesta no cumple el esquema en {e.json_path}: {e.message}"]
    ids = [x["id"] for x in datos["criterios"]]
    errores = [f"Id repetido: {i}" for i in repetidos(ids)]
    errores += [
        f"No puedes cambiar {i}: solo {', '.join(sorted(permitidos))}" for i in sorted(set(ids) - permitidos)
    ]
    errores += [f"{x['id']} necesita un motivo" for x in datos["criterios"] if not x["motivo"].strip()]
    return errores


def ejecutar(comando: list[str], carpeta: Path, limite: int = 900, **extra: str) -> tuple[int, str]:
    try:
        p = subprocess.run(
            comando,
            cwd=carpeta,
            env=entorno_limpio(PYTHONUTF8="1", **extra),
            timeout=limite,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        return 124, f"Se superó el límite de {limite} s ejecutando {' '.join(comando[1:4])}"


def correr_pruebas(trabajo: Path, **extra: str) -> Corrida:
    with tempfile.TemporaryDirectory() as tmp:
        destino = Path(tmp) / "resultados.json"
        codigo, salida = ejecutar(
            [sys.executable, "-m", "pytest"], trabajo, HARNESS_RESULTADOS=str(destino), **extra
        )
        pruebas = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else {}
    return Corrida(codigo, salida, pruebas)


def fase_roja(
    trabajo: Path,
    spec: dict,
    base: Path | None = None,
    nuevos: set[str] | None = None,
    bases: Path | None = None,
    ajustados: Collection[str] = (),
) -> list[str]:
    """Lo nuevo debe fallar contra la versión anterior: una prueba que ya pasa no comprueba nada.

    En una app nueva, la versión anterior es la plantilla vacía y todos los criterios son nuevos.
    Al modificar, además, los criterios que no cambian deben seguir pasando. En `bases` quedan las
    bases de datos que dejó la versión anterior. Los `ajustados` (ver Fabrica.rectificar) conservan lo que
    comprobaban con otra preparación, así que pueden pasar o fallar con la versión anterior.
    """
    nuevos = set(criterios(spec)) if nuevos is None else nuevos
    extra = {"APP_FASE_ROJA": "1"}
    if bases:
        shutil.rmtree(bases, ignore_errors=True)
        bases.mkdir()
        extra["HARNESS_GUARDAR_BD"] = str(bases)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        previa = Path(tmp) / "previa"
        montar(previa, base)
        for relativa in PRUEBAS:
            if (trabajo / relativa).exists():
                shutil.copy2(trabajo / relativa, previa / relativa)
        corrida = correr_pruebas(previa, **extra)
    # 0 = todo pasó, 1 = hubo fallos. Otro código: pytest no pudo ni ejecutar las pruebas.
    if corrida.codigo not in (0, 1) or not corrida.pruebas:
        return ["pytest no pudo ejecutar las pruebas:\n" + corrida.salida[-6000:]]
    resultados = corrida.por_criterio()
    errores = [f"El criterio {i} no se ejecutó" for i in criterios(spec) if i not in resultados]
    errores += [
        f"El criterio {i} ya pasa con {'la versión anterior' if base else 'la aplicación vacía'}, "
        "así que no comprueba nada nuevo: " + ", ".join(nombre for nombre, _ in r)
        for i, r in resultados.items()
        if i in nuevos and i not in ajustados and all(ok for _, ok in r)
    ]
    errores += [
        f"El criterio {i} no cambia, pero {nombre} falla con la versión anterior: "
        f"{corrida.pruebas[nombre].get('error')}"
        for i, r in resultados.items()
        if i not in nuevos
        for nombre, ok in r
        if not ok
    ]
    return errores


# --- Compuerta 3: la implementación ------------------------------------------------------


class Candado:
    """Copia de los archivos que un rol no puede tocar. Detecta cambios y los revierte.

    El hook impide escribirlos con las herramientas de edición; esto cubre cualquier otro camino,
    por ejemplo código de la app que modifique las pruebas al ejecutarse.
    """

    def __init__(self, trabajo: Path, rol: str, congelados: list[str] | None = None):
        self.trabajo, self.rol, self.congelados = trabajo, rol, congelados or []
        self.originales = {r: (trabajo / r).read_bytes() for r in self._ajenos()}

    def _ajenos(self) -> list[str]:
        rutas = []
        for p in self.trabajo.rglob("*"):
            relativa = p.relative_to(self.trabajo)
            if p.is_file() and not IGNORADOS & set(relativa.parts):
                if not puede_escribir(self.rol, relativa.as_posix(), self.congelados):
                    rutas.append(relativa.as_posix())
        return rutas

    def verificar(self) -> list[str]:
        errores = []
        for r in self._ajenos():
            if r not in self.originales:
                (self.trabajo / r).unlink()
                errores.append(f"Se eliminó {r}: no puedes crear archivos ahí")
        for r, contenido in self.originales.items():
            p = self.trabajo / r
            if not p.exists() or p.read_bytes() != contenido:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(contenido)
                errores.append(f"Se restauró {r}: es de solo lectura para ti")
        return errores


def analizar_estatico(trabajo: Path) -> list[str]:
    codigo, salida = ejecutar(
        [sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache", "--output-format=concise"]
        + ["--select=E9,F,B,S102,S307", "--ignore=B008", "app"],
        trabajo,
        limite=60,
    )
    errores = [f"Análisis estático (ruff):\n{salida[-3000:]}"] if codigo else []
    for archivo in sorted((trabajo / "app" / "static").rglob("*")):
        if archivo.suffix in {".html", ".css", ".js"}:
            if RECURSO_EXTERNO.search(archivo.read_text(encoding="utf-8", errors="replace")):
                errores.append(f"{archivo.name} carga recursos de internet; todo debe estar en app/static")
    return errores


def validar_migraciones(trabajo: Path, bases: Path | None) -> list[str]:
    nombres = sorted(m.name for m in (trabajo / "app" / "migraciones").glob("*"))
    if nombres != [f"{n:03}.sql" for n in range(1, len(nombres) + 1)]:
        return [f"app/migraciones debe tener 001.sql, 002.sql... sin saltos ni otros archivos; hay {nombres}"]
    if not bases:
        return []
    codigo, salida = ejecutar(
        [sys.executable, str(HARNESS / "probar_migracion.py"), str(trabajo), str(bases)], trabajo, limite=300
    )
    return [salida[-4000:]] if codigo else salida.split("\n")[:-1] if salida.strip() else []


def validar_implementacion(trabajo: Path, spec: dict, bases: Path | None = None) -> tuple[list[str], Corrida]:
    errores = analizar_estatico(trabajo) + validar_migraciones(trabajo, bases)
    corrida = correr_pruebas(trabajo)
    if corrida.codigo:
        errores.append("Pruebas de aceptación:\n" + corrida.salida[-12000:])
    else:
        resultados = corrida.por_criterio()
        errores += [
            f"El criterio {i} no quedó demostrado"
            for i in criterios(spec)
            if not resultados.get(i) or not all(ok for _, ok in resultados[i])
        ]
    return errores, corrida
