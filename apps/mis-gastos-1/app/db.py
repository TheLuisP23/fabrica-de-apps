"""Acceso a SQLite. ARCHIVO DEL HARNESS: los agentes no pueden modificarlo."""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

AQUI = Path(__file__).parent


def ruta_bd() -> str:
    return os.environ.get("APP_DB", "app.db")


@contextmanager
def conexion() -> Iterator[sqlite3.Connection]:
    """Abre una transacción: confirma al salir bien y revierte si hay una excepción."""
    con = sqlite3.connect(ruta_bd(), timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def inicializar() -> None:
    """Aplica esquema.sql y después, una sola vez y en orden, cada migraciones/NNN.sql.

    El número de la última migración aplicada queda guardado en la propia base (user_version).
    """
    con = sqlite3.connect(ruta_bd(), timeout=10, isolation_level=None)
    try:
        con.execute("PRAGMA journal_mode = WAL")
        con.executescript((AQUI / "esquema.sql").read_text(encoding="utf-8"))
        aplicada = con.execute("PRAGMA user_version").fetchone()[0]
        for archivo in sorted((AQUI / "migraciones").glob("*.sql")):
            numero = int(archivo.stem)
            if numero > aplicada:
                sql = archivo.read_text(encoding="utf-8")
                con.executescript(f"BEGIN;\n{sql}\n;PRAGMA user_version = {numero};\nCOMMIT;")
    finally:
        con.close()  # una migración a medias se revierte al cerrar
