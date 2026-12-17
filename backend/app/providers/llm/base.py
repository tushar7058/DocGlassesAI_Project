"""Language model provider protocol and structured output contracts."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.schemas.context import ContextSnapshot
from app.schemas.note import NoteSections


@dataclass(frozen=True)
class SuggestionDraft:
    """Neutral follow-up question proposed by a LanguageModelProvider."""

    text: str
    evidence_ids: list[UUID]
    provider: str
    kind: str = "follow_up_question"


@dataclass(frozen=True)
class NoteDraft:
    """Evidence-only clinical note draft proposed by a LanguageModelProvider."""

    sections: NoteSections
    evidence_map: dict[str, list[UUID]]
    provider: str


class LanguageModelProvider(Protocol):
    """Interface for replaceable language model reasoning providers."""

    name: str

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        """Generate a neutral, evidence-grounded follow-up question, or None."""
        ...

    def compose_note(self, snapshot: ContextSnapshot) -> NoteDraft:
        """Compose an evidence-only clinical note draft without inventing facts."""
        ...
