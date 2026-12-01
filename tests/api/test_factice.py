from fastapi.testclient import TestClient

from api.factice import app

client = TestClient(app)


def test_health():
    """La route /health répond 200 avec le statut ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
