from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.core.model_artifacts import configured_artifact_dir


def test_liveness_does_not_require_model():
    response = TestClient(app).get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_exposes_loaded_model_metadata():
    if not configured_artifact_dir().is_dir():
        pytest.skip("production artifacts are not checked into source control")
    with TestClient(app) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["model"]["model"].lower() == "lightgbm"
    assert body["model"]["feature_count"] == 23
