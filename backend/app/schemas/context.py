"""Compact encounter context snapshot schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.evidence import EvidenceSourceType


class ContextEvidenceItem(BaseModel):
    """Compact representation of a single active evidence record."""

    evidence_id: UUID
    source_type: EvidenceSourceType
    captured_at: datetime
    summary: str


class ContextSnapshot(BaseModel):
    """Compact multimodal reasoning snapshot for an encounter."""

    encounter_id: UUID
    transcript_items: list[ContextEvidenceItem]
    image_items: list[ContextEvidenceItem]
    document_items: list[ContextEvidenceItem]
    clinician_notes: list[ContextEvidenceItem]
    active_evidence_ids: list[UUID]
    has_sufficient_context: bool
