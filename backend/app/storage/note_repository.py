"""Thread-safe in-memory repository for clinical note drafts."""

from threading import Lock
from uuid import UUID

from app.schemas.note import NoteResponse


class InMemoryNoteRepository:
    """Stores one clinical note draft per encounter."""

    def __init__(self) -> None:
        self._by_encounter: dict[UUID, NoteResponse] = {}
        self._lock = Lock()

    def save(self, note: NoteResponse) -> NoteResponse:
        """Persist or update the note for an encounter."""
        with self._lock:
            stored = note.model_copy(deep=True)
            self._by_encounter[stored.encounter_id] = stored
            return stored.model_copy(deep=True)

    def get_by_encounter(self, encounter_id: UUID) -> NoteResponse | None:
        """Return the note for an encounter, or None if not generated yet."""
        with self._lock:
            note = self._by_encounter.get(encounter_id)
            return note.model_copy(deep=True) if note is not None else None
