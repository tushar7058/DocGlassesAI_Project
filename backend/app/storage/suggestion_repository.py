"""Thread-safe in-memory repository for encounter suggestions."""

from threading import Lock
from uuid import UUID

from app.schemas.suggestion import SuggestionResponse


class InMemorySuggestionRepository:
    """Stores generated suggestions keyed by encounter ID."""

    def __init__(self) -> None:
        self._by_encounter: dict[UUID, list[SuggestionResponse]] = {}
        self._lock = Lock()

    def add(self, suggestion: SuggestionResponse) -> SuggestionResponse:
        """Append a suggestion for its encounter."""
        with self._lock:
            stored = suggestion.model_copy(deep=True)
            items = self._by_encounter.setdefault(stored.encounter_id, [])
            items.append(stored)
            return stored.model_copy(deep=True)

    def list_for_encounter(self, encounter_id: UUID) -> list[SuggestionResponse]:
        """Return defensive copies of suggestions for an encounter."""
        with self._lock:
            items = self._by_encounter.get(encounter_id, [])
            return [item.model_copy(deep=True) for item in items]
