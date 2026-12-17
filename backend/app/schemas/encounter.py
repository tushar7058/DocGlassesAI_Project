"""Encounter lifecycle schemas."""

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

EmailDeliveryStatus = Literal["not_requested", "queued", "sent", "failed"]


class EncounterStatus(StrEnum):
    """Lifecycle states for a synthetic clinical encounter."""

    CREATED = "created"
    ACTIVE = "active"
    PAUSED = "paused"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    FAILED = "failed"


class EncounterCreateRequest(BaseModel):
    """Request payload to create a new synthetic encounter."""

    mode: str = Field(default="synthetic_demo", min_length=1, max_length=64)
    locale: str = Field(default="en-IN", min_length=2, max_length=32)
    patient_id: str = Field(default="DEMO-PAT-001", min_length=1, max_length=64)


class EncounterResponse(BaseModel):
    """Public encounter metadata and lifecycle state."""

    encounter_id: UUID
    status: EncounterStatus
    mode: str
    locale: str
    patient_id: str = "DEMO-PAT-001"
    doctor_email: str | None = None
    doctor_name: str | None = None
    email_delivery_status: EmailDeliveryStatus = "not_requested"
    created_at: datetime
    ended_at: datetime | None = None
    note_id: UUID | None = None
