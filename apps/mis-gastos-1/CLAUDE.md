# Aplicación generada por la fábrica

App web de un solo contenedor: FastAPI + SQLite + HTML/CSS/JS sin frameworks ni paso de build.
Trabajas sin supervisión humana dentro de una fábrica automática: nadie responderá preguntas.

| Ruta | Qué es | Quién la escribe |
|---|---|---|
| `specs/spec.md` | Contrato: funcionalidades, criterios, endpoints y `data-testid` | harness (solo lectura) |
| `tests/test_api.py`, `tests/test_ui.py` | Pruebas de aceptación | QA |
| `app/rutas.py`, `app/esquema.sql`, `app/static/*`, otros módulos en `app/` | La aplicación | implementador |
| `app/main.py`, `app/db.py`, `tests/conftest.py`, `Dockerfile`, `requirements.txt`, `pytest.ini` | Base fija | nadie: el harness las restaura si cambian |

## Reglas

- La spec manda. Lo que no está en la spec no se construye.
- Solo están instaladas las dependencias de `requirements.txt`; no se pueden agregar otras.
- El frontend no carga nada de internet (ni CDN, ni fuentes): la app debe funcionar aislada.
- SQL siempre con parámetros (`?`). Al mostrar texto del usuario en HTML usa `textContent`.
- Interfaz y mensajes en el idioma de la spec.
- Base de datos: en una app nueva, todas las tablas van en `app/esquema.sql`. Si estás modificando una app en uso,
  ese archivo está congelado y los cambios van en `app/migraciones/001.sql`, `002.sql`... (la siguiente libre).
  `app/db.py` aplica cada migración una sola vez y dentro de una transacción: no escribas `BEGIN` ni `COMMIT`.
  Las migraciones agregan; nunca borran tablas ni filas.

## Comandos

```bash
python -m pytest                       # todas las pruebas
python -m pytest tests/test_api.py -k nombre
python -m ruff check app
```
