from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200

    data = response.json()
    assert data["project"] == "EcoTwin"
    assert data["status"] == "running"


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert data["backend"] == "FastAPI"
    assert data["simulation"] == "not_initialized"
    assert data["rl_agent"] == "not_initialized"


def test_frontend_cors():
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )

def test_dashboard_summary_endpoint():
    response = client.get("/api/dashboard/summary")

    assert response.status_code == 200

    data = response.json()
    assert data["project"] == "EcoTwin"
    assert data["system_status"] == "healthy"
    assert data["simulation"]["status"] == "not_initialized"
    assert data["rl_agent"]["status"] == "not_initialized"
    assert data["metrics"]["active_vehicles"] is None
    assert data["metrics"]["co2_emissions_grams"] is None
