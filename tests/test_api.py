from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


VALID_LOT = {
    "crop": "Tomato",
    "quantity_kg": 1000,
    "grade": "A",
    "origin": "Beheira",
    "destination": "El Obour Market",
    "harvest_date": "2026-12-06",
    "delivery_deadline_hours": 10
}


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "Running"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_recommendations_success():
    response = client.post(
        "/recommendations",
        json=VALID_LOT
    )

    data = response.json()

    assert response.status_code == 200
    assert data["status"] == "success"
    assert data["total_matches"] > 0
    assert data["recommended_buyer"] == "El Obour Wholesale Trader"
    assert "match_reason" in data["recommendations"][0]


def test_recommendations_no_matches():
    lot = VALID_LOT.copy()
    lot["grade"] = "D"

    response = client.post(
        "/recommendations",
        json=lot
    )

    data = response.json()

    assert response.status_code == 200
    assert data["status"] == "no_matches"
    assert data["total_matches"] == 0


def test_invalid_quantity():
    lot = VALID_LOT.copy()
    lot["quantity_kg"] = 0

    response = client.post(
        "/recommendations",
        json=lot
    )

    assert response.status_code == 422