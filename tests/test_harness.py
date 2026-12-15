"""Pruebas del harness: comprueban que las compuertas se cierran cuando deben."""

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import agentes
import compuertas as c
import orquestador as o

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLO = RAIZ / "ejemplos" / "gastos"
PEDIDO = (EJEMPLO / "funcionalidades.md").read_text(encoding="utf-8")


@pytest.fixture
def spec():
    return json.loads((EJEMPLO / "spec.json").read_text(encoding="utf-8"))


@pytest.fixture
def trabajo(tmp_path):
    destino = tmp_path / "app"
    shutil.copytree(c.PLANTILLA, destino)
    return destino


# --- pedido y spec ---


def test_numerar_acepta_vinetas_numeros_y_continuaciones():
    texto = "# Título\n- uno\n\n2. dos\n   sigue dos\n* tres\ncuatro"
    assert c.numerar(texto) == ["uno", "dos sigue dos", "tres", "cuatro"]


def test_spec_de_ejemplo_es_valida(spec):
    assert c.validar_spec(spec, len(c.numerar(PEDIDO))) == []


def test_spec_no_puede_olvidar_una_linea_del_pedido(spec):
    spec["no_cubiertas"] = []
    assert any("línea 5" in e for e in c.validar_spec(spec, 5))


def test_spec_exige_criterio_de_interfaz_e_ids_unicos(spec):
    spec["funcionalidades"][2]["criterios"][0]["via"] = "api"
    spec["funcionalidades"][3]["id"] = "F1"
    errores = " ".join(c.validar_spec(spec, 5))
    assert "F3 no tiene ningún criterio" in errores and "Id repetido: F1" in errores


@pytest.mark.parametrize("slug", ["Mayus", "a;rm -rf", "../x", "a" * 40, "-x"])
def test_spec_rechaza_slugs_peligrosos(spec, slug):
    assert c.validar_spec(spec | {"slug": slug}, 5)


# --- pruebas ---


def test_trazabilidad_detecta_huecos_y_trampas(trabajo, spec):
    (trabajo / "tests" / "test_api.py").write_text(
        "import pytest\nfrom app import rutas\n\n"
        '@pytest.mark.criterio("F1-C1")\ndef test_a(api): pytest.skip()\n\n'
        '@pytest.mark.criterio("F1-C3")\ndef test_b(api): assert rutas\n\n'
        "def test_c(api): assert api\n",
        encoding="utf-8",
    )
    errores = " ".join(c.validar_trazabilidad(trabajo, spec))
    assert "no se permite skip" in errores
    assert "no pueden importar la aplicación" in errores
    assert "F2-C1 no tiene ninguna prueba" in errores
    assert "F1-C3 es de interfaz" in errores
    assert "test_c no tiene" in errores


def test_fase_roja_rechaza_pruebas_que_pasan_sin_aplicacion(trabajo, spec):
    (trabajo / "tests" / "test_api.py").write_text(
        'import pytest\n\n@pytest.mark.criterio("F1-C1")\ndef test_vacio(api): assert api\n\n'
        '@pytest.mark.criterio("F4-C2")\ndef test_404(api): assert api.delete("/api/gastos/9").status_code == 404\n',
        encoding="utf-8",
    )
    errores = " ".join(c.fase_roja(trabajo, spec))
    assert "F1-C1 pasa con la aplicación vacía" in errores
    assert "F4-C2 pasa" not in errores  # sin implementar responde 501, no 404


# --- permisos ---


