"""Audio chunk validation, sequence deduplication, and STT orchestration."""

import base64
import binascii
from collections.abc import Callable
from datetime import UTC, datetime
from threading import Lock
from uuid import UUID, uuid4

from app.core.media_validation import InvalidMediaTypeError, PayloadTooLargeError
from app.providers.stt.base import SpeechToTextProvider
from app.schemas.encounter import EncounterStatus
from app.schemas.evidence import (
    EvidenceResponse,
    EvidenceSourceType,
    ReviewStatus,
)
from app.schemas.stream import TranscriptFinalEvent, TranscriptPartialEvent
from app.services.encounter_service import EncounterService, InvalidEncounterStateError
from app.storage.evidence_repository import InMemoryEvidenceRepository


class TranscriptionService:
    """Processes audio chunks for active encounters without persisting raw audio."""

    def __init__(
        self,
        encounter_service: EncounterService,
        evidence_repository: InMemoryEvidenceRepository,
        stt_provider: SpeechToTextProvider | Callable[[], SpeechToTextProvider],
        max_audio_chunk_bytes: int,
    ) -> None:
        self._encounter_service = encounter_service
        self._evidence_repository = evidence_repository
        self._stt_provider = stt_provider
        self._max_audio_chunk_bytes = max_audio_chunk_bytes
        self._seen_sequences: dict[UUID, set[int]] = {}
        self._lock = Lock()

    def _get_provider(self) -> SpeechToTextProvider:
        if callable(self._stt_provider):
            return self._stt_provider()
        return self._stt_provider

    def process_audio_chunk(
        self,
        encounter_id: UUID,
        sequence: int,
        encoded_data: str,
        sample_rate: int = 16000,
        encoding: str = "pcm_s16le",
    ) -> tuple[TranscriptPartialEvent, TranscriptFinalEvent] | None:
        """Validate encounter & audio chunk, deduplicate sequence, and store transcript."""
        encounter = self._encounter_service.get_encounter(encounter_id)
        if encounter.status != EncounterStatus.ACTIVE:
            raise InvalidEncounterStateError(
                encounter_id=encounter_id,
                current_status=encounter.status,
                action="stream audio for",
            )

        if len(encoded_data) > self._max_audio_chunk_bytes * 2:
            raise PayloadTooLargeError(
                f"Encoded audio chunk exceeds limit for {self._max_audio_chunk_bytes} bytes."
            )

        try:
            audio_bytes = base64.b64decode(encoded_data, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise InvalidMediaTypeError("Malformed base64 audio chunk.") from exc

        if len(audio_bytes) == 0:
            raise InvalidMediaTypeError("Audio chunk payload is empty.")

        if len(audio_bytes) > self._max_audio_chunk_bytes:
            raise PayloadTooLargeError(
                f"Audio chunk exceeds maximum allowed size of {self._max_audio_chunk_bytes} bytes."
            )

        with self._lock:
            seen = self._seen_sequences.setdefault(encounter_id, set())
            if sequence in seen:
                return None
            seen.add(sequence)

        result = self._get_provider().transcribe_chunk(
            audio_bytes=audio_bytes,
            sequence=sequence,
            sample_rate=sample_rate,
            encoding=encoding,
        )

        segment_id = uuid4()
        evidence_id = uuid4()
        evidence = EvidenceResponse(
            evidence_id=evidence_id,
            encounter_id=encounter_id,
            source_type=EvidenceSourceType.AUDIO_TRANSCRIPT,
            captured_at=datetime.now(UTC),
            content={
                "segment_id": str(segment_id),
                "sequence": sequence,
                "text": result.final_text,
                "start_ms": result.start_ms,
                "end_ms": result.end_ms,
            },
            provider=result.provider,
            model_version=result.model_version,
            confidence=result.confidence,
            source_asset_id=None,
            review_status=ReviewStatus.UNREVIEWED,
        )
        self._evidence_repository.add(evidence)

        partial = TranscriptPartialEvent(
            segment_id=segment_id,
            sequence=sequence,
            text=result.partial_text,
            start_ms=result.start_ms,
            end_ms=result.end_ms,
        )
        final = TranscriptFinalEvent(
            segment_id=segment_id,
            sequence=sequence,
            text=result.final_text,
            start_ms=result.start_ms,
            end_ms=result.end_ms,
            evidence_id=evidence_id,
        )
        return partial, final
