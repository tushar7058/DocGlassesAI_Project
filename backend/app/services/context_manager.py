"""Context manager aggregating multimodal encounter evidence."""

from uuid import UUID

from app.schemas.context import ContextEvidenceItem, ContextSnapshot
from app.schemas.evidence import (
    EvidenceResponse,
    EvidenceSourceType,
    ReviewStatus,
)
from app.storage.evidence_repository import InMemoryEvidenceRepository


def _summarize_evidence(item: EvidenceResponse) -> str:
    content = item.content
    if item.source_type == EvidenceSourceType.AUDIO_TRANSCRIPT:
        return str(content.get("text", "")).strip()
    if item.source_type == EvidenceSourceType.IMAGE:
        return str(content.get("description", "")).strip()
    if item.source_type == EvidenceSourceType.DOCUMENT_OCR:
        return str(content.get("text", "")).strip()
    return str(content.get("text", content)).strip()


class ContextManager:
    """Queries active evidence by source and builds compact reasoning snapshots."""

    def __init__(self, evidence_repository: InMemoryEvidenceRepository) -> None:
        self._evidence_repository = evidence_repository

    def list_active_evidence(
        self,
        encounter_id: UUID,
        source_type: EvidenceSourceType | None = None,
    ) -> list[EvidenceResponse]:
        """Return non-rejected evidence for an encounter, optionally filtered by source."""
        items = self._evidence_repository.list_for_encounter(encounter_id)
        active = [item for item in items if item.review_status != ReviewStatus.REJECTED]
        if source_type is not None:
            active = [item for item in active if item.source_type == source_type]
        return active

    def build_snapshot(self, encounter_id: UUID) -> ContextSnapshot:
        """Build a compact ContextSnapshot without raw media payloads."""
        active = self.list_active_evidence(encounter_id)

        transcript_items: list[ContextEvidenceItem] = []
        image_items: list[ContextEvidenceItem] = []
        document_items: list[ContextEvidenceItem] = []
        clinician_notes: list[ContextEvidenceItem] = []

        for item in active:
            compact = ContextEvidenceItem(
                evidence_id=item.evidence_id,
                source_type=item.source_type,
                captured_at=item.captured_at,
                summary=_summarize_evidence(item),
            )
            if item.source_type == EvidenceSourceType.AUDIO_TRANSCRIPT:
                transcript_items.append(compact)
            elif item.source_type == EvidenceSourceType.IMAGE:
                image_items.append(compact)
            elif item.source_type == EvidenceSourceType.DOCUMENT_OCR:
                document_items.append(compact)
            elif item.source_type == EvidenceSourceType.CLINICIAN_NOTE:
                clinician_notes.append(compact)

        active_ids = [item.evidence_id for item in active]
        return ContextSnapshot(
            encounter_id=encounter_id,
            transcript_items=transcript_items,
            image_items=image_items,
            document_items=document_items,
            clinician_notes=clinician_notes,
            active_evidence_ids=active_ids,
            has_sufficient_context=len(active_ids) > 0,
        )
