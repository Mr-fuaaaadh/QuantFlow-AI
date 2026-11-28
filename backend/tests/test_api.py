from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_is_read_only():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["execution"] == "disabled"


def test_example_decision_is_wait():
    response = client.get("/api/v1/decision/example")
    assert response.status_code == 200
    assert response.json()["decision"] == "WAIT"
    assert response.json()["execution_allowed"] is False
    assert response.json()["risk_approved"] is False


def test_market_snapshot_fails_closed_without_export(monkeypatch):
    monkeypatch.delenv("QUANTFLOW_MARKET_SNAPSHOT_FILE", raising=False)
    result = client.get("/api/v1/market/snapshot?symbol=XAUUSD")
    assert result.status_code == 503


def test_market_snapshot_rejects_invalid_symbol():
    result = client.get("/api/v1/market/snapshot?symbol=../bad")
    assert result.status_code == 422
