"""Acceso a SQLite. ARCHIVO DEL HARNESS: los agentes no pueden modificarlo."""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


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
    esquema = (Path(__file__).parent / "esquema.sql").read_text(encoding="utf-8")
    con = sqlite3.connect(ruta_bd(), timeout=10)
    try:
        con.execute("PRAGMA journal_mode = WAL")
        con.executescript(esquema)
    finally:
        con.close()
