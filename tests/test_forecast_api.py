from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_forecast_endpoint_returns_ai_schema_fields():
    response = client.get("/forecast?horizon=2")
    assert response.status_code == 200
    payload = response.json()
    assert payload["schema_version"] == "1.0"
    assert payload["status"] in {"ok", "baseline_only"}
    assert payload["crop"] == "Tomatoes"
    assert payload["price_type"] == "RETAIL"
    assert payload["horizon_months"] == 2
    assert len(payload["forecast"]) == 2
    assert payload["caveat"]


def test_forecast_horizon_validation():
    assert client.get("/forecast?horizon=0").status_code == 422
    assert client.get("/forecast?horizon=7").status_code == 422
