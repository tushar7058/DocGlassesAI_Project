"""Mock language model provider for Milestones 4 and 6."""

from uuid import UUID

from app.providers.llm.base import NoteDraft, SuggestionDraft
from app.schemas.context import ContextSnapshot
from app.schemas.note import NoteSections


class MockLanguageModelProvider:
    """Generates neutral follow-up questions and evidence-only note drafts."""

    name = "mock"

    def is_ready(self) -> bool:
        return True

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

    def compose_note(self, snapshot: ContextSnapshot) -> NoteDraft:
        reported_symptoms = [
            f"Patient reports: {item.summary}"
            for item in snapshot.transcript_items
            if item.summary
        ]
        visual_observations = [
            f"Image model describes: {item.summary}"
            for item in snapshot.image_items
            if item.summary
        ]
        document_findings = [
            f"Document OCR extracted (unverified): {item.summary}"
            for item in snapshot.document_items
            if item.summary
        ]

        evidence_map: dict[str, list[UUID]] = {}
        if snapshot.transcript_items:
            evidence_map["reported_symptoms"] = [
                item.evidence_id for item in snapshot.transcript_items
            ]
        if snapshot.image_items:
            evidence_map["visual_observations"] = [
                item.evidence_id for item in snapshot.image_items
            ]
        if snapshot.document_items:
            evidence_map["document_findings"] = [
                item.evidence_id for item in snapshot.document_items
            ]

        chief_complaint = (
            reported_symptoms[0] if reported_symptoms else None
        )
        hpi = " ".join(reported_symptoms) if reported_symptoms else None

        missing_information: list[str] = [
            "Vital signs: not_provided",
            "Past medical history & allergies: not_provided",
            "Clinician assessment & plan: pending clinician entry",
        ]
        if not reported_symptoms:
            missing_information.insert(0, "Patient-reported symptoms: not_provided")
        if not visual_observations:
            missing_information.append("Visual observations: not_provided")
        if not document_findings:
            missing_information.append("Document/lab findings: not_provided")

        sections = NoteSections(
            chief_complaint=chief_complaint,
            history_of_present_illness=hpi,
            reported_symptoms=reported_symptoms,
            visual_observations=visual_observations,
            document_findings=document_findings,
            assessment=None,
            plan=None,
            missing_information=missing_information,
        )

        return NoteDraft(
            sections=sections,
            evidence_map=evidence_map,
            provider=self.name,
        )
