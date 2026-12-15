# Fábrica de aplicaciones

Este archivo es para quien modifica la fábrica. Las reglas de los agentes que construyen apps están en
`plantilla/CLAUDE.md` y `harness/roles/`.

- `harness/` orquestador y compuertas · `plantilla/` base de cada app · `infra/` Terraform y scripts del servidor
- `apps/` lo escribe el workflow: no lo edites a mano.
- Una regla nueva para los agentes se respalda con una compuerta en `harness/compuertas.py` y una prueba en
  `tests/test_harness.py` que demuestre que se cierra.
- Las restricciones del contenedor están en `infra/gestionar.sh` y `infra/probar-imagen.sh`: cámbialas juntas.

Verificar: `ruff check .`, `python -m pytest`, `terraform -chdir=infra validate`.
