"""Pruebas de aceptación de la API de Mis Gastos (specs/spec.md)."""

import pytest


def _lista(api):
    r = api.get("/api/gastos")
    assert r.status_code == 200
    datos = r.json()
    assert isinstance(datos, list)
    return datos


@pytest.mark.criterio("F1-C1")
def test_registrar_gasto_y_listarlo(api):
    r = api.post("/api/gastos", json={"monto": 12.5, "tipo": "Comida"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "monto": 12.5, "tipo": "Comida"}

    lista = _lista(api)
    assert lista == [{"id": 1, "monto": 12.5, "tipo": "Comida"}]


@pytest.mark.criterio("F1-C2")
def test_tipo_se_recorta(api):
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
def test_tipo_de_50_caracteres_es_valido(api):
    r = api.post("/api/gastos", json={"monto": 5, "tipo": "x" * 50})
    assert r.status_code == 201
    assert r.json()["tipo"] == "x" * 50


@pytest.mark.criterio("F1-C5")
def test_lista_mas_reciente_primero(api):
    assert api.post("/api/gastos", json={"monto": 5, "tipo": "Comida"}).status_code == 201
    assert api.post("/api/gastos", json={"monto": 20, "tipo": "Ocio"}).status_code == 201

    lista = _lista(api)
    assert len(lista) == 2
    assert lista[0]["tipo"] == "Ocio"
    assert lista[0]["monto"] == 20
    assert lista[1]["tipo"] == "Comida"
    assert lista[1]["monto"] == 5
    assert lista[0]["id"] > lista[1]["id"]


@pytest.mark.criterio("F1-C6")
def test_gastos_persisten_tras_reinicio(api, servidor):
    r = api.post("/api/gastos", json={"monto": 7.25, "tipo": "Café"})
    assert r.status_code == 201

    servidor.reiniciar()

    lista = _lista(api)
    assert any(g["monto"] == 7.25 and g["tipo"] == "Café" for g in lista), lista
