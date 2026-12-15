"""Pruebas de aceptación de la interfaz de Mis Gastos (specs/spec.md)."""

import re

import pytest
from playwright.sync_api import expect

AZUL_PRIMARIO = "rgb(13, 110, 253)"
PAGINAS = ["/", "/ingresos.html", "/categorias.html", "/reportes.html"]


def _guardar(pagina, monto, tipo):
    if monto is not None:
        pagina.get_by_test_id("gasto-monto").fill(monto)
    if tipo is not None:
        pagina.get_by_test_id("gasto-tipo").fill(tipo)
    pagina.get_by_test_id("gasto-guardar").click()


def _error_sin_mostrar(pagina):
    error = pagina.get_by_test_id("gasto-error")
    return error.count() == 1 and (error.is_hidden() or error.inner_text().strip() == "")


def _oculto_o_vacio(localizador):
    return localizador.count() == 1 and (
        localizador.is_hidden() or localizador.inner_text().strip() == ""
    )


def _clase(nombre):
    return re.compile(rf"(^|\s){re.escape(nombre)}(\s|$)")


def _crear_categoria(api, nombre, clase):
    r = api.post("/api/categorias", json={"nombre": nombre, "clase": clase})
    assert r.status_code == 201, f"crear categoría {nombre}/{clase} respondió {r.status_code}"


def _crear_gasto(api, monto, tipo):
    r = api.post("/api/gastos", json={"monto": monto, "tipo": tipo})
    assert r.status_code == 201, f"crear gasto {monto}/{tipo} respondió {r.status_code}"


def _crear_ingreso(api, monto, tipo):
    r = api.post("/api/ingresos", json={"monto": monto, "tipo": tipo})
    assert r.status_code == 201, f"crear ingreso {monto}/{tipo} respondió {r.status_code}"


def _guardar_gasto(pagina, monto, tipo):
    if monto is not None:
        pagina.get_by_test_id("gasto-monto").fill(monto)
    if tipo is not None:
        pagina.get_by_test_id("gasto-tipo").select_option(tipo)
    pagina.get_by_test_id("gasto-guardar").click()


def _guardar_ingreso(pagina, monto, tipo):
    if monto is not None:
        pagina.get_by_test_id("ingreso-monto").fill(monto)
    if tipo is not None:
        pagina.get_by_test_id("ingreso-tipo").select_option(tipo)
    pagina.get_by_test_id("ingreso-guardar").click()


def _guardar_categoria(pagina, nombre, clase):
    if nombre is not None:
        pagina.get_by_test_id("categoria-nombre").fill(nombre)
    if clase is not None:
        pagina.get_by_test_id("categoria-clase").select_option(clase)
    pagina.get_by_test_id("categoria-guardar").click()


def _ir(pagina, servidor, ruta):
    pagina.goto(servidor.url + ruta)


def _expect_opciones(select, esperadas):
    """esperadas: lista de (texto, value)."""
    opciones = select.locator("option")
    expect(opciones).to_have_count(len(esperadas))
    expect(opciones).to_have_text([texto for texto, _ in esperadas])
    for i, (_, valor) in enumerate(esperadas):
        expect(opciones.nth(i)).to_have_attribute("value", valor)


def _ancho(barra):
    return barra.evaluate("e => e.style.width")


# ---------------------------------------------------------------- F1 · Gastos


@pytest.mark.criterio("F1-C7")
def test_lista_vacia_muestra_mensaje(pagina):
    expect(pagina.get_by_test_id("gastos-lista")).to_have_count(1)
    vacio = pagina.get_by_test_id("gastos-vacio")
    expect(vacio).to_be_visible()
    expect(vacio).to_have_text("Aún no hay gastos registrados")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(0)


