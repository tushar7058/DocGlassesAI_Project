"""Thread-safe in-memory repository for encounter evidence records."""

from threading import Lock
from uuid import UUID

from app.schemas.evidence import EvidenceResponse


class InMemoryEvidenceRepository:
    """Stores source-linked evidence items keyed by encounter ID."""

    def __init__(self) -> None:
        self._by_encounter: dict[UUID, list[EvidenceResponse]] = {}
        self._lock = Lock()

    def add(self, evidence: EvidenceResponse) -> EvidenceResponse:
        """Append an evidence record for its encounter."""
        with self._lock:
            stored = evidence.model_copy(deep=True)
            items = self._by_encounter.setdefault(stored.encounter_id, [])
            items.append(stored)
            return stored.model_copy(deep=True)

    def list_for_encounter(self, encounter_id: UUID) -> list[EvidenceResponse]:
        """Return defensive copies of all evidence records for an encounter."""
        with self._lock:
            items = self._by_encounter.get(encounter_id, [])
            return [item.model_copy(deep=True) for item in items]
