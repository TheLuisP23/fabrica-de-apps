"""Fixtures de QA. ARCHIVO DEL HARNESS: los agentes no pueden modificarlo.

Las pruebas son de caja negra: cada una levanta la aplicación real (uvicorn) con una
base de datos vacía y la usa por HTTP o con un navegador, como lo haría una persona.
"""

import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

RAIZ = Path(__file__).resolve().parent.parent
_resultados: dict[str, dict] = {}


class Servidor:
    def __init__(self, carpeta: Path):
        self.bd = carpeta / "app.db"
        self.registro = carpeta / "servidor.log"
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.puerto = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.puerto}"
        self._proceso: subprocess.Popen | None = None

    def iniciar(self) -> None:
        with self.registro.open("a", encoding="utf-8") as salida:
            self._proceso = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(self.puerto)],
                cwd=RAIZ,
                env={**os.environ, "APP_DB": str(self.bd), "PYTHONDONTWRITEBYTECODE": "1"},
                stdout=salida,
                stderr=subprocess.STDOUT,
            )
        limite = time.monotonic() + 20
        while time.monotonic() < limite:
            if self._proceso.poll() is not None:
                break
            try:
                if httpx.get(f"{self.url}/health", timeout=1).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.05)
        self.detener()
        pytest.fail("La aplicación no arrancó:\n" + self.cola_registro(), pytrace=False)

    def detener(self) -> None:
        if self._proceso:
            self._proceso.terminate()
            try:
                self._proceso.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proceso.kill()
                self._proceso.wait()
            self._proceso = None

    def reiniciar(self) -> None:
        """Detiene y vuelve a levantar la app con la misma base de datos."""
        self.detener()
        self.iniciar()

    def cola_registro(self) -> str:
        return self.registro.read_text(encoding="utf-8", errors="replace")[-3000:]


@pytest.fixture
def servidor(tmp_path):
    s = Servidor(tmp_path)
    s.iniciar()
    yield s
    s.detener()
    # El harness guarda estas bases para comprobar que la versión siguiente sabe leerlas.
    if destino := os.environ.get("HARNESS_GUARDAR_BD"):
        copia = Path(destino) / f"{s.puerto}-{time.time_ns()}.db"
        origen_con, copia_con = sqlite3.connect(s.bd), sqlite3.connect(copia)
        origen_con.backup(copia_con)
        origen_con.close()
        copia_con.close()


@pytest.fixture
def api(servidor):
    """Cliente HTTP apuntando a la app. Uso: api.post("/api/cosas", json={...})."""
    with httpx.Client(base_url=servidor.url, timeout=10) as cliente:
        yield cliente


@pytest.fixture
def pagina(servidor, page):
    """Página de Playwright ya abierta en la app. Falla si el navegador lanza errores JS."""
    errores: list[str] = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.set_default_timeout(5000)
    page.goto(servidor.url)
    yield page
    assert not errores, f"Errores de JavaScript en la página: {errores}"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    informe = (yield).get_result()
    ids = [a for m in item.iter_markers("criterio") for a in m.args]
    r = _resultados.setdefault(item.nodeid, {"criterios": ids, "ok": False, "fallo": False})
    if informe.failed:
        r["fallo"] = True
        r["error"] = str(informe.longrepr)[-1500:]
        srv = item.funcargs.get("servidor") if hasattr(item, "funcargs") else None
        if srv and "Traceback" in srv.cola_registro():
            informe.sections.append(("Registro del servidor", srv.cola_registro()))
    if informe.when == "call" and informe.passed:
        r["ok"] = True


def pytest_sessionfinish(session):
    destino = os.environ.get("HARNESS_RESULTADOS")
    if destino:
        Path(destino).write_text(
            json.dumps(_resultados, ensure_ascii=False, indent=2), encoding="utf-8"
        )
