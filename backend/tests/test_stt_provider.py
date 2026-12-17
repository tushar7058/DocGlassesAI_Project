"""Unit tests for STT providers and TranscriptionService."""

import base64

import pytest

from app.core.media_validation import InvalidMediaTypeError, PayloadTooLargeError
from app.providers.stt.faster_whisper import FasterWhisperProvider
from app.providers.stt.mock import MockSpeechToTextProvider
from app.schemas.encounter import EncounterCreateRequest
from app.schemas.evidence import EvidenceSourceType
from app.services.encounter_service import EncounterService, InvalidEncounterStateError
from app.services.transcription_service import TranscriptionService
from app.storage.encounter_repository import InMemoryEncounterRepository
from app.storage.evidence_repository import InMemoryEvidenceRepository


def test_mock_stt_provider_returns_timestamped_segments() -> None:
    provider = MockSpeechToTextProvider()
    assert provider.is_ready() is True

    result = provider.transcribe_chunk(b"audio-bytes", sequence=2, sample_rate=16000, encoding="pcm_s16le")
    assert result.start_ms == 2000
    assert result.end_ms == 3000
    assert result.confidence is None
    assert "[Mock transcript #2]" in result.final_text


def test_faster_whisper_provider_reports_unavailable_when_missing(monkeypatch) -> None:
    monkeypatch.setattr("importlib.util.find_spec", lambda _name: None)
    provider = FasterWhisperProvider()
    assert provider.is_ready() is False


def test_transcription_service_deduplicates_sequences_and_validates_chunks() -> None:
    encounter_service = EncounterService(InMemoryEncounterRepository())
    evidence_repo = InMemoryEvidenceRepository()
    service = TranscriptionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repo,
        stt_provider=MockSpeechToTextProvider(),
        max_audio_chunk_bytes=64,
    )

    encounter = encounter_service.create_encounter(EncounterCreateRequest())
    encoded = base64.b64encode(b"hello-audio").decode()

    with pytest.raises(InvalidEncounterStateError):
        service.process_audio_chunk(encounter.encounter_id, sequence=1, encoded_data=encoded)

    encounter_service.start_encounter(encounter.encounter_id)
    events = service.process_audio_chunk(encounter.encounter_id, sequence=1, encoded_data=encoded)
    assert events is not None
    partial_evt, final_evt = events
    assert partial_evt.sequence == 1
    assert final_evt.sequence == 1

    duplicate = service.process_audio_chunk(encounter.encounter_id, sequence=1, encoded_data=encoded)
    assert duplicate is None

    stored = evidence_repo.list_for_encounter(encounter.encounter_id)
    assert len(stored) == 1
    assert stored[0].source_type == EvidenceSourceType.AUDIO_TRANSCRIPT

    with pytest.raises(InvalidMediaTypeError):
        service.process_audio_chunk(encounter.encounter_id, sequence=2, encoded_data="not_base64!!!")

    oversized = base64.b64encode(b"x" * 100).decode()
    with pytest.raises(PayloadTooLargeError):
        service.process_audio_chunk(encounter.encounter_id, sequence=3, encoded_data=oversized)
