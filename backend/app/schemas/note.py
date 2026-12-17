"""Clinical note draft schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

DEFAULT_NOTE_DISCLAIMER = "Clinical note draft — review and edit before use."


class NoteSections(BaseModel):
    """Structured clinical note sections."""

    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    reported_symptoms: list[str] = Field(default_factory=list)
    visual_observations: list[str] = Field(default_factory=list)
    document_findings: list[str] = Field(default_factory=list)
    assessment: str | None = None
    plan: str | None = None
    missing_information: list[str] = Field(default_factory=list)


class NoteResponse(BaseModel):
    """Clinical note draft with source provenance and review status."""

    note_id: UUID
    encounter_id: UUID
    status: Literal["draft", "reviewed"] = "draft"
    sections: NoteSections
    evidence_map: dict[str, list[UUID]] = Field(default_factory=dict)
    reviewed_by_clinician: bool = False
    provider: str
    disclaimer: str = DEFAULT_NOTE_DISCLAIMER
    created_at: datetime
    updated_at: datetime


class NotePatchFields(BaseModel):
    """Editable note fields for clinician review."""

    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    reported_symptoms: list[str] | None = None
    visual_observations: list[str] | None = None
    document_findings: list[str] | None = None
    assessment: str | None = None
    plan: str | None = None
    missing_information: list[str] | None = None


class NotePatchRequest(BaseModel):
    """Request payload for PATCH /api/v1/encounters/{encounter_id}/note."""

    note: NotePatchFields | None = None
    review_status: Literal["draft", "reviewed"] | None = None
