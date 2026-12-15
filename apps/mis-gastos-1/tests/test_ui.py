"""Pruebas de aceptación de la interfaz de Mis Gastos (specs/spec.md)."""

import re

import pytest
from playwright.sync_api import expect


def _guardar(pagina, monto, tipo):
    if monto is not None:
        pagina.get_by_test_id("gasto-monto").fill(monto)
    if tipo is not None:
        pagina.get_by_test_id("gasto-tipo").fill(tipo)
    pagina.get_by_test_id("gasto-guardar").click()


def _error_sin_mostrar(pagina):
    error = pagina.get_by_test_id("gasto-error")
    return error.count() == 1 and (error.is_hidden() or error.inner_text().strip() == "")


@pytest.mark.criterio("F1-C7")
def test_lista_vacia_muestra_mensaje(pagina):
    expect(pagina.get_by_test_id("gastos-lista")).to_have_count(1)
    vacio = pagina.get_by_test_id("gastos-vacio")
    expect(vacio).to_be_visible()
    expect(vacio).to_have_text("Aún no hay gastos registrados")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(0)


@pytest.mark.criterio("F1-C8")
def test_registrar_gasto_desde_formulario(pagina):
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_visible()

    _guardar(pagina, "12.5", "Comida")

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("gasto-item-monto")).to_have_text("12.50")
    expect(items.first.get_by_test_id("gasto-item-tipo")).to_have_text("Comida")
    expect(pagina.get_by_test_id("gasto-monto")).to_have_value("")
    expect(pagina.get_by_test_id("gasto-tipo")).to_have_value("")
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_hidden()


@pytest.mark.criterio("F1-C8")
def test_gasto_registrado_sigue_tras_recargar(pagina):
    _guardar(pagina, "12.5", "Comida")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(1)

    pagina.reload()

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("gasto-item-monto")).to_have_text("12.50")
    expect(items.first.get_by_test_id("gasto-item-tipo")).to_have_text("Comida")


@pytest.mark.criterio("F1-C9")
def test_monto_vacio_muestra_error(pagina, api):
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_visible()

    _guardar(pagina, None, "Comida")

    error = pagina.get_by_test_id("gasto-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El monto debe ser mayor que 0")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(0)
    assert api.get("/api/gastos").json() == []


@pytest.mark.criterio("F1-C9")
def test_monto_cero_muestra_error(pagina, api):
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_visible()

    _guardar(pagina, "0", "Comida")

    error = pagina.get_by_test_id("gasto-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El monto debe ser mayor que 0")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(0)
    assert api.get("/api/gastos").json() == []


@pytest.mark.criterio("F1-C10")
def test_tipo_vacio_muestra_error(pagina, api):
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_visible()

    _guardar(pagina, "10", None)

    error = pagina.get_by_test_id("gasto-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El tipo de gasto es obligatorio")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(0)
    assert api.get("/api/gastos").json() == []


@pytest.mark.criterio("F1-C11")
def test_error_se_limpia_al_guardar_bien(pagina):
    _guardar(pagina, None, "Comida")
    error = pagina.get_by_test_id("gasto-error")
    expect(error).to_be_visible()
    expect(error).to_have_text(re.compile(r"\S"))

    _guardar(pagina, "3", "Pan")

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("gasto-item-tipo")).to_have_text("Pan")
    assert _error_sin_mostrar(pagina), "gasto-error sigue visible con texto"


@pytest.mark.criterio("F1-C12")
def test_lista_muestra_gastos_de_api_mas_reciente_primero(pagina, api):
    assert api.post("/api/gastos", json={"monto": 5, "tipo": "Comida"}).status_code == 201
    assert api.post("/api/gastos", json={"monto": 20, "tipo": "Ocio"}).status_code == 201

    pagina.reload()

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(2)
    expect(items.nth(0).get_by_test_id("gasto-item-monto")).to_have_text("20.00")
    expect(items.nth(0).get_by_test_id("gasto-item-tipo")).to_have_text("Ocio")
    expect(items.nth(1).get_by_test_id("gasto-item-monto")).to_have_text("5.00")
    expect(items.nth(1).get_by_test_id("gasto-item-tipo")).to_have_text("Comida")
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_hidden()
