"""Pruebas de aceptación de la API de Mis Gastos (specs/spec.md)."""

import pytest


def _lista(api):
    r = api.get("/api/gastos")
    assert r.status_code == 200
    datos = r.json()
    assert isinstance(datos, list)
    return datos


def _ingresos(api):
    r = api.get("/api/ingresos")
    assert r.status_code == 200
    datos = r.json()
    assert isinstance(datos, list)
    return datos


def _categorias(api, clase=None):
    params = {"clase": clase} if clase is not None else None
    r = api.get("/api/categorias", params=params)
    assert r.status_code == 200
    datos = r.json()
    assert isinstance(datos, list)
    return datos


def _crear_categoria(api, nombre, clase):
    r = api.post("/api/categorias", json={"nombre": nombre, "clase": clase})
    assert r.status_code == 201, f"crear categoría {nombre}/{clase} respondió {r.status_code}"
    return r.json()


def _crear_gasto(api, monto, tipo):
    r = api.post("/api/gastos", json={"monto": monto, "tipo": tipo})
    assert r.status_code == 201, f"crear gasto {monto}/{tipo} respondió {r.status_code}"
    return r.json()


def _crear_ingreso(api, monto, tipo):
    r = api.post("/api/ingresos", json={"monto": monto, "tipo": tipo})
    assert r.status_code == 201, f"crear ingreso {monto}/{tipo} respondió {r.status_code}"
    return r.json()


# ---------------------------------------------------------------- F1 · Gastos