@pytest.mark.parametrize(
    ("rol", "ruta", "permitido"),
    [
        ("implementador", "app/rutas.py", True),
        ("implementador", "app/static/app.js", True),
        ("implementador", "app/main.py", False),
        ("implementador", "tests/test_api.py", False),
        ("implementador", "app/../tests/test_api.py", False),
        ("implementador", "../fuera.py", False),
        ("qa", "tests/test_api.py", True),
        ("qa", "tests/conftest.py", False),
        ("qa", "app/rutas.py", False),
        ("revisor", "app/rutas.py", False),
    ],
)
def test_guardia(trabajo, rol, ruta, permitido):
    llamada = {"tool_name": "Write", "tool_input": {"file_path": str(trabajo / ruta)}}
    p = subprocess.run(
        [sys.executable, str(c.HARNESS / "hooks" / "guardia.py"), str(trabajo), rol],
        input=json.dumps(llamada), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert p.returncode == (0 if permitido else 2), p.stderr


def test_guardia_bloquea_entrada_ilegible(trabajo):
    p = subprocess.run(
        [sys.executable, str(c.HARNESS / "hooks" / "guardia.py"), str(trabajo), "qa"], input="{", text=True
    )
    assert p.returncode == 2


def test_candado_revierte_lo_ajeno_y_respeta_lo_propio(trabajo):
    candado = c.Candado(trabajo, "implementador")
    original = (trabajo / "pytest.ini").read_bytes()
    (trabajo / "pytest.ini").write_text("[pytest]\n")
    (trabajo / "conftest.py").write_text("")
    (trabajo / "Dockerfile").unlink()
    (trabajo / "app" / "nuevo.py").write_text("")
    assert len(candado.verificar()) == 3
    assert (trabajo / "pytest.ini").read_bytes() == original
    assert (trabajo / "Dockerfile").exists() and (trabajo / "app" / "nuevo.py").exists()
    assert not (trabajo / "conftest.py").exists()


def test_el_codigo_generado_no_recibe_credenciales(monkeypatch):
    for nombre in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GITHUB_TOKEN", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(nombre, "x")
    entorno = c.entorno_limpio(OTRA="1")
    assert "x" not in entorno.values() and entorno["OTRA"] == "1" and "PATH" in {k.upper() for k in entorno}


# --- agente real (sin llamarlo) ---


def test_comando_y_costos_de_claude(trabajo, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: "claude")
    agente = agentes.AgenteClaude(trabajo, 10)
    comando = agente.comando("qa", 1.5, {"type": "object"}, "s1")
    assert comando[comando.index("--permission-mode") + 1] == "dontAsk"
    assert comando[comando.index("--resume") + 1] == "s1"
    hook = json.loads(comando[comando.index("--settings") + 1])["hooks"]["PreToolUse"][0]["hooks"][0]
    assert hook["args"][-1] == "qa" and hook["onFailure"] == "block"

    def respuesta(**campos):
        return json.dumps({"subtype": "success", "session_id": "s1", "result": "ok"} | campos)

    agente.interpretar("qa", respuesta(total_cost_usd=1.0), "")
    agente.interpretar("qa", respuesta(total_cost_usd=1.5), "")  # misma sesión: acumulado
    agente.interpretar("qa", respuesta(total_cost_usd=2.0, session_id="s2", subtype="error_max_turns"), "")
    assert agente.costo == 3.5
    for salida in (respuesta(subtype="error_max_budget_usd"), respuesta(is_error=True), "no es json"):
        with pytest.raises(agentes.FalloAgente):
            agente.interpretar("qa", salida, "")


# --- fábrica completa ---


class AgenteGuion(agentes.AgenteSimulado):
    """Se equivoca la primera vez en cada etapa, para ejercitar los reintentos."""

    def __init__(self, trabajo, origen):
        super().__init__(trabajo, origen)
        self.llamadas = []

    def ejecutar(self, nombre, prompt, esquema=None, sesion=None):
        self.llamadas.append((nombre, prompt))
        veces = sum(n == nombre for n, _ in self.llamadas)
        r = super().ejecutar(nombre, prompt, esquema, sesion)
        if veces > 1:
            return r
        if nombre == "especificador":
            r.datos = copy.deepcopy(r.datos) | {"no_cubiertas": []}
        elif nombre == "qa":
            (self.trabajo / "tests" / "test_ui.py").unlink()
        elif nombre == "implementador":
            (self.trabajo / "app" / "rutas.py").write_text("from fastapi import APIRouter\nrouter = APIRouter()\n")
            (self.trabajo / "tests" / "test_api.py").write_text("")  # intenta borrar las pruebas
        elif nombre == "revisor":
            grave = {"severidad": "bloqueante", "archivo": "app/rutas.py", "problema": "x", "escenario": "y"}
            r.datos = {"resumen": "", "hallazgos": [grave]}
        return r


def test_fabrica_se_corrige_hasta_pasar(tmp_path):
    agente = None

    def crear(trabajo):
        nonlocal agente
        agente = AgenteGuion(trabajo, EJEMPLO)
        return agente

    salida = tmp_path / "salida"
    assert o.fabricar(PEDIDO, salida, crear) is None
    assert [n for n, _ in agente.llamadas] == [
        "especificador", "especificador", "qa", "qa", "implementador", "implementador",
        "revisor", "implementador", "revisor",
    ]
    assert "Se restauró tests/test_api.py" in agente.llamadas[5][1]
    evidencia = json.loads((salida / "evidencia.json").read_text(encoding="utf-8"))
    assert evidencia["ok"] and evidencia["slug"] == "gastos"
    assert {"INFORME.md", "Dockerfile", "specs"} <= set(os.listdir(salida))
    assert "Lo que no se construyó" in (salida / "INFORME.md").read_text(encoding="utf-8")


def test_fabrica_falla_si_la_app_nunca_pasa(tmp_path, monkeypatch):
    monkeypatch.setattr(o, "INTENTOS_IMPLEMENTACION", 1)
    monkeypatch.setattr(o, "INTENTOS_CORRECCION", 1)

    class SinCodigo(agentes.AgenteSimulado):
        def ejecutar(self, nombre, prompt, esquema=None, sesion=None):
            if nombre == "implementador":
                return agentes.Respuesta("no pude", None, None)
            return super().ejecutar(nombre, prompt, esquema, sesion)

    salida = tmp_path / "salida"
    assert "no pasa las pruebas" in o.fabricar(PEDIDO, salida, lambda t: SinCodigo(t, EJEMPLO))
    evidencia = json.loads((salida / "evidencia.json").read_text(encoding="utf-8"))
    assert not evidencia["ok"]
    assert "Arbitraje de pruebas" in {e["etapa"] for e in evidencia["etapas"]}
