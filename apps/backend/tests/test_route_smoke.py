from fastapi.testclient import TestClient

from app.main import app


def test_liveness_route_is_available_without_startup_dependencies():
    # Constructing TestClient without a context manager does not enter lifespan.
    response = TestClient(app).get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_new_route_surface_is_registered():
    paths = {route.path for route in app.routes}
    assert {"/api/v1/health/ready", "/api/v1/predictions/hourly", "/api/v1/models", "/api/v1/models/comparison"} <= paths
