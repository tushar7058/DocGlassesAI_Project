"""Unit and integration tests for SuggestionOrchestrator and suggestion endpoints."""

import asyncio
import base64
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.orchestration.suggestion_orchestrator import (
    InvalidModelOutputError,
    SuggestionOrchestrator,
)
from app.providers.llm.base import SuggestionDraft
from app.providers.llm.mock import MockLanguageModelProvider
from app.providers.stt.mock import MockSpeechToTextProvider
from app.providers.vision.mock import MockVisionProvider
from app.schemas.context import ContextSnapshot
from app.schemas.encounter import EncounterCreateRequest
from app.schemas.evidence import ImageCaptureSource
from app.services.context_manager import ContextManager
from app.services.encounter_service import EncounterService
from app.services.transcription_service import TranscriptionService
from app.services.vision_service import VisionService
from app.storage.encounter_repository import InMemoryEncounterRepository
from app.storage.evidence_repository import InMemoryEvidenceRepository
from app.storage.suggestion_repository import InMemorySuggestionRepository

JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"


class _FabricatedEvidenceProvider:
    name = "bad-llm"

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        return SuggestionDraft(
            text="Ask about unrelated symptoms.",
            evidence_ids=[uuid4()],
            provider=self.name,
        )


@pytest.mark.anyio
async def test_orchestrator_rejects_fabricated_evidence_ids() -> None:
    encounter_service = EncounterService(InMemoryEncounterRepository())
    evidence_repo = InMemoryEvidenceRepository()
    vision_service = VisionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repo,
        vision_provider=MockVisionProvider(),
        max_image_bytes=1024 * 1024,
    )
    orchestrator = SuggestionOrchestrator(
        encounter_service=encounter_service,
        context_manager=ContextManager(evidence_repo),
        suggestion_repository=InMemorySuggestionRepository(),
        llm_provider=_FabricatedEvidenceProvider(),
    )

    encounter = encounter_service.create_encounter(EncounterCreateRequest())
    encounter_service.start_encounter(encounter.encounter_id)
    vision_service.process_image(
        encounter.encounter_id,
        JPEG_BYTES,
        "image/jpeg",
        ImageCaptureSource.WEBCAM_CAPTURE,
    )

    with pytest.raises(InvalidModelOutputError):
        await orchestrator.generate_suggestion(encounter.encounter_id)


@pytest.mark.anyio
async def test_orchestrator_debounces_rapid_updates() -> None:
    encounter_service = EncounterService(InMemoryEncounterRepository())
    evidence_repo = InMemoryEvidenceRepository()
    transcription_service = TranscriptionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repo,
        stt_provider=MockSpeechToTextProvider(),
        max_audio_chunk_bytes=64 * 1024,
    )
    orchestrator = SuggestionOrchestrator(
        encounter_service=encounter_service,
        context_manager=ContextManager(evidence_repo),
        suggestion_repository=InMemorySuggestionRepository(),
        llm_provider=MockLanguageModelProvider(),
        debounce_seconds=0.05,
    )

    encounter = encounter_service.create_encounter(EncounterCreateRequest())
    encounter_service.start_encounter(encounter.encounter_id)
    transcription_service.process_audio_chunk(
        encounter.encounter_id,
        sequence=0,
        encoded_data=base64.b64encode(b"hello").decode(),
    )

    emitted: list[str] = []

    async def _on_created(suggestion) -> None:
        emitted.append(str(suggestion.suggestion_id))

    orchestrator.schedule_debounced_suggestion(encounter.encounter_id, _on_created)
    orchestrator.schedule_debounced_suggestion(encounter.encounter_id, _on_created)
    await asyncio.sleep(0.15)

    assert len(emitted) == 1


def test_multimodal_suggestion_rest_flow() -> None:
    client = TestClient(create_app())
    encounter_id = client.post("/api/v1/encounters").json()["encounter_id"]
    client.post(f"/api/v1/encounters/{encounter_id}/start")

    # Insufficient context returns null
    empty_resp = client.post(f"/api/v1/encounters/{encounter_id}/suggestions")
    assert empty_resp.status_code == 200
    assert empty_resp.json() is None

    # Add image evidence
    img_ev = client.post(
        f"/api/v1/encounters/{encounter_id}/images",
        files={"file": ("rash.jpg", JPEG_BYTES, "image/jpeg")},
        data={"source": "webcam_capture"},
    ).json()

    # Add transcript evidence via WebSocket
    with client.websocket_connect(f"/api/v1/encounters/{encounter_id}/stream") as ws:
        ws.send_json(
            {
                "type": "audio.chunk",
                "sequence": 0,
                "encoding": "pcm_s16le",
                "data": base64.b64encode(b"itchy forearm").decode(),
            }
        )
        ws.receive_json()  # partial
        final_evt = ws.receive_json()

    sugg_resp = client.post(f"/api/v1/encounters/{encounter_id}/suggestions")
    assert sugg_resp.status_code == 200
    suggestion = sugg_resp.json()
    assert suggestion["kind"] == "follow_up_question"
    assert img_ev["evidence_id"] in suggestion["evidence_ids"]
    assert final_evt["evidence_id"] in suggestion["evidence_ids"]
    assert "clinician judgment required" in suggestion["disclaimer"].lower()

    listed = client.get(f"/api/v1/encounters/{encounter_id}/suggestions").json()
    assert len(listed) >= 1
