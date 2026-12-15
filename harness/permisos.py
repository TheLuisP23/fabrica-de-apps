"""Qué archivos puede escribir cada rol. Lo usan el hook (antes) y las compuertas (después)."""

BASE_FIJA = {"app/main.py", "app/db.py"}
PRUEBAS = {"tests/test_api.py", "tests/test_ui.py"}


def puede_escribir(rol: str, relativa: str) -> bool:
    if rol == "qa":
        return relativa in PRUEBAS
    if rol == "implementador":
        return relativa.startswith("app/") and relativa not in BASE_FIJA
    return False
