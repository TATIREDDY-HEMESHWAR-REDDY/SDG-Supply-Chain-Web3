import pytest

from app import create_app


@pytest.fixture
def client():
    return create_app().test_client()


SHIPMENT = {"name": "Tea crates", "origin": "Kolkata", "destination": "Chennai", "mode": "rail", "distance_km": 1660, "weight_tonnes": 12}


def test_create_and_follow_a_shipment(client):
    res = client.post("/api/shipments", json={**SHIPMENT, "actor": "manufacturer"})
    assert res.status_code == 201
    body = res.get_json()
    assert body["id"] == 1 and body["carbon_kg"] == pytest.approx(1660 * 12 * 0.028, rel=1e-3)

    assert client.post("/api/shipments/1/advance", json={"actor": "transporter"}).get_json()["status"] == "InTransit"
    detail = client.get("/api/shipments/1").get_json()
    assert [h["status"] for h in detail["history"]] == ["Manufactured", "InTransit"]
    assert len(client.get("/api/shipments").get_json()) == 1


def test_contract_rejection_surfaces_as_403(client):
    client.post("/api/shipments", json={**SHIPMENT, "actor": "manufacturer"})
    res = client.post("/api/shipments/1/advance", json={"actor": "retailer"})
    assert res.status_code == 403 and "role" in res.get_json()["error"]
    assert client.post("/api/shipments", json={**SHIPMENT, "actor": "transporter"}).status_code == 403


def test_bad_input_is_400_not_500(client):
    assert client.post("/api/shipments", json={"name": "x"}).status_code == 400
    assert client.post("/api/shipments", data="not json").status_code == 400
    assert client.post("/api/shipments", json={**SHIPMENT, "mode": "teleport"}).status_code == 400
    assert client.post("/api/fraud/score", json={"mode": "road"}).status_code == 400
    assert client.get("/api/shipments/42").status_code == 404


def test_fraud_and_carbon_endpoints(client):
    r = client.post("/api/fraud/score", json={"mode": "road", "distance_km": 1350, "weight_tonnes": 8, "declared_hours": 4, "price_inr": 35000})
    assert r.status_code == 200 and r.get_json()["flagged"]
    modes = client.post("/api/carbon", json={"distance_km": 500, "weight_tonnes": 2}).get_json()
    assert set(modes) == {"road", "rail", "sea", "air"}
    assert "precision" in client.get("/api/fraud/model").get_json()