@pytest.mark.criterio("F1-C1")
def test_registrar_gasto_y_listarlo(api):
    _crear_categoria(api, "Comida", "gasto")

    r = api.post("/api/gastos", json={"monto": 12.5, "tipo": "Comida"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "monto": 12.5, "tipo": "Comida"}

    lista = _lista(api)
    assert lista == [{"id": 1, "monto": 12.5, "tipo": "Comida"}]


@pytest.mark.criterio("F1-C2")
def test_tipo_se_recorta(api):
    _crear_categoria(api, "Transporte", "gasto")

    r = api.post("/api/gastos", json={"monto": 10, "tipo": "  Transporte  "})
    assert r.status_code == 201
    assert r.json()["tipo"] == "Transporte"

    lista = _lista(api)
    assert len(lista) == 1
    assert lista[0]["tipo"] == "Transporte"


@pytest.mark.criterio("F1-C3")
def test_monto_invalido_responde_422(api):
    cuerpos = [
        {"monto": 0, "tipo": "Comida"},
        {"monto": -5, "tipo": "Comida"},
        {"monto": "abc", "tipo": "Comida"},
        {"tipo": "Comida"},
    ]
    for cuerpo in cuerpos:
        r = api.post("/api/gastos", json=cuerpo)
        assert r.status_code == 422, f"{cuerpo} respondió {r.status_code}"

    assert _lista(api) == []


@pytest.mark.criterio("F1-C4")
def test_tipo_invalido_responde_422(api):
    _crear_categoria(api, "Comida", "gasto")

    cuerpos = [
        {"monto": 5, "tipo": ""},
        {"monto": 5, "tipo": "   "},
        {"monto": 5},
        {"monto": 5, "tipo": "x" * 51},
    ]
    for cuerpo in cuerpos:
        r = api.post("/api/gastos", json=cuerpo)
        assert r.status_code == 422, f"{cuerpo} respondió {r.status_code}"

    assert _lista(api) == []


@pytest.mark.criterio("F1-C4")
def test_tipo_de_50_caracteres_con_categoria_es_valido(api):
    _crear_categoria(api, "x" * 50, "gasto")

    r = api.post("/api/gastos", json={"monto": 5, "tipo": "x" * 50})
    assert r.status_code == 201
    assert r.json()["tipo"] == "x" * 50


@pytest.mark.criterio("F1-C5")
def test_lista_mas_reciente_primero(api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Ocio", "gasto")
    _crear_gasto(api, 5, "Comida")
    _crear_gasto(api, 20, "Ocio")

    lista = _lista(api)
    assert len(lista) == 2
    assert lista[0]["tipo"] == "Ocio"
    assert lista[0]["monto"] == 20
    assert lista[1]["tipo"] == "Comida"
    assert lista[1]["monto"] == 5
    assert lista[0]["id"] > lista[1]["id"]


@pytest.mark.criterio("F1-C6")
def test_gastos_persisten_tras_reinicio(api, servidor):
    _crear_categoria(api, "Café", "gasto")
    r = api.post("/api/gastos", json={"monto": 7.25, "tipo": "Café"})
    assert r.status_code == 201

    servidor.reiniciar()

    lista = _lista(api)
    assert any(g["monto"] == 7.25 and g["tipo"] == "Café" for g in lista), lista


@pytest.mark.criterio("F1-C13")
def test_tipo_debe_ser_categoria_de_gasto_exacta(api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Sueldo", "ingreso")

    for tipo in ["Ocio", "Sueldo", "comida"]:
        r = api.post("/api/gastos", json={"monto": 5, "tipo": tipo})
        assert r.status_code == 422, f"tipo {tipo!r} respondió {r.status_code}"

    assert _lista(api) == []


# ------------------------------------------------------------ F4 · Categorías


@pytest.mark.criterio("F4-C1")
def test_crear_categoria_y_listarla(api):
    r = api.post("/api/categorias", json={"nombre": "Comida", "clase": "gasto"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "nombre": "Comida", "clase": "gasto"}

    r = api.get("/api/categorias")
    assert r.status_code == 200
    assert r.json() == [{"id": 1, "nombre": "Comida", "clase": "gasto"}]


@pytest.mark.criterio("F4-C2")
def test_nombre_de_categoria_se_recorta(api):
    r = api.post("/api/categorias", json={"nombre": "  Sueldo  ", "clase": "ingreso"})
    assert r.status_code == 201
    datos = r.json()
    assert datos["nombre"] == "Sueldo"
    assert datos["clase"] == "ingreso"


@pytest.mark.criterio("F4-C3")
def test_categoria_invalida_responde_422(api):
    cuerpos = [
        {"nombre": "", "clase": "gasto"},
        {"nombre": "   ", "clase": "gasto"},
        {"clase": "gasto"},
        {"nombre": "x" * 51, "clase": "gasto"},
        {"nombre": "Comida", "clase": "otra"},
        {"nombre": "Comida"},
    ]
    for cuerpo in cuerpos:
        r = api.post("/api/categorias", json=cuerpo)
        assert r.status_code == 422, f"{cuerpo} respondió {r.status_code}"

    assert _categorias(api) == []

    r = api.post("/api/categorias", json={"nombre": "y" * 50, "clase": "gasto"})
    assert r.status_code == 201
    assert r.json()["nombre"] == "y" * 50


@pytest.mark.criterio("F4-C4")
def test_categoria_duplicada_en_misma_clase_responde_409(api):
    _crear_categoria(api, "Comida", "gasto")

    r = api.post("/api/categorias", json={"nombre": "Comida", "clase": "gasto"})
    assert r.status_code == 409
    r = api.post("/api/categorias", json={"nombre": "  Comida ", "clase": "gasto"})
    assert r.status_code == 409
    r = api.post("/api/categorias", json={"nombre": "Comida", "clase": "ingreso"})
    assert r.status_code == 201

    assert len(_categorias(api)) == 2


@pytest.mark.criterio("F4-C5")
def test_listar_categorias_filtradas_por_clase(api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Ocio", "gasto")

    assert [c["nombre"] for c in _categorias(api, "gasto")] == ["Comida", "Ocio"]
    assert [c["nombre"] for c in _categorias(api, "ingreso")] == ["Sueldo"]

    todas = _categorias(api)
    assert [c["nombre"] for c in todas] == ["Comida", "Sueldo", "Ocio"]
    ids = [c["id"] for c in todas]
    assert ids == sorted(ids)

    r = api.get("/api/categorias", params={"clase": "otra"})
    assert r.status_code == 422


@pytest.mark.criterio("F4-C6")
def test_categorias_persisten_tras_reinicio(api, servidor):
    _crear_categoria(api, "Billetera", "ingreso")

    servidor.reiniciar()

    lista = _categorias(api)
    assert any(c["nombre"] == "Billetera" and c["clase"] == "ingreso" for c in lista), lista


# -------------------------------------------------------------- F5 · Ingresos


@pytest.mark.criterio("F5-C1")
def test_registrar_ingreso_y_listarlo(api):
    _crear_categoria(api, "Sueldo", "ingreso")

    r = api.post("/api/ingresos", json={"monto": 1500, "tipo": "Sueldo"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "monto": 1500, "tipo": "Sueldo"}

    assert _ingresos(api) == [{"id": 1, "monto": 1500, "tipo": "Sueldo"}]


@pytest.mark.criterio("F5-C2")
def test_tipo_de_ingreso_se_recorta(api):
    _crear_categoria(api, "Efectivo", "ingreso")

    r = api.post("/api/ingresos", json={"monto": 30.5, "tipo": "  Efectivo  "})
    assert r.status_code == 201
    assert r.json()["tipo"] == "Efectivo"


@pytest.mark.criterio("F5-C3")
def test_monto_de_ingreso_invalido_responde_422(api):
    _crear_categoria(api, "Sueldo", "ingreso")

    cuerpos = [
        {"monto": 0, "tipo": "Sueldo"},
        {"monto": -5, "tipo": "Sueldo"},
        {"monto": "abc", "tipo": "Sueldo"},
        {"tipo": "Sueldo"},
    ]
    for cuerpo in cuerpos:
        r = api.post("/api/ingresos", json=cuerpo)
        assert r.status_code == 422, f"{cuerpo} respondió {r.status_code}"

    assert _ingresos(api) == []


@pytest.mark.criterio("F5-C4")
def test_tipo_de_ingreso_invalido_responde_422(api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Comida", "gasto")

    cuerpos = [
        {"monto": 100, "tipo": ""},
        {"monto": 100, "tipo": "   "},
        {"monto": 100},
        {"monto": 100, "tipo": "x" * 51},
        {"monto": 100, "tipo": "Inexistente"},
        {"monto": 100, "tipo": "Comida"},
    ]
    for cuerpo in cuerpos:
        r = api.post("/api/ingresos", json=cuerpo)
        assert r.status_code == 422, f"{cuerpo} respondió {r.status_code}"

    assert _ingresos(api) == []


@pytest.mark.criterio("F5-C5")
def test_ingresos_mas_reciente_primero(api):
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Efectivo", "ingreso")
    _crear_ingreso(api, 1000, "Sueldo")
    _crear_ingreso(api, 50, "Efectivo")

    lista = _ingresos(api)
    assert len(lista) == 2
    assert lista[0]["tipo"] == "Efectivo"
    assert lista[0]["monto"] == 50
    assert lista[1]["tipo"] == "Sueldo"
    assert lista[1]["monto"] == 1000


@pytest.mark.criterio("F5-C6")
def test_gastos_e_ingresos_van_separados(api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_gasto(api, 5, "Comida")
    _crear_ingreso(api, 900, "Sueldo")

    gastos = _lista(api)
    assert len(gastos) == 1
    assert gastos[0]["tipo"] == "Comida"

    ingresos = _ingresos(api)
    assert len(ingresos) == 1
    assert ingresos[0]["tipo"] == "Sueldo"


@pytest.mark.criterio("F5-C7")
def test_ingresos_persisten_tras_reinicio(api, servidor):
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_ingreso(api, 1234.56, "Sueldo")

    servidor.reiniciar()

    lista = _ingresos(api)
    assert any(i["monto"] == 1234.56 and i["tipo"] == "Sueldo" for i in lista), lista


# -------------------------------------------------------------- F6 · Reportes


@pytest.mark.criterio("F6-C1")
def test_reporte_sin_datos(api):
    r = api.get("/api/reportes")
    assert r.status_code == 200
    assert r.json() == {
        "gastos": {"total": 0, "por_tipo": []},
        "ingresos": {"total": 0, "por_tipo": []},
    }


@pytest.mark.criterio("F6-C2")
def test_reporte_con_gastos_e_ingresos(api):
    _crear_categoria(api, "Comida", "gasto")
    _crear_categoria(api, "Ocio", "gasto")
    _crear_categoria(api, "Sueldo", "ingreso")
    _crear_categoria(api, "Efectivo", "ingreso")
    _crear_gasto(api, 5, "Comida")
    _crear_gasto(api, 20, "Ocio")
    _crear_gasto(api, 2.5, "Comida")
    _crear_ingreso(api, 1000, "Sueldo")
    _crear_ingreso(api, 250, "Efectivo")

    r = api.get("/api/reportes")
    assert r.status_code == 200
    assert r.json() == {
        "gastos": {
            "total": 27.5,
            "por_tipo": [{"tipo": "Ocio", "total": 20}, {"tipo": "Comida", "total": 7.5}],
        },
        "ingresos": {
            "total": 1250,
            "por_tipo": [{"tipo": "Sueldo", "total": 1000}, {"tipo": "Efectivo", "total": 250}],
        },
    }


@pytest.mark.criterio("F6-C3")
def test_reporte_empate_ordena_por_tipo_y_redondea(api):
    _crear_categoria(api, "Ocio", "gasto")
    _crear_categoria(api, "Comida", "gasto")
    _crear_gasto(api, 10, "Ocio")
    _crear_gasto(api, 0.1, "Comida")
    _crear_gasto(api, 9.9, "Comida")

    r = api.get("/api/reportes")
    assert r.status_code == 200
    gastos = r.json()["gastos"]
    assert gastos["total"] == 20
    assert gastos["por_tipo"] == [
        {"tipo": "Comida", "total": 10},
        {"tipo": "Ocio", "total": 10},
    ]
