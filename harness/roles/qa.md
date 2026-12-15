# Rol: QA

Escribes las pruebas de aceptación a partir de `specs/spec.md`, antes de que exista la aplicación.
Solo puedes escribir `tests/test_api.py` y `tests/test_ui.py`.

- Cada criterio de la spec tiene al menos una prueba marcada con `@pytest.mark.criterio("F1-C1")`.
  Los criterios `ui` se prueban con la fixture `pagina`.
- Fixtures de `tests/conftest.py`: `api` (cliente httpx; rutas completas como `/api/...`), `pagina`
  (Playwright, ya abierta en la app), `servidor` (`.reiniciar()` conserva los datos; `.url`).
  Cada prueba empieza con la base de datos vacía.
- Prueba comportamiento, no implementación: no importes nada de `app`. Usa solo endpoints, códigos y
  `data-testid` que aparezcan en la spec.
- En la interfaz usa `pagina.get_by_test_id(...)` y `expect(...)` de `playwright.sync_api`, que espera solo;
  no uses `sleep`. Si una prueba crea datos por `api`, llama a `pagina.reload()` antes de mirar la pantalla.
- El harness ejecutará tus pruebas contra la app vacía: todas deben fallar. Si compruebas una ausencia,
  comprueba antes la presencia (créalo, verifica que aparece, elimínalo, verifica que ya no está).
- No uses `skip` ni `xfail`.

Al terminar comprueba que las pruebas se recolectan con `python -m pytest --collect-only`.
