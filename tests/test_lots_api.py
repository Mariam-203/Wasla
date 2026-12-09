import pytest
from fastapi.testclient import TestClient

from backend.main import app
import backend.services.lot_storage as lot_storage


client = TestClient(app)


@pytest.fixture(autouse=True)
def isolate_lot_storage(tmp_path, monkeypatch):
    test_file = tmp_path / "lots.json"
    test_file.write_text("[]", encoding="utf-8")

    monkeypatch.setattr(
        lot_storage,
        "LOTS_FILE",
        test_file
    )


VALID_LOT = {
    "crop": "Tomato",
    "quantity_kg": 1500,
    "grade": "A",
    "origin": "Beheira",
    "destination": "El Obour Market",
    "harvest_date": "2026-12-07",
    "delivery_deadline_hours": 10
}


def test_register_lot():
    response = client.post("/lots", json=VALID_LOT)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["lot"]["lot_id"].startswith("LOT-")


def test_get_existing_lot():
    create_response = client.post("/lots", json=VALID_LOT)
    lot_id = create_response.json()["lot"]["lot_id"]

    response = client.get(f"/lots/{lot_id}")

    assert response.status_code == 200
    assert response.json()["lot"]["lot_id"] == lot_id


def test_get_nonexistent_lot():
    response = client.get("/lots/LOT-INVALID")

    assert response.status_code == 404


def test_register_invalid_lot():
    lot = VALID_LOT.copy()
    lot["quantity_kg"] = 0

    response = client.post("/lots", json=lot)

    assert response.status_code == 422


def test_lot_recommendations_success():
    create_response = client.post("/lots", json=VALID_LOT)
    lot_id = create_response.json()["lot"]["lot_id"]

    response = client.get(
        f"/lots/{lot_id}/recommendations"
    )

    data = response.json()

    assert response.status_code == 200
    assert data["status"] == "success"
    assert data["lot_id"] == lot_id
    assert data["total_matches"] > 0
    assert data["recommended_buyer"] == "El Obour Wholesale Trader"


def test_lot_recommendations_not_found():
    response = client.get(
        "/lots/LOT-INVALID/recommendations"
    )

    assert response.status_code == 404

def test_get_all_lots_empty():
    response = client.get("/lots")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["total_lots"] == 0
    assert data["lots"] == []


def test_get_all_lots_with_data():
    client.post("/lots", json=VALID_LOT)

    response = client.get("/lots")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["total_lots"] == 1
    assert len(data["lots"]) == 1
    assert data["lots"][0]["crop"] == "Tomato"