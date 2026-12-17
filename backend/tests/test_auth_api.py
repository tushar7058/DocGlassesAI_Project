"""Tests for Google Sign-In doctor authentication and session enforcement."""

from __future__ import annotations

import time

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.services.auth_service import AuthService


def _mock_google_transport(
    *,
    aud: str = "test-google-client-id",
    email: str = "dr.ada@example.com",
    email_verified: str = "true",
    exp_offset: int = 3600,
    status_code: int = 200,
) -> httpx.MockTransport:
    def handler(_request: httpx.Request) -> httpx.Response:
        if status_code != 200:
            return httpx.Response(status_code, json={"error_description": "Invalid Value"})
        return httpx.Response(
            200,
            json={
                "aud": aud,
                "email": email,
                "email_verified": email_verified,
                "name": "Dr. Ada Lovelace",
                "picture": "https://example.com/avatar.png",
                "sub": "google-sub-123",
                "exp": str(int(time.time()) + exp_offset),
            },
        )

    return httpx.MockTransport(handler)


def test_google_auth_issues_session_token_and_me_returns_doctor(monkeypatch) -> None:
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-secret-key")
    monkeypatch.setenv("AUTH_REQUIRED", "true")
    get_settings.cache_clear()
    try:
        app = create_app()
        app.state.auth_service = AuthService(
            get_settings(),
            http_client=httpx.Client(transport=_mock_google_transport()),
        )
        client = TestClient(app)

        cfg = client.get("/api/v1/auth/config")
        assert cfg.status_code == 200
        assert cfg.json() == {
            "auth_required": True,
            "google_client_id": "test-google-client-id",
        }

        unauth_enc = client.post("/api/v1/encounters", json={})
        assert unauth_enc.status_code == 401
        assert unauth_enc.json()["error"]["code"] == "AUTH_REQUIRED"

        login = client.post("/api/v1/auth/google", json={"id_token": "valid-google-id-token"})
        assert login.status_code == 200
        body = login.json()
        assert body["token_type"] == "bearer"
        assert body["doctor"]["email"] == "dr.ada@example.com"
        assert body["doctor"]["name"] == "Dr. Ada Lovelace"

        headers = {"Authorization": f"Bearer {body['access_token']}"}
        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == "dr.ada@example.com"

        enc = client.post("/api/v1/encounters", json={}, headers=headers)
        assert enc.status_code == 201
        enc_id = enc.json()["encounter_id"]
        assert client.post(f"/api/v1/encounters/{enc_id}/start", headers=headers).status_code == 200

        with client.websocket_connect(
            f"/api/v1/encounters/{enc_id}/stream?token={body['access_token']}"
        ) as ws:
            ws.send_json({"type": "ping"})
            assert ws.receive_json()["type"] == "pong"
    finally:
        get_settings.cache_clear()


def test_google_auth_rejects_audience_mismatch_and_invalid_token() -> None:
    settings = Settings(
        _env_file=None,
        google_client_id="expected-client-id",
        auth_secret_key="secret",
        auth_required=True,
    )
    app = create_app()
    app.state.auth_service = AuthService(
        settings,
        http_client=httpx.Client(transport=_mock_google_transport(aud="other-client-id")),
    )
    client = TestClient(app)

    bad_aud = client.post("/api/v1/auth/google", json={"id_token": "wrong-aud-token-123"})
    assert bad_aud.status_code == 401
    assert bad_aud.json()["error"]["code"] == "INVALID_GOOGLE_TOKEN"

    app.state.auth_service = AuthService(
        settings,
        http_client=httpx.Client(transport=_mock_google_transport(status_code=400)),
    )
    bad_tok = client.post("/api/v1/auth/google", json={"id_token": "expired-token-123"})
    assert bad_tok.status_code == 401
    assert bad_tok.json()["error"]["code"] == "INVALID_GOOGLE_TOKEN"


def test_auth_required_false_allows_unauthenticated_demo_encounters(monkeypatch) -> None:
    monkeypatch.setenv("AUTH_REQUIRED", "false")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        resp = client.post("/api/v1/encounters", json={})
        assert resp.status_code == 201
    finally:
        get_settings.cache_clear()
