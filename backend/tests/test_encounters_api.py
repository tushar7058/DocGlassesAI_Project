"""Integration tests for /api/v1/encounters endpoints."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import create_app


def test_encounter_full_lifecycle_via_api() -> None:
    client = TestClient(create_app())

    create_resp = client.post(
        "/api/v1/encounters",
        json={"mode": "synthetic_demo", "locale": "en-IN"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    encounter_id = created["encounter_id"]
    assert created["status"] == "created"
    assert created["ended_at"] is None

    get_resp = client.get(f"/api/v1/encounters/{encounter_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["status"] == "created"

    start_resp = client.post(f"/api/v1/encounters/{encounter_id}/start")
    assert start_resp.status_code == 200
    assert start_resp.json()["status"] == "active"

    pause_resp = client.post(f"/api/v1/encounters/{encounter_id}/pause")
    assert pause_resp.status_code == 200
    assert pause_resp.json()["status"] == "paused"

    resume_resp = client.post(f"/api/v1/encounters/{encounter_id}/resume")
    assert resume_resp.status_code == 200
    assert resume_resp.json()["status"] == "active"

    end_resp = client.post(f"/api/v1/encounters/{encounter_id}/end")
    assert end_resp.status_code == 200
    ended = end_resp.json()
    assert ended["status"] == "completed"
    assert ended["ended_at"] is not None


def test_encounter_not_found_returns_structured_404() -> None:
    client = TestClient(create_app())
    missing_id = uuid4()

    resp = client.get(f"/api/v1/encounters/{missing_id}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "ENCOUNTER_NOT_FOUND"


def test_invalid_state_transition_returns_structured_409() -> None:
    client = TestClient(create_app())
    create_resp = client.post("/api/v1/encounters")
    encounter_id = create_resp.json()["encounter_id"]

    pause_resp = client.post(f"/api/v1/encounters/{encounter_id}/pause")
    assert pause_resp.status_code == 409
    assert pause_resp.json()["error"]["code"] == "INVALID_ENCOUNTER_STATE"

    client.post(f"/api/v1/encounters/{encounter_id}/start")
    first_end = client.post(f"/api/v1/encounters/{encounter_id}/end")
    assert first_end.status_code == 200

    # Repeated end is idempotent and returns the completed encounter with note_id
    repeat_end_resp = client.post(f"/api/v1/encounters/{encounter_id}/end")
    assert repeat_end_resp.status_code == 200
    assert repeat_end_resp.json()["note_id"] == first_end.json()["note_id"]

    # Pausing a completed encounter is rejected with 409 INVALID_ENCOUNTER_STATE
    pause_completed = client.post(f"/api/v1/encounters/{encounter_id}/pause")
    assert pause_completed.status_code == 409
    assert pause_completed.json()["error"]["code"] == "INVALID_ENCOUNTER_STATE"
