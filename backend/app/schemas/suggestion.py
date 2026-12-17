"""Suggestion schemas and WebSocket event contract."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

DEFAULT_SUGGESTION_DISCLAIMER = (
    "AI-generated suggestion — clinician judgment required."
)


class SuggestionResponse(BaseModel):
    """Evidence-grounded follow-up question suggestion."""

    suggestion_id: UUID
    encounter_id: UUID
    kind: Literal["follow_up_question"] = "follow_up_question"
    text: str
    evidence_ids: list[UUID]
    created_at: datetime
    status: Literal["pending", "reviewed", "dismissed"] = "pending"
    provider: str
    disclaimer: str = DEFAULT_SUGGESTION_DISCLAIMER


class SuggestionCreatedEvent(BaseModel):
    """WebSocket event emitted when a new suggestion is created."""

    type: Literal["suggestion.created"] = "suggestion.created"
    suggestion_id: UUID
    text: str
    kind: Literal["follow_up_question"] = "follow_up_question"
    evidence_ids: list[UUID]
    disclaimer: str = DEFAULT_SUGGESTION_DISCLAIMER
