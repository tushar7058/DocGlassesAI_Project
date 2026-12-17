"""Language model provider protocol and suggestion output contract."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.schemas.context import ContextSnapshot


@dataclass(frozen=True)
class SuggestionDraft:
    """Neutral follow-up question proposed by a LanguageModelProvider."""

    text: str
    evidence_ids: list[UUID]
    provider: str
    kind: str = "follow_up_question"


class LanguageModelProvider(Protocol):
    """Interface for replaceable language model reasoning providers."""

    name: str

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        """Generate a neutral, evidence-grounded follow-up question, or None."""
        ...
