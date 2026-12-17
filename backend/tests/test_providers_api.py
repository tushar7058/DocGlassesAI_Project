"""Integration tests for GET /api/v1/providers."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_providers_endpoint_returns_readiness_without_secrets() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/v1/providers")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["profile"] == "mock"
    assert payload["stt"] == {"name": "mock", "mode": "mock", "status": "ready"}
    assert payload["vision"]["status"] == "ready"
    assert payload["ocr"]["status"] == "ready"
    assert payload["llm"]["status"] == "ready"
