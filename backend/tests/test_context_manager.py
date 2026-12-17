"""Unit tests for ContextManager evidence aggregation and snapshot building."""

from datetime import UTC, datetime
from uuid import uuid4

from app.schemas.evidence import (
    EvidenceResponse,
    EvidenceSourceType,
    ReviewStatus,
)
from app.services.context_manager import ContextManager
from app.storage.evidence_repository import InMemoryEvidenceRepository


def _make_evidence(
    encounter_id,
    source_type: EvidenceSourceType,
    content: dict,
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED,
) -> EvidenceResponse:
    return EvidenceResponse(
        evidence_id=uuid4(),
        encounter_id=encounter_id,
        source_type=source_type,
        captured_at=datetime.now(UTC),
        content=content,
        provider="mock",
        review_status=review_status,
    )


def test_context_manager_groups_active_evidence_and_excludes_rejected() -> None:
    repo = InMemoryEvidenceRepository()
    manager = ContextManager(repo)
    encounter_id = uuid4()

    transcript = _make_evidence(
        encounter_id,
        EvidenceSourceType.AUDIO_TRANSCRIPT,
        {"text": "My forearm has been itchy for three days."},
    )
    image = _make_evidence(
        encounter_id,
        EvidenceSourceType.IMAGE,
        {"description": "Visible redness on forearm."},
    )
    rejected = _make_evidence(
        encounter_id,
        EvidenceSourceType.IMAGE,
        {"description": "Blurry accidental frame."},
        review_status=ReviewStatus.REJECTED,
    )

    repo.add(transcript)
    repo.add(image)
    repo.add(rejected)

    snapshot = manager.build_snapshot(encounter_id)
    assert snapshot.has_sufficient_context is True
    assert len(snapshot.transcript_items) == 1
    assert len(snapshot.image_items) == 1
    assert snapshot.transcript_items[0].evidence_id == transcript.evidence_id
    assert snapshot.image_items[0].evidence_id == image.evidence_id
    assert rejected.evidence_id not in snapshot.active_evidence_ids


def test_context_manager_empty_encounter_has_insufficient_context() -> None:
    manager = ContextManager(InMemoryEvidenceRepository())
    snapshot = manager.build_snapshot(uuid4())
    assert snapshot.has_sufficient_context is False
    assert snapshot.active_evidence_ids == []