@pytest.mark.criterio("F1-C8")
def test_registrar_gasto_desde_formulario(pagina, api):
    _crear_categoria(api, "Comida", "gasto")
    pagina.reload()
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_visible()

    _guardar_gasto(pagina, "12.5", "Comida")

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("gasto-item-monto")).to_have_text("12.50")
    expect(items.first.get_by_test_id("gasto-item-tipo")).to_have_text("Comida")
    expect(pagina.get_by_test_id("gasto-monto")).to_have_value("")
    expect(pagina.get_by_test_id("gasto-tipo")).to_have_value("")
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_hidden()


@pytest.mark.criterio("F1-C8")
def test_gasto_registrado_sigue_tras_recargar(pagina, api):
    _crear_categoria(api, "Comida", "gasto")
    pagina.reload()

    _guardar_gasto(pagina, "12.5", "Comida")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(1)

    pagina.reload()

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("gasto-item-monto")).to_have_text("12.50")
    expect(items.first.get_by_test_id("gasto-item-tipo")).to_have_text("Comida")


@pytest.mark.criterio("F1-C9")
def test_monto_vacio_muestra_error(pagina, api):
    _crear_categoria(api, "Comida", "gasto")
    pagina.reload()
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_visible()

    _guardar_gasto(pagina, None, "Comida")

    error = pagina.get_by_test_id("gasto-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El monto debe ser mayor que 0")
    expect(pagina.get_by_test_id("gasto-item")).to_have_count(0)
    assert api.get("/api/gastos").json() == []


@pytest.mark.criterio("F1-C9")
def test_monto_cero_muestra_error(pagina, api):
    _crear_categoria(api, "Comida", "gasto")
    pagina.reload()
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_visible()

    _guardar_gasto(pagina, "0", "Comida")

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
def test_error_se_limpia_al_guardar_bien(pagina, api):
    _crear_categoria(api, "Pan", "gasto")
    pagina.reload()

    _guardar_gasto(pagina, None, None)
    error = pagina.get_by_test_id("gasto-error")
    expect(error).to_be_visible()
    expect(error).to_have_text(re.compile(r"\S"))

    _guardar_gasto(pagina, "3", "Pan")

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("gasto-item-tipo")).to_have_text("Pan")
    assert _error_sin_mostrar(pagina), "gasto-error sigue visible con texto"


