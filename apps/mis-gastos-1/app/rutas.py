"""Endpoints de la API. Todas las rutas cuelgan de /api (el prefijo lo pone main.py)."""

import json
import math

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.db import conexion

router = APIRouter()

TIPO_MAX = 50


def _fila_a_gasto(fila) -> dict:
    return {"id": fila["id"], "monto": fila["monto"], "tipo": fila["tipo"]}


def _validar(cuerpo) -> tuple[float, str]:
    if not isinstance(cuerpo, dict):
        raise HTTPException(422, "El cuerpo debe ser un objeto JSON")

    monto = cuerpo.get("monto")
    if (
        isinstance(monto, bool)
        or not isinstance(monto, (int, float))
        or not math.isfinite(monto)
        or monto <= 0
    ):
        raise HTTPException(422, "El monto debe ser un número mayor que 0")

    tipo = cuerpo.get("tipo")
    if not isinstance(tipo, str):
        raise HTTPException(422, "El tipo de gasto es obligatorio")
    tipo = tipo.strip()
    if not tipo:
        raise HTTPException(422, "El tipo de gasto es obligatorio")
    if len(tipo) > TIPO_MAX:
        raise HTTPException(422, f"El tipo de gasto no puede superar {TIPO_MAX} caracteres")

    return monto, tipo


@router.post("/gastos", status_code=201)
async def crear_gasto(request: Request):
    try:
        cuerpo = json.loads(await request.body())
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(422, "JSON inválido") from None

    monto, tipo = _validar(cuerpo)
    with conexion() as con:
        cursor = con.execute(
            "INSERT INTO gastos (monto, tipo) VALUES (?, ?)", (monto, tipo)
        )
        fila = con.execute(
            "SELECT id, monto, tipo FROM gastos WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return JSONResponse(_fila_a_gasto(fila), status_code=201)


@router.get("/gastos")
def listar_gastos() -> list[dict]:
    with conexion() as con:
        filas = con.execute("SELECT id, monto, tipo FROM gastos ORDER BY id DESC").fetchall()
    return [_fila_a_gasto(f) for f in filas]
