from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from app.db import conexion

router = APIRouter()
Categoria = Literal["comida", "transporte", "otros"]


class GastoNuevo(BaseModel):
    descripcion: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    monto: float = Field(ge=0.01, le=10_000_000)
    categoria: Categoria
    nota: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""


def a_json(fila) -> dict:
    return {
        "id": fila["id"],
        "descripcion": fila["descripcion"],
        "monto": fila["centavos"] / 100,
        "categoria": fila["categoria"],
        "nota": fila["nota"],
    }


@router.post("/gastos", status_code=201)
def crear(gasto: GastoNuevo) -> dict:
    with conexion() as con:
        fila = con.execute(
            "INSERT INTO gastos (descripcion, centavos, categoria, nota) VALUES (?, ?, ?, ?) RETURNING *",
            (gasto.descripcion, round(gasto.monto * 100), gasto.categoria, gasto.nota),
        ).fetchone()
    return a_json(fila)


@router.get("/gastos")
def listar(categoria: Categoria | None = None) -> dict:
    with conexion() as con:
        filas = con.execute(
            "SELECT * FROM gastos WHERE ? IS NULL OR categoria = ? ORDER BY id DESC", (categoria, categoria)
        ).fetchall()
    return {"gastos": [a_json(f) for f in filas], "total": sum(f["centavos"] for f in filas) / 100}


@router.delete("/gastos/{gasto_id}", status_code=204)
def eliminar(gasto_id: int) -> None:
    with conexion() as con:
        if con.execute("DELETE FROM gastos WHERE id = ?", (gasto_id,)).rowcount == 0:
            raise HTTPException(404, "El gasto no existe")