@pytest.mark.criterio("F1-C12")
def test_lista_muestra_gastos_de_api_mas_reciente_primero(pagina, api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Ocio", "gasto")
    _crear_gasto(api, 5, "Comida")
    _crear_gasto(api, 20, "Ocio")

    pagina.reload()

    items = pagina.get_by_test_id("gasto-item")
    expect(items).to_have_count(2)
    expect(items.nth(0).get_by_test_id("gasto-item-monto")).to_have_text("20.00")
    expect(items.nth(0).get_by_test_id("gasto-item-tipo")).to_have_text("Ocio")
    expect(items.nth(1).get_by_test_id("gasto-item-monto")).to_have_text("5.00")
    expect(items.nth(1).get_by_test_id("gasto-item-tipo")).to_have_text("Comida")
    expect(pagina.get_by_test_id("gastos-vacio")).to_be_hidden()


@pytest.mark.criterio("F1-C14")
def test_select_de_gasto_solo_muestra_categorias_de_gasto(pagina, api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Ocio", "gasto")

    pagina.reload()

    select = pagina.get_by_test_id("gasto-tipo")
    _expect_opciones(
        select, [("Elige una categoría", ""), ("Comida", "Comida"), ("Ocio", "Ocio")]
    )
    expect(select).to_have_value("")
    expect(select.locator("option", has_text="Sueldo")).to_have_count(0)
    expect(pagina.get_by_test_id("gasto-sin-categorias")).to_have_count(1)
    expect(pagina.get_by_test_id("gasto-sin-categorias")).to_be_hidden()


@pytest.mark.criterio("F1-C15")
def test_sin_categorias_de_gasto_muestra_aviso(pagina):
    aviso = pagina.get_by_test_id("gasto-sin-categorias")
    expect(aviso).to_be_visible()
    expect(aviso).to_have_text("Primero crea una categoría de gastos en Categorías")
    _expect_opciones(pagina.get_by_test_id("gasto-tipo"), [("Elige una categoría", "")])


# ------------------------------------------------------------- F2 · Bootstrap


def _expect_navbar_bootstrap5(pagina):
    nav = pagina.get_by_test_id("navegacion")
    expect(nav).to_have_count(1)
    expect(nav).to_have_class(_clase("navbar"))
    expect(nav).to_have_class(_clase("navbar-expand"))


@pytest.mark.criterio("F2-C1")
def test_pagina_principal_usa_bootstrap5(pagina):
    guardar = pagina.get_by_test_id("gasto-guardar")
    expect(guardar).to_have_class(_clase("btn"))
    expect(guardar).to_have_class(_clase("btn-primary"))
    expect(guardar).to_have_css("background-color", AZUL_PRIMARIO)
    expect(pagina.get_by_test_id("gasto-monto")).to_have_class(_clase("form-control"))
    _expect_navbar_bootstrap5(pagina)
    nav = pagina.get_by_test_id("navegacion")
    expect(nav).not_to_have_class(_clase("navbar-default"))
    expect(nav.get_by_test_id("nav-gastos")).to_have_class(_clase("nav-link"))


@pytest.mark.criterio("F2-C2")
def test_otras_pantallas_usan_bootstrap5(pagina, servidor):
    _ir(pagina, servidor, "/ingresos.html")
    guardar = pagina.get_by_test_id("ingreso-guardar")
    expect(guardar).to_have_class(_clase("btn"))
    expect(guardar).to_have_class(_clase("btn-primary"))
    expect(guardar).to_have_css("background-color", AZUL_PRIMARIO)
    expect(pagina.get_by_test_id("ingreso-monto")).to_have_class(_clase("form-control"))
    _expect_navbar_bootstrap5(pagina)

    _ir(pagina, servidor, "/categorias.html")
    guardar = pagina.get_by_test_id("categoria-guardar")
    expect(guardar).to_have_class(_clase("btn"))
    expect(guardar).to_have_class(_clase("btn-primary"))
    expect(guardar).to_have_css("background-color", AZUL_PRIMARIO)
    expect(pagina.get_by_test_id("categoria-nombre")).to_have_class(_clase("form-control"))
    _expect_navbar_bootstrap5(pagina)

    _ir(pagina, servidor, "/reportes.html")
    _expect_navbar_bootstrap5(pagina)


@pytest.mark.criterio("F2-C3")
def test_paginas_enlazan_solo_bootstrap5(pagina, servidor):
    for ruta in PAGINAS:
        _ir(pagina, servidor, ruta)
        expect(
            pagina.locator('link[href*="vendor/bootstrap5/css/bootstrap.min.css"]'),
            f"{ruta}: debe enlazar Bootstrap 5 una vez",
        ).to_have_count(1)
        expect(
            pagina.locator('link[href*="vendor/bootstrap/css/"]'),
            f"{ruta}: no debe enlazar Bootstrap 3",
        ).to_have_count(0)
        expect(
            pagina.locator('script[src*="jquery"], script[src*="vendor/bootstrap/js/"]'),
            f"{ruta}: no debe cargar jQuery ni el JS de Bootstrap 3",
        ).to_have_count(0)


# ------------------------------------------------------------ F3 · Navegación


@pytest.mark.criterio("F3-C1")
def test_pantalla_principal_tiene_titulo_y_navegacion(pagina):
    expect(pagina.get_by_test_id("pantalla-titulo")).to_have_text("Gastos")
    nav = pagina.get_by_test_id("navegacion")
    for testid, texto in [
        ("nav-gastos", "Gastos"),
        ("nav-ingresos", "Ingresos"),
        ("nav-categorias", "Categorías"),
        ("nav-reportes", "Reportes"),
    ]:
        enlace = nav.get_by_test_id(testid)
        expect(enlace).to_be_visible()
        expect(enlace).to_have_text(texto)


@pytest.mark.criterio("F3-C2")
def test_navegar_a_ingresos(pagina):
    pagina.get_by_test_id("nav-ingresos").click()

    expect(pagina).to_have_url(re.compile(r"/ingresos\.html$"))
    expect(pagina.get_by_test_id("pantalla-titulo")).to_have_text("Ingresos")
    expect(pagina.get_by_test_id("ingreso-monto")).to_be_visible()
    expect(pagina.get_by_test_id("gasto-monto")).to_have_count(0)


@pytest.mark.criterio("F3-C3")
def test_navegar_entre_pantallas(pagina, servidor):
    pagina.get_by_test_id("nav-categorias").click()
    expect(pagina).to_have_url(re.compile(r"/categorias\.html$"))
    expect(pagina.get_by_test_id("pantalla-titulo")).to_have_text("Categorías")

    pagina.get_by_test_id("nav-reportes").click()
    expect(pagina).to_have_url(re.compile(r"/reportes\.html$"))
    expect(pagina.get_by_test_id("pantalla-titulo")).to_have_text("Reportes")

    pagina.get_by_test_id("nav-gastos").click()
    expect(pagina).to_have_url(servidor.url + "/")
    expect(pagina.get_by_test_id("pantalla-titulo")).to_have_text("Gastos")


# ------------------------------------------------------------ F4 · Categorías


@pytest.mark.criterio("F4-C7")
def test_categorias_vacias(pagina, servidor):
    _ir(pagina, servidor, "/categorias.html")

    vacio_gasto = pagina.get_by_test_id("categorias-gasto-vacio")
    expect(vacio_gasto).to_be_visible()
    expect(vacio_gasto).to_have_text("Aún no hay categorías de gastos")
    vacio_ingreso = pagina.get_by_test_id("categorias-ingreso-vacio")
    expect(vacio_ingreso).to_be_visible()
    expect(vacio_ingreso).to_have_text("Aún no hay categorías de ingresos")
    expect(pagina.get_by_test_id("categoria-gasto-item")).to_have_count(0)
    expect(pagina.get_by_test_id("categoria-ingreso-item")).to_have_count(0)
    expect(pagina.get_by_test_id("categoria-clase")).to_have_value("gasto")


@pytest.mark.criterio("F4-C8")
def test_crear_categorias_desde_formulario(pagina, servidor):
    _ir(pagina, servidor, "/categorias.html")
    expect(pagina.get_by_test_id("categorias-gasto-vacio")).to_be_visible()

    _guardar_categoria(pagina, "Comida", "gasto")
    expect(pagina.get_by_test_id("categoria-gasto-item")).to_have_count(1)
    _guardar_categoria(pagina, "Sueldo", "ingreso")

    gasto_items = pagina.get_by_test_id("categoria-gasto-item")
    ingreso_items = pagina.get_by_test_id("categoria-ingreso-item")
    expect(gasto_items).to_have_count(1)
    expect(gasto_items.first).to_have_text("Comida")
    expect(ingreso_items).to_have_count(1)
    expect(ingreso_items.first).to_have_text("Sueldo")
    expect(pagina.get_by_test_id("categoria-nombre")).to_have_value("")
    expect(pagina.get_by_test_id("categorias-gasto-vacio")).to_be_hidden()
    expect(pagina.get_by_test_id("categorias-ingreso-vacio")).to_be_hidden()

    pagina.reload()

    gasto_items = pagina.get_by_test_id("categoria-gasto-item")
    ingreso_items = pagina.get_by_test_id("categoria-ingreso-item")
    expect(gasto_items).to_have_count(1)
    expect(gasto_items.first).to_have_text("Comida")
    expect(ingreso_items).to_have_count(1)
    expect(ingreso_items.first).to_have_text("Sueldo")


@pytest.mark.criterio("F4-C9")
def test_categoria_sin_nombre_muestra_error(pagina, servidor, api):
    _ir(pagina, servidor, "/categorias.html")
    expect(pagina.get_by_test_id("categorias-gasto-vacio")).to_be_visible()

    _guardar_categoria(pagina, None, None)
    error = pagina.get_by_test_id("categoria-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El nombre de la categoría es obligatorio")

    _guardar_categoria(pagina, "   ", None)
    expect(error).to_be_visible()
    expect(error).to_have_text("El nombre de la categoría es obligatorio")

    expect(pagina.get_by_test_id("categoria-gasto-item")).to_have_count(0)
    assert api.get("/api/categorias").json() == []


@pytest.mark.criterio("F4-C10")
def test_categoria_duplicada_muestra_error(pagina, servidor, api):
    _crear_categoria(api, "Comida", "gasto")
    _ir(pagina, servidor, "/categorias.html")
    expect(pagina.get_by_test_id("categoria-gasto-item")).to_have_count(1)

    _guardar_categoria(pagina, "Comida", None)

    error = pagina.get_by_test_id("categoria-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("Ya existe una categoría con ese nombre")
    expect(pagina.get_by_test_id("categoria-gasto-item")).to_have_count(1)


@pytest.mark.criterio("F4-C11")
def test_error_de_categoria_se_limpia_al_guardar_bien(pagina, servidor):
    _ir(pagina, servidor, "/categorias.html")

    _guardar_categoria(pagina, None, None)
    error = pagina.get_by_test_id("categoria-error")
    expect(error).to_be_visible()
    expect(error).to_have_text(re.compile(r"\S"))

    _guardar_categoria(pagina, "Ocio", None)

    items = pagina.get_by_test_id("categoria-gasto-item")
    expect(items).to_have_count(1)
    expect(items.first).to_have_text("Ocio")
    assert _oculto_o_vacio(error), "categoria-error sigue visible con texto"


# -------------------------------------------------------------- F5 · Ingresos


@pytest.mark.criterio("F5-C8")
def test_ingresos_vacios_y_sin_categorias(pagina, servidor):
    _ir(pagina, servidor, "/ingresos.html")

    vacio = pagina.get_by_test_id("ingresos-vacio")
    expect(vacio).to_be_visible()
    expect(vacio).to_have_text("Aún no hay ingresos registrados")
    expect(pagina.get_by_test_id("ingreso-item")).to_have_count(0)
    aviso = pagina.get_by_test_id("ingreso-sin-categorias")
    expect(aviso).to_be_visible()
    expect(aviso).to_have_text("Primero crea una categoría de ingresos en Categorías")


@pytest.mark.criterio("F5-C9")
def test_select_de_ingreso_solo_muestra_categorias_de_ingreso(pagina, servidor, api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Efectivo", "ingreso")

    _ir(pagina, servidor, "/ingresos.html")

    select = pagina.get_by_test_id("ingreso-tipo")
    _expect_opciones(
        select,
        [("Elige una categoría", ""), ("Sueldo", "Sueldo"), ("Efectivo", "Efectivo")],
    )
    expect(select).to_have_value("")
    expect(select.locator("option", has_text="Comida")).to_have_count(0)
    expect(pagina.get_by_test_id("ingreso-sin-categorias")).to_have_count(1)
    expect(pagina.get_by_test_id("ingreso-sin-categorias")).to_be_hidden()


@pytest.mark.criterio("F5-C10")
def test_registrar_ingreso_desde_formulario(pagina, servidor, api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _ir(pagina, servidor, "/ingresos.html")
    expect(pagina.get_by_test_id("ingresos-vacio")).to_be_visible()

    _guardar_ingreso(pagina, "1500", "Sueldo")

    items = pagina.get_by_test_id("ingreso-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("ingreso-item-monto")).to_have_text("1500.00")
    expect(items.first.get_by_test_id("ingreso-item-tipo")).to_have_text("Sueldo")
    expect(pagina.get_by_test_id("ingreso-monto")).to_have_value("")
    expect(pagina.get_by_test_id("ingreso-tipo")).to_have_value("")
    expect(pagina.get_by_test_id("ingresos-vacio")).to_be_hidden()

    pagina.reload()

    items = pagina.get_by_test_id("ingreso-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("ingreso-item-monto")).to_have_text("1500.00")
    expect(items.first.get_by_test_id("ingreso-item-tipo")).to_have_text("Sueldo")


@pytest.mark.criterio("F5-C11")
def test_ingreso_monto_vacio_muestra_error(pagina, servidor, api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _ir(pagina, servidor, "/ingresos.html")
    expect(pagina.get_by_test_id("ingresos-vacio")).to_be_visible()

    _guardar_ingreso(pagina, None, "Sueldo")

    error = pagina.get_by_test_id("ingreso-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El monto debe ser mayor que 0")
    expect(pagina.get_by_test_id("ingreso-item")).to_have_count(0)
    assert api.get("/api/ingresos").json() == []


@pytest.mark.criterio("F5-C11")
def test_ingreso_monto_cero_muestra_error(pagina, servidor, api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _ir(pagina, servidor, "/ingresos.html")
    expect(pagina.get_by_test_id("ingresos-vacio")).to_be_visible()

    _guardar_ingreso(pagina, "0", "Sueldo")

    error = pagina.get_by_test_id("ingreso-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El monto debe ser mayor que 0")
    expect(pagina.get_by_test_id("ingreso-item")).to_have_count(0)
    assert api.get("/api/ingresos").json() == []


@pytest.mark.criterio("F5-C11")
def test_ingreso_sin_tipo_muestra_error(pagina, servidor, api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _ir(pagina, servidor, "/ingresos.html")
    expect(pagina.get_by_test_id("ingresos-vacio")).to_be_visible()
    expect(pagina.get_by_test_id("ingreso-tipo").locator("option")).to_have_count(2)

    _guardar_ingreso(pagina, "100", "")

    error = pagina.get_by_test_id("ingreso-error")
    expect(error).to_be_visible()
    expect(error).to_have_text("El tipo de ingreso es obligatorio")
    expect(pagina.get_by_test_id("ingreso-item")).to_have_count(0)
    assert api.get("/api/ingresos").json() == []


@pytest.mark.criterio("F5-C12")
def test_error_de_ingreso_se_limpia_al_guardar_bien(pagina, servidor, api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _ir(pagina, servidor, "/ingresos.html")

    _guardar_ingreso(pagina, None, None)
    error = pagina.get_by_test_id("ingreso-error")
    expect(error).to_be_visible()
    expect(error).to_have_text(re.compile(r"\S"))

    _guardar_ingreso(pagina, "200", "Sueldo")

    items = pagina.get_by_test_id("ingreso-item")
    expect(items).to_have_count(1)
    expect(items.first.get_by_test_id("ingreso-item-tipo")).to_have_text("Sueldo")
    assert _oculto_o_vacio(error), "ingreso-error sigue visible con texto"


@pytest.mark.criterio("F5-C13")
def test_lista_muestra_ingresos_de_api_mas_reciente_primero(pagina, servidor, api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Efectivo", "ingreso")
    _crear_ingreso(api, 1000, "Sueldo")
    _crear_ingreso(api, 50, "Efectivo")

    _ir(pagina, servidor, "/ingresos.html")

    items = pagina.get_by_test_id("ingreso-item")
    expect(items).to_have_count(2)
    expect(items.nth(0).get_by_test_id("ingreso-item-monto")).to_have_text("50.00")
    expect(items.nth(0).get_by_test_id("ingreso-item-tipo")).to_have_text("Efectivo")
    expect(items.nth(1).get_by_test_id("ingreso-item-monto")).to_have_text("1000.00")
    expect(items.nth(1).get_by_test_id("ingreso-item-tipo")).to_have_text("Sueldo")
    expect(pagina.get_by_test_id("ingresos-vacio")).to_be_hidden()


# -------------------------------------------------------------- F6 · Reportes


def _expect_fila(fila, prefijo, categoria, monto, porcentaje):
    expect(fila.get_by_test_id(f"reporte-{prefijo}-categoria")).to_have_text(categoria)
    expect(fila.get_by_test_id(f"reporte-{prefijo}-monto")).to_have_text(monto)
    expect(fila.get_by_test_id(f"reporte-{prefijo}-porcentaje")).to_have_text(porcentaje)
    barra = fila.get_by_test_id(f"reporte-{prefijo}-barra")
    expect(barra).to_have_class(_clase("progress-bar"))
    assert _ancho(barra) == porcentaje


@pytest.mark.criterio("F6-C4")
def test_reportes_sin_datos(pagina, servidor):
    _ir(pagina, servidor, "/reportes.html")

    expect(pagina.get_by_test_id("reporte-gastos-total")).to_have_text("0.00")
    expect(pagina.get_by_test_id("reporte-ingresos-total")).to_have_text("0.00")
    vacio_g = pagina.get_by_test_id("reporte-gastos-vacio")
    expect(vacio_g).to_be_visible()
    expect(vacio_g).to_have_text("No hay gastos para mostrar")
    vacio_i = pagina.get_by_test_id("reporte-ingresos-vacio")
    expect(vacio_i).to_be_visible()
    expect(vacio_i).to_have_text("No hay ingresos para mostrar")
    expect(pagina.get_by_test_id("reporte-gasto-fila")).to_have_count(0)
    expect(pagina.get_by_test_id("reporte-ingreso-fila")).to_have_count(0)


@pytest.mark.criterio("F6-C5")
def test_reportes_con_gastos_e_ingresos(pagina, servidor, api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Ocio", "gasto")
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Efectivo", "ingreso")
    _crear_gasto(api, 5, "Comida")
    _crear_gasto(api, 20, "Ocio")
    _crear_gasto(api, 2.5, "Comida")
    _crear_ingreso(api, 1000, "Sueldo")
    _crear_ingreso(api, 250, "Efectivo")

    _ir(pagina, servidor, "/reportes.html")

    expect(pagina.get_by_test_id("reporte-gastos-total")).to_have_text("27.50")
    filas_g = pagina.get_by_test_id("reporte-gasto-fila")
    expect(filas_g).to_have_count(2)
    _expect_fila(filas_g.nth(0), "gasto", "Ocio", "20.00", "73%")
    _expect_fila(filas_g.nth(1), "gasto", "Comida", "7.50", "27%")

    expect(pagina.get_by_test_id("reporte-ingresos-total")).to_have_text("1250.00")
    filas_i = pagina.get_by_test_id("reporte-ingreso-fila")
    expect(filas_i).to_have_count(2)
    _expect_fila(filas_i.nth(0), "ingreso", "Sueldo", "1000.00", "80%")
    _expect_fila(filas_i.nth(1), "ingreso", "Efectivo", "250.00", "20%")

    expect(pagina.get_by_test_id("reporte-gastos-vacio")).to_be_hidden()
    expect(pagina.get_by_test_id("reporte-ingresos-vacio")).to_be_hidden()


@pytest.mark.criterio("F6-C6")
def test_reporte_se_actualiza_al_recargar(pagina, servidor, api):
    _crear_categoria(api, "Comida", "gasto")
    _ir(pagina, servidor, "/reportes.html")
    expect(pagina.get_by_test_id("reporte-gastos-vacio")).to_be_visible()
    expect(pagina.get_by_test_id("reporte-gasto-fila")).to_have_count(0)

    _crear_gasto(api, 8, "Comida")
    pagina.reload()

    filas = pagina.get_by_test_id("reporte-gasto-fila")
    expect(filas).to_have_count(1)
    _expect_fila(filas.first, "gasto", "Comida", "8.00", "100%")
    expect(pagina.get_by_test_id("reporte-gastos-total")).to_have_text("8.00")
    expect(pagina.get_by_test_id("reporte-ingreso-fila")).to_have_count(0)
