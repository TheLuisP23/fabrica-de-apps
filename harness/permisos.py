"""Qué archivos puede escribir cada rol. Lo usan el hook (antes) y las compuertas (después)."""

from collections.abc import Collection

BASE_FIJA = {"app/main.py", "app/db.py"}
VENDOR = "app/static/vendor/"  # bibliotecas de terceros que trae la plantilla
PRUEBAS = {"tests/test_api.py", "tests/test_ui.py"}


def puede_escribir(rol: str, relativa: str, congelados: Collection[str] = ()) -> bool:
    """`congelados`: archivos que además quedan bloqueados en esta ejecución."""
    if relativa in congelados:
        return False
    if rol == "qa":
        return relativa in PRUEBAS
    if rol == "implementador":
        return relativa.startswith("app/") and relativa not in BASE_FIJA and not relativa.startswith(VENDOR)
    return False
