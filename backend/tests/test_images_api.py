"""Integration tests for image upload and evidence retrieval endpoints."""

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app

JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def _create_active_encounter(client: TestClient) -> str:
    created = client.post("/api/v1/encounters").json()
    encounter_id = created["encounter_id"]
    client.post(f"/api/v1/encounters/{encounter_id}/start")
    return encounter_id


def test_upload_valid_image_and_list_evidence() -> None:
    client = TestClient(create_app())
    encounter_id = _create_active_encounter(client)

    upload_resp = client.post(
        f"/api/v1/encounters/{encounter_id}/images",
        files={"file": ("frame.jpg", JPEG_BYTES, "image/jpeg")},
        data={"source": "webcam_capture"},
    )
    assert upload_resp.status_code == 201
    evidence = upload_resp.json()
    assert evidence["encounter_id"] == encounter_id
    assert evidence["source_type"] == "image"
    assert evidence["source_asset_id"] is not None
    assert evidence["confidence"] is None
    assert evidence["content"]["limitations"] == "Image description only; not a diagnosis."

    list_resp = client.get(f"/api/v1/encounters/{encounter_id}/evidence")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["evidence_id"] == evidence["evidence_id"]


def test_upload_rejects_spoofed_or_unsupported_media_type() -> None:
    client = TestClient(create_app())
    encounter_id = _create_active_encounter(client)

    resp = client.post(
        f"/api/v1/encounters/{encounter_id}/images",
        files={"file": ("spoof.jpg", PNG_BYTES, "image/jpeg")},
        data={"source": "user_upload"},
    )
    assert resp.status_code == 415
    assert resp.json()["error"]["code"] == "INVALID_MEDIA_TYPE"


def test_upload_rejects_oversized_payload(monkeypatch) -> None:
    monkeypatch.setenv("MAX_IMAGE_BYTES", "10")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        encounter_id = _create_active_encounter(client)

        resp = client.post(
            f"/api/v1/encounters/{encounter_id}/images",
            files={"file": ("large.jpg", JPEG_BYTES, "image/jpeg")},
            data={"source": "user_upload"},
        )
        assert resp.status_code == 413
        assert resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
    finally:
        get_settings.cache_clear()


def test_upload_rejects_non_active_encounter() -> None:
    client = TestClient(create_app())
    created = client.post("/api/v1/encounters").json()
    encounter_id = created["encounter_id"]

    resp = client.post(
        f"/api/v1/encounters/{encounter_id}/images",
        files={"file": ("frame.jpg", JPEG_BYTES, "image/jpeg")},
        data={"source": "webcam_capture"},
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "INVALID_ENCOUNTER_STATE"
