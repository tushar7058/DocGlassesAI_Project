"""Thread-safe in-memory repository for synthetic encounters."""

from threading import Lock
from uuid import UUID

from app.schemas.encounter import EncounterResponse


class InMemoryEncounterRepository:
    """Stores encounters in memory with defensive copying for thread safety."""

    def __init__(self) -> None:
        self._encounters: dict[UUID, EncounterResponse] = {}
        self._lock = Lock()

    def save(self, encounter: EncounterResponse) -> EncounterResponse:
        """Persist a new or updated encounter record."""
        with self._lock:
            stored = encounter.model_copy(deep=True)
            self._encounters[stored.encounter_id] = stored
            return stored.model_copy(deep=True)

    def get(self, encounter_id: UUID) -> EncounterResponse | None:
        """Return an encounter by ID, or None if not found."""
        with self._lock:
            encounter = self._encounters.get(encounter_id)
            return encounter.model_copy(deep=True) if encounter is not None else None
