import pytest
from playwright.sync_api import expect


def agregar(pagina, descripcion, monto, categoria):
    pagina.get_by_test_id("descripcion").fill(descripcion)
    pagina.get_by_test_id("monto").fill(monto)
    pagina.get_by_test_id("categoria").select_option(categoria)
    pagina.get_by_test_id("agregar").click()
    expect(pagina.get_by_test_id("gasto").filter(has_text=descripcion)).to_be_visible()


@pytest.mark.criterio("F1-C3")
def test_agregar(pagina):
    agregar(pagina, "Almuerzo", "10.50", "comida")
    expect(pagina.get_by_test_id("descripcion")).to_have_value("")


@pytest.mark.criterio("F1-C4")
def test_error_visible(pagina):
    pagina.get_by_test_id("monto").fill("5")
    pagina.get_by_test_id("agregar").click()
    expect(pagina.get_by_test_id("error")).to_be_visible()


@pytest.mark.criterio("F2-C2")
def test_muestra_total(pagina):
    agregar(pagina, "Almuerzo", "10.50", "comida")
    agregar(pagina, "Bus", "4.50", "transporte")
    pagina.reload()
    expect(pagina.get_by_test_id("gasto")).to_have_count(2)
    expect(pagina.get_by_test_id("total")).to_contain_text("15.00")


@pytest.mark.criterio("F3-C1")
def test_filtrar(pagina):
    agregar(pagina, "Almuerzo", "10.50", "comida")
    agregar(pagina, "Bus", "4.50", "transporte")
    pagina.get_by_test_id("filtro").select_option("transporte")
    expect(pagina.get_by_test_id("gasto")).to_have_count(1)
    expect(pagina.get_by_test_id("gasto")).to_contain_text("Bus")
    expect(pagina.get_by_test_id("total")).to_contain_text("4.50")


@pytest.mark.criterio("F4-C1")
def test_eliminar(pagina):
    agregar(pagina, "Almuerzo", "10.50", "comida")
    pagina.get_by_test_id("eliminar").click()
    expect(pagina.get_by_test_id("gasto")).to_have_count(0)


@pytest.mark.criterio("F5-C2")
def test_nota_visible(pagina):
    pagina.get_by_test_id("nota").fill("con Ana")
    agregar(pagina, "Almuerzo", "10.50", "comida")
    expect(pagina.get_by_test_id("gasto")).to_contain_text("con Ana")
