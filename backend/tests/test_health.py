"""Tests for the /health endpoint and application configuration."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_returns_ok() -> None:
    """GET /health returns expected service metadata."""
    client = TestClient(create_app())
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "doclens-api",
        "version": "0.1.0",
    }


def test_health_cors_allows_configured_origin() -> None:
    """GET /health allows requests from configured local frontend origin."""
    client = TestClient(create_app())
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_health_cors_denies_unconfigured_origin() -> None:
    """GET /health does not grant CORS access to untrusted origins."""
    client = TestClient(create_app())
    response = client.get("/health", headers={"Origin": "https://untrusted.example"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_unhandled_exception_preserves_cors_headers() -> None:
    """Unhandled 500 errors still pass through CORSMiddleware with structured JSON."""
    app = create_app()

    @app.get("/_boom")
    def _boom() -> None:
        raise RuntimeError("boom")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/_boom", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 500
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Internal server error (RuntimeError)",
        }
    }
