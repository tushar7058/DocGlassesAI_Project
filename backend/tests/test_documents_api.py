"""Integration tests for synthetic document upload and PDF/OCR extraction."""

import fitz
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app

PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def _make_pdf(pages_text: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    return doc.tobytes()


def _create_active_encounter(client: TestClient) -> str:
    encounter_id = client.post("/api/v1/encounters").json()["encounter_id"]
    client.post(f"/api/v1/encounters/{encounter_id}/start")
    return encounter_id


def test_upload_synthetic_pdf_extracts_text_and_feeds_context() -> None:
    client = TestClient(create_app())
    encounter_id = _create_active_encounter(client)
    pdf_bytes = _make_pdf(["Synthetic Lab Report: WBC 6.2", "Page 2: CRP normal"])

    resp = client.post(
        f"/api/v1/encounters/{encounter_id}/documents",
        files={"file": ("lab_report.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 201
    evidence = resp.json()
    assert evidence["source_type"] == "document_ocr"
    assert evidence["source_asset_id"] is not None
    assert evidence["review_status"] == "unreviewed"
    assert evidence["confidence"] is None
    assert evidence["content"]["pages"] == 2
    assert evidence["content"]["review_required"] is True
    assert "WBC 6.2" in evidence["content"]["text"]
    assert "verify against source document" in evidence["content"]["notice"].lower()

    # Verify suggestion endpoint can reference document evidence
    sugg_resp = client.post(f"/api/v1/encounters/{encounter_id}/suggestions")
    assert sugg_resp.status_code == 200
    assert evidence["evidence_id"] in sugg_resp.json()["evidence_ids"]


def test_upload_image_report_runs_mock_ocr_and_marks_unverified() -> None:
    client = TestClient(create_app())
    encounter_id = _create_active_encounter(client)

    resp = client.post(
        f"/api/v1/encounters/{encounter_id}/documents",
        files={"file": ("scan.png", PNG_BYTES, "image/png")},
    )
    assert resp.status_code == 201
    evidence = resp.json()
    assert evidence["source_type"] == "document_ocr"
    assert evidence["provider"] == "mock-ocr"
    assert evidence["content"]["review_required"] is True


def test_upload_rejects_invalid_document_signature_and_page_limit(monkeypatch) -> None:
    monkeypatch.setenv("MAX_PDF_PAGES", "1")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        encounter_id = _create_active_encounter(client)

        bad_resp = client.post(
            f"/api/v1/encounters/{encounter_id}/documents",
            files={"file": ("fake.pdf", b"not-a-pdf", "application/pdf")},
        )
        assert bad_resp.status_code == 415
        assert bad_resp.json()["error"]["code"] == "INVALID_MEDIA_TYPE"

        two_page_pdf = _make_pdf(["Page 1", "Page 2"])
        too_many_resp = client.post(
            f"/api/v1/encounters/{encounter_id}/documents",
            files={"file": ("long.pdf", two_page_pdf, "application/pdf")},
        )
        assert too_many_resp.status_code == 413
        assert too_many_resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
    finally:
        get_settings.cache_clear()
