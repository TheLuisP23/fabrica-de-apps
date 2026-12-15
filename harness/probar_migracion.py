"""Arranca la versión nueva sobre bases de datos creadas por la anterior.

Uso: probar_migracion.py <carpeta de la app> <carpeta con las bases>. Imprime un error por línea.
Se ejecuta como proceso aparte, sin credenciales, porque pone en marcha código generado.
"""

import json
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

import httpx


def filas(bd: Path) -> dict[str, int]:
    con = sqlite3.connect(bd)
    try:
        tablas = [t for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        return {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tablas if t[:7] != "sqlite_"}
    finally:
        con.close()


def probar(trabajo: Path, bd: Path, rutas: list[str]) -> list[str]:
    sys.path.insert(0, str(trabajo / "tests"))
    from conftest import Servidor

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        servidor = Servidor(Path(tmp))
        shutil.copy2(bd, servidor.bd)
        antes = filas(servidor.bd)
        try:
            servidor.iniciar()
            servidor.reiniciar()  # la migración no debe repetirse
        except BaseException as e:  # pytest.fail no hereda de Exception
            return [f"La versión nueva no arranca con datos de la anterior: {e}"]
        try:
            errores = []
            for ruta in rutas:
                r = httpx.get(servidor.url + ruta, timeout=10)
                if r.status_code >= 500:
                    errores.append(f"GET {ruta} responde {r.status_code} con datos de la versión anterior")
        finally:
            servidor.detener()
        despues = filas(servidor.bd)
    for tabla, n in antes.items():
        if tabla not in despues:
            errores.append(f"La migración elimina la tabla {tabla}")
        elif despues[tabla] < n:
            errores.append(f"La migración pierde filas de {tabla}: había {n} y quedan {despues[tabla]}")
    return errores


def main() -> None:
    trabajo, carpeta = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    spec = json.loads((trabajo / "specs" / "spec.json").read_text(encoding="utf-8"))
    rutas = sorted({e["ruta"] for e in spec["endpoints"] if e["metodo"] == "GET" and "{" not in e["ruta"]})
    # Las bases con más filas son las que más ejercitan la migración.
    bases = sorted(carpeta.glob("*.db"), key=lambda b: -sum(filas(b).values()))[:6]
    errores = {e: None for b in bases for e in probar(trabajo, b, rutas)}
    print("\n".join(e.replace("\n", " ⏎ ") for e in errores))


if __name__ == "__main__":
    main()
