"""Arranque de la aplicación. ARCHIVO DEL HARNESS: los agentes no pueden modificarlo.

Garantiza lo que el despliegue necesita de cualquier app generada: /health con la
versión desplegada, la base de datos inicializada y el frontend servido en "/".
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from app.db import conexion, inicializar
from app.rutas import router


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    inicializar()
    yield


app = FastAPI(title="Aplicación generada", lifespan=ciclo_de_vida)
app.include_router(router, prefix="/api")


@app.get("/health")
def health() -> dict:
    with conexion() as con:
        con.execute("SELECT 1")
    return {"estado": "ok", "version": os.environ.get("APP_VERSION", "local")}


@app.api_route("/api/{resto:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
def ruta_inexistente(resto: str):
    # En la "fase roja" una ruta sin implementar responde 501 y no 404, para que un
    # test del tipo "si no existe responde 404" no pase por casualidad sobre la app vacía.
    if os.environ.get("APP_FASE_ROJA") == "1":
        raise HTTPException(501, "Sin implementar")
    raise HTTPException(404, "Ruta no encontrada")


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="web")
