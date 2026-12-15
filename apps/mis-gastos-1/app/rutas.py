"""Endpoints de la API. Todas las rutas cuelgan de /api (el prefijo lo pone main.py)."""

import json
import math
import sqlite3

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.db import conexion

router = APIRouter()

TIPO_MAX = 50
NOMBRE_MAX = 50
CLASES = ("gasto", "ingreso")
DUPLICADA = "Ya existe una categoría con ese nombre"


def _fila_a_gasto(fila) -> dict:
    return {"id": fila["id"], "monto": fila["monto"], "tipo": fila["tipo"]}


def _fila_a_categoria(fila) -> dict:
    return {"id": fila["id"], "nombre": fila["nombre"], "clase": fila["clase"]}


async def _leer_cuerpo(request: Request) -> dict:
    try:
        cuerpo = json.loads(await request.body())
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(422, "JSON inválido") from None
    if not isinstance(cuerpo, dict):
        raise HTTPException(422, "El cuerpo debe ser un objeto JSON")
    return cuerpo


def _texto_obligatorio(valor, maximo: int, mensaje: str) -> str:
    if not isinstance(valor, str):
        raise HTTPException(422, mensaje)
    valor = valor.strip()
    if not valor:
        raise HTTPException(422, mensaje)
    if len(valor) > maximo:
        raise HTTPException(422, f"No puede superar {maximo} caracteres")
    return valor


def _validar(cuerpo: dict, clase: str) -> tuple[float, str]:
    """Valida un movimiento (gasto o ingreso) cuyo tipo debe ser una categoría de `clase`."""
    monto = cuerpo.get("monto")
    if (
        isinstance(monto, bool)
        or not isinstance(monto, (int, float))
        or not math.isfinite(monto)
        or monto <= 0
    ):
        raise HTTPException(422, "El monto debe ser un número mayor que 0")

    tipo = _texto_obligatorio(cuerpo.get("tipo"), TIPO_MAX, f"El tipo de {clase} es obligatorio")
    return monto, tipo


def _crear_movimiento(tabla: str, clase: str, cuerpo: dict) -> dict:
    monto, tipo = _validar(cuerpo, clase)
    with conexion() as con:
        existe = con.execute(
            "SELECT 1 FROM categorias WHERE clase = ? AND nombre = ?", (clase, tipo)
        ).fetchone()
        if existe is None:
            raise HTTPException(422, f"El tipo debe ser una categoría de {clase} existente")
        # `tabla` solo puede ser "gastos" o "ingresos" (lo fija el código, no el usuario).
        cursor = con.execute(f"INSERT INTO {tabla} (monto, tipo) VALUES (?, ?)", (monto, tipo))
        fila = con.execute(
            f"SELECT id, monto, tipo FROM {tabla} WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return _fila_a_gasto(fila)


def _listar_movimientos(tabla: str) -> list[dict]:
    with conexion() as con:
        filas = con.execute(f"SELECT id, monto, tipo FROM {tabla} ORDER BY id DESC").fetchall()
    return [_fila_a_gasto(f) for f in filas]


# ------------------------------------------------------------------ Gastos


@router.post("/gastos", status_code=201)
async def crear_gasto(request: Request):
    cuerpo = await _leer_cuerpo(request)
    return JSONResponse(_crear_movimiento("gastos", "gasto", cuerpo), status_code=201)


@router.get("/gastos")
def listar_gastos() -> list[dict]:
    return _listar_movimientos("gastos")


# ---------------------------------------------------------------- Ingresos


@router.post("/ingresos", status_code=201)
async def crear_ingreso(request: Request):
    cuerpo = await _leer_cuerpo(request)
    return JSONResponse(_crear_movimiento("ingresos", "ingreso", cuerpo), status_code=201)


@router.get("/ingresos")
def listar_ingresos() -> list[dict]:
    return _listar_movimientos("ingresos")


# -------------------------------------------------------------- Categorías


@router.post("/categorias", status_code=201)
async def crear_categoria(request: Request):
    cuerpo = await _leer_cuerpo(request)
    nombre = _texto_obligatorio(
        cuerpo.get("nombre"), NOMBRE_MAX, "El nombre de la categoría es obligatorio"
    )
    clase = cuerpo.get("clase")
    if not isinstance(clase, str) or clase not in CLASES:
        raise HTTPException(422, 'La clase debe ser "gasto" o "ingreso"')

    with conexion() as con:
        existe = con.execute(
            "SELECT 1 FROM categorias WHERE clase = ? AND nombre = ?", (clase, nombre)
        ).fetchone()
        if existe is not None:
            raise HTTPException(409, DUPLICADA)
        try:
            cursor = con.execute(
                "INSERT INTO categorias (nombre, clase) VALUES (?, ?)", (nombre, clase)
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, DUPLICADA) from None
        fila = con.execute(
            "SELECT id, nombre, clase FROM categorias WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return JSONResponse(_fila_a_categoria(fila), status_code=201)


@router.get("/categorias")
def listar_categorias(clase: str | None = None) -> list[dict]:
    with conexion() as con:
        if clase is None:
            filas = con.execute("SELECT id, nombre, clase FROM categorias ORDER BY id").fetchall()
        elif clase in CLASES:
            filas = con.execute(
                "SELECT id, nombre, clase FROM categorias WHERE clase = ? ORDER BY id", (clase,)
            ).fetchall()
        else:
            raise HTTPException(422, 'La clase debe ser "gasto" o "ingreso"')
    return [_fila_a_categoria(f) for f in filas]


# ---------------------------------------------------------------- Reportes


def _resumen(con: sqlite3.Connection, tabla: str) -> dict:
    total = con.execute(f"SELECT COALESCE(SUM(monto), 0) FROM {tabla}").fetchone()[0]
    filas = con.execute(f"SELECT tipo, SUM(monto) AS total FROM {tabla} GROUP BY tipo").fetchall()
    por_tipo = [{"tipo": f["tipo"], "total": round(f["total"], 2)} for f in filas]
    # Total descendente; a igual total, tipo ascendente por punto de código (igual que BINARY).
    por_tipo.sort(key=lambda e: (-e["total"], e["tipo"]))
    return {"total": round(total, 2), "por_tipo": por_tipo}


@router.get("/reportes")
def reportes() -> dict:
    with conexion() as con:
        return {"gastos": _resumen(con, "gastos"), "ingresos": _resumen(con, "ingresos")}
