"""Evidence schemas for multimodal encounter observations."""

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ImageCaptureSource(StrEnum):
    """Origin of a submitted image."""

    WEBCAM_CAPTURE = "webcam_capture"
    USER_UPLOAD = "user_upload"


class EvidenceSourceType(StrEnum):
    """Allowed evidence source types in encounter context."""

    AUDIO_TRANSCRIPT = "audio_transcript"
    IMAGE = "image"
    DOCUMENT_OCR = "document_ocr"
    CLINICIAN_NOTE = "clinician_note"


class ReviewStatus(StrEnum):
    """Clinician review state for an evidence item."""

    UNREVIEWED = "unreviewed"
    REVIEWED = "reviewed"
    REJECTED = "rejected"


class EvidenceResponse(BaseModel):
    """Source-linked evidence record returned by the API."""

    evidence_id: UUID
    encounter_id: UUID
    source_type: EvidenceSourceType
    captured_at: datetime
    content: dict[str, Any]
    provider: str
    model_version: str | None = None
    confidence: float | None = None
    source_asset_id: UUID | None = None
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED
