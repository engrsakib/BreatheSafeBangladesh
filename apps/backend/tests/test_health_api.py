from fastapi.testclient import TestClient

from app.main import app


def test_liveness_does_not_require_model():
    with TestClient(app) as client:
        response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_exposes_loaded_model_metadata():
    with TestClient(app) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["model"]["model"].lower() == "lightgbm"
    assert body["model"]["feature_count"] == 23
