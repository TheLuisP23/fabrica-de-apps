import pytest

ALMUERZO = {"descripcion": "Almuerzo", "monto": 10.5, "categoria": "comida"}


@pytest.mark.criterio("F1-C1")
def test_crea_gasto(api):
    r = api.post("/api/gastos", json=ALMUERZO)
    assert r.status_code == 201
    assert r.json() == {"id": r.json()["id"], **ALMUERZO, "nota": ""}


@pytest.mark.criterio("F1-C2")
@pytest.mark.parametrize("cambio", [{"monto": 0}, {"descripcion": "  "}, {"categoria": "viajes"}])
def test_rechaza_invalidos(api, cambio):
    assert api.post("/api/gastos", json=ALMUERZO | cambio).status_code == 422
    assert api.get("/api/gastos").json()["gastos"] == []


@pytest.mark.criterio("F2-C1")
def test_lista_y_total(api):
    api.post("/api/gastos", json=ALMUERZO)
    api.post("/api/gastos", json={"descripcion": "Bus", "monto": 4.5, "categoria": "transporte"})
    datos = api.get("/api/gastos").json()
    assert [g["descripcion"] for g in datos["gastos"]] == ["Bus", "Almuerzo"]
    assert datos["total"] == 15.0


@pytest.mark.criterio("F2-C3")
def test_persiste_tras_reiniciar(api, servidor):
    api.post("/api/gastos", json=ALMUERZO)
    servidor.reiniciar()
    assert len(api.get("/api/gastos").json()["gastos"]) == 1


@pytest.mark.criterio("F4-C2")
def test_eliminar_inexistente(api):
    assert api.delete("/api/gastos/999").status_code == 404


@pytest.mark.criterio("F5-C1")
def test_nota(api):
    api.post("/api/gastos", json=ALMUERZO | {"nota": "con Ana"})
    api.post("/api/gastos", json=ALMUERZO)
    assert [g["nota"] for g in api.get("/api/gastos").json()["gastos"]] == ["", "con Ana"]
