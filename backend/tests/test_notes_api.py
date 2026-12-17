"""Unit and integration tests for clinical note generation, editing, and export."""

import base64
from uuid import uuid4

import fitz
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.orchestration.suggestion_orchestrator import InvalidModelOutputError
from app.providers.llm.base import NoteDraft
from app.schemas.encounter import EncounterCreateRequest
from app.schemas.note import NoteSections
from app.services.context_manager import ContextManager
from app.services.encounter_service import EncounterService
from app.services.note_service import NoteService
from app.storage.encounter_repository import InMemoryEncounterRepository
from app.storage.evidence_repository import InMemoryEvidenceRepository
from app.storage.note_repository import InMemoryNoteRepository

JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    return doc.tobytes()


def test_end_visit_generates_attributed_note_edit_and_export() -> None:
    client = TestClient(create_app())
    encounter_id = client.post("/api/v1/encounters").json()["encounter_id"]
    client.post(f"/api/v1/encounters/{encounter_id}/start")

    img_ev = client.post(
        f"/api/v1/encounters/{encounter_id}/images",
        files={"file": ("rash.jpg", JPEG_BYTES, "image/jpeg")},
        data={"source": "webcam_capture"},
    ).json()

    doc_ev = client.post(
        f"/api/v1/encounters/{encounter_id}/documents",
        files={"file": ("lab.pdf", _make_pdf("WBC 6.1"), "application/pdf")},
    ).json()

    with client.websocket_connect(f"/api/v1/encounters/{encounter_id}/stream") as ws:
        ws.send_json(
            {
                "type": "audio.chunk",
                "sequence": 0,
                "encoding": "pcm_s16le",
                "data": base64.b64encode(b"forearm itchy").decode(),
            }
        )
        ws.receive_json()
        audio_ev = ws.receive_json()

    end_resp = client.post(f"/api/v1/encounters/{encounter_id}/end")
    assert end_resp.status_code == 200
    ended = end_resp.json()
    assert ended["status"] == "completed"
    assert ended["note_id"] is not None

    note_resp = client.get(f"/api/v1/encounters/{encounter_id}/note")
    assert note_resp.status_code == 200
    note = note_resp.json()
    assert note["note_id"] == ended["note_id"]
    assert note["status"] == "draft"
    assert note["reviewed_by_clinician"] is False
    assert note["sections"]["assessment"] is None
    assert note["sections"]["plan"] is None
    assert any(
        s.startswith("Patient reports:") for s in note["sections"]["reported_symptoms"]
    )
    assert any(
        s.startswith("Image model describes:")
        for s in note["sections"]["visual_observations"]
    )
    assert any(
        s.startswith("Document OCR extracted (unverified):")
        for s in note["sections"]["document_findings"]
    )
    assert audio_ev["evidence_id"] in note["evidence_map"]["reported_symptoms"]
    assert img_ev["evidence_id"] in note["evidence_map"]["visual_observations"]
    assert doc_ev["evidence_id"] in note["evidence_map"]["document_findings"]

    # Completed encounter rejects late image/document/suggestion events
    late_img = client.post(
        f"/api/v1/encounters/{encounter_id}/images",
        files={"file": ("late.jpg", JPEG_BYTES, "image/jpeg")},
        data={"source": "webcam_capture"},
    )
    assert late_img.status_code == 409
    assert late_img.json()["error"]["code"] == "INVALID_ENCOUNTER_STATE"

    # Clinician edits and marks reviewed
    patch_resp = client.patch(
        f"/api/v1/encounters/{encounter_id}/note",
        json={
            "note": {"chief_complaint": "Itching on forearm for 3 days"},
            "review_status": "reviewed",
        },
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["status"] == "reviewed"
    assert patched["reviewed_by_clinician"] is True
    assert patched["sections"]["chief_complaint"] == "Itching on forearm for 3 days"

    export_resp = client.get(f"/api/v1/encounters/{encounter_id}/export?format=md")
    assert export_resp.status_code == 200
    assert "text/markdown" in export_resp.headers["content-type"]
    assert "Itching on forearm for 3 days" in export_resp.text
    assert "Missing Information" in export_resp.text


def test_end_visit_with_no_evidence_marks_missing_information() -> None:
    client = TestClient(create_app())
    encounter_id = client.post("/api/v1/encounters").json()["encounter_id"]
    client.post(f"/api/v1/encounters/{encounter_id}/start")
    client.post(f"/api/v1/encounters/{encounter_id}/end")

    note = client.get(f"/api/v1/encounters/{encounter_id}/note").json()
    assert note["sections"]["chief_complaint"] is None
    assert len(note["sections"]["missing_information"]) >= 3


def test_note_service_rejects_fabricated_evidence_ids() -> None:
    class _BadNoteProvider:
        name = "bad-note-llm"

        def generate_follow_up_question(self, _snapshot):
            return None

        def compose_note(self, _snapshot) -> NoteDraft:
            return NoteDraft(
                sections=NoteSections(chief_complaint="Fabricated"),
                evidence_map={"reported_symptoms": [uuid4()]},
                provider=self.name,
            )

    encounter_service = EncounterService(InMemoryEncounterRepository())
    evidence_repo = InMemoryEvidenceRepository()
    note_service = NoteService(
        encounter_service=encounter_service,
        context_manager=ContextManager(evidence_repo),
        note_repository=InMemoryNoteRepository(),
        llm_provider=_BadNoteProvider(),
    )

    encounter = encounter_service.create_encounter(EncounterCreateRequest())
    with pytest.raises(InvalidModelOutputError):
        note_service.generate_note_for_encounter(encounter.encounter_id)
