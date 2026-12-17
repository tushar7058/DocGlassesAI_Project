"""Mock language model provider for Milestone 4."""

from uuid import UUID

from app.providers.llm.base import SuggestionDraft
from app.schemas.context import ContextSnapshot


class MockLanguageModelProvider:
    """Generates neutral, non-diagnostic follow-up questions from snapshot evidence."""

    name = "mock"

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        if not snapshot.has_sufficient_context:
            return None

        evidence_ids: list[UUID] = []
        if snapshot.transcript_items:
            evidence_ids.append(snapshot.transcript_items[-1].evidence_id)
        if snapshot.image_items:
            evidence_ids.append(snapshot.image_items[-1].evidence_id)
        if snapshot.document_items:
            evidence_ids.append(snapshot.document_items[-1].evidence_id)
        if not evidence_ids:
            evidence_ids.append(snapshot.active_evidence_ids[-1])

        if snapshot.transcript_items and snapshot.image_items:
            text = (
                "Ask about onset timing, any new topical products or medications, "
                "and whether similar symptoms have occurred previously."
            )
        elif snapshot.image_items:
            text = (
                "Ask when the visible area was first noticed and whether it has "
                "changed in size, color, or discomfort."
            )
        else:
            text = (
                "Ask about symptom duration, severity progression, and any recent "
                "exposures or medications."
            )

        return SuggestionDraft(
            text=text,
            evidence_ids=evidence_ids,
            provider=self.name,
        )
