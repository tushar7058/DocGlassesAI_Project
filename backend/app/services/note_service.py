"""Clinical note composition, clinician review updates, and Markdown export."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.orchestration.suggestion_orchestrator import InvalidModelOutputError
from app.providers.llm.base import LanguageModelProvider
from app.schemas.note import NotePatchRequest, NoteResponse
from app.services.context_manager import ContextManager
from app.services.encounter_service import EncounterService
from app.storage.note_repository import InMemoryNoteRepository


class NoteNotFoundError(Exception):
    """Raised when no note draft exists for an encounter."""

    def __init__(self, encounter_id: UUID) -> None:
        self.encounter_id = encounter_id
        super().__init__(f"No clinical note draft found for encounter {encounter_id}.")


class NoteService:
    """Composes, validates, updates, and exports clinical note drafts."""

    def __init__(
        self,
        encounter_service: EncounterService,
        context_manager: ContextManager,
        note_repository: InMemoryNoteRepository,
        llm_provider: LanguageModelProvider | Callable[[], LanguageModelProvider],
    ) -> None:
        self._encounter_service = encounter_service
        self._context_manager = context_manager
        self._note_repository = note_repository
        self._llm_provider = llm_provider

    def _get_provider(self) -> LanguageModelProvider:
        if callable(self._llm_provider):
            return self._llm_provider()
        return self._llm_provider

    def generate_note_for_encounter(self, encounter_id: UUID) -> NoteResponse:
        """Compose and store an evidence-only note draft for an encounter."""
        self._encounter_service.get_encounter(encounter_id)
        snapshot = self._context_manager.build_snapshot(encounter_id)
        draft = self._get_provider().compose_note(snapshot)

        valid_ids = set(snapshot.active_evidence_ids)
        for section, ref_ids in draft.evidence_map.items():
            if not set(ref_ids).issubset(valid_ids):
                raise InvalidModelOutputError(
                    f"Note section '{section}' referenced unknown evidence IDs."
                )

        now = datetime.now(UTC)
        note = NoteResponse(
            note_id=uuid4(),
            encounter_id=encounter_id,
            status="draft",
            sections=draft.sections,
            evidence_map=draft.evidence_map,
            reviewed_by_clinician=False,
            provider=draft.provider,
            created_at=now,
            updated_at=now,
        )
        return self._note_repository.save(note)

    def get_note(self, encounter_id: UUID) -> NoteResponse:
        """Retrieve the note draft for an encounter."""
        self._encounter_service.get_encounter(encounter_id)
        note = self._note_repository.get_by_encounter(encounter_id)
        if note is None:
            raise NoteNotFoundError(encounter_id)
        return note

    def update_note(
        self, encounter_id: UUID, payload: NotePatchRequest
    ) -> NoteResponse:
        """Apply clinician edits and review status to an existing note draft."""
        existing = self.get_note(encounter_id)
        updated_sections = existing.sections

        if payload.note is not None:
            patch_data = payload.note.model_dump(exclude_unset=True)
            updated_sections = existing.sections.model_copy(update=patch_data)

        new_status = payload.review_status or existing.status
        reviewed = new_status == "reviewed"

        updated = existing.model_copy(
            update={
                "sections": updated_sections,
                "status": new_status,
                "reviewed_by_clinician": reviewed,
                "updated_at": datetime.now(UTC),
            }
        )
        return self._note_repository.save(updated)

    def export_markdown(self, encounter_id: UUID) -> str:
        """Render the clinical note draft as a structured Markdown document."""
        note = self.get_note(encounter_id)
        s = note.sections

        def _fmt_list(items: list[str]) -> str:
            if not items:
                return "- Not provided"
            return "\n".join(f"- {item}" for item in items)

        lines = [
            f"# DocLens AI — Clinical Note Draft ({note.status.upper()})",
            "",
            f"> {note.disclaimer}",
            "",
            f"- **Encounter ID:** `{note.encounter_id}`",
            f"- **Note ID:** `{note.note_id}`",
            f"- **Reviewed by Clinician:** {'Yes' if note.reviewed_by_clinician else 'No'}",
            "",
            "## Chief Complaint",
            s.chief_complaint or "Not provided",
            "",
            "## History of Present Illness",
            s.history_of_present_illness or "Not provided",
            "",
            "## Reported Symptoms",
            _fmt_list(s.reported_symptoms),
            "",
            "## Visual Observations",
            _fmt_list(s.visual_observations),
            "",
            "## Document Findings",
            _fmt_list(s.document_findings),
            "",
            "## Assessment",
            s.assessment or "Not provided",
            "",
            "## Plan",
            s.plan or "Not provided",
            "",
            "## Missing Information",
            _fmt_list(s.missing_information),
            "",
        ]
        return "\n".join(lines)
