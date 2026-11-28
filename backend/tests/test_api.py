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
