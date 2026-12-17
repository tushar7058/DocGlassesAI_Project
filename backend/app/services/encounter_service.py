"""Encounter lifecycle business logic and state-transition validation."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.schemas.auth import DoctorProfile
from app.schemas.encounter import (
    EmailDeliveryStatus,
    EncounterCreateRequest,
    EncounterResponse,
    EncounterStatus,
)
from app.storage.encounter_repository import InMemoryEncounterRepository


class EncounterNotFoundError(Exception):
    """Raised when an encounter ID does not exist in the repository."""

    def __init__(self, encounter_id: UUID) -> None:
        self.encounter_id = encounter_id
        super().__init__(f"Encounter {encounter_id} was not found.")


class InvalidEncounterStateError(Exception):
    """Raised when an encounter lifecycle transition is invalid."""

    def __init__(
        self,
        encounter_id: UUID,
        current_status: EncounterStatus,
        action: str,
    ) -> None:
        self.encounter_id = encounter_id
        self.current_status = current_status
        self.action = action
        super().__init__(
            f"Cannot {action} encounter {encounter_id} from state '{current_status}'."
        )


class EncounterService:
    """Manages synthetic encounter creation and state transitions."""

    def __init__(self, repository: InMemoryEncounterRepository) -> None:
        self._repository = repository

    def create_encounter(
        self,
        payload: EncounterCreateRequest,
        doctor: DoctorProfile | None = None,
    ) -> EncounterResponse:
        """Create a new encounter in the 'created' state."""
        encounter = EncounterResponse(
            encounter_id=uuid4(),
            status=EncounterStatus.CREATED,
            mode=payload.mode,
            locale=payload.locale,
            patient_id=payload.patient_id.strip() or "DEMO-PAT-001",
            doctor_email=doctor.email if doctor else None,
            doctor_name=doctor.name if doctor else None,
            email_delivery_status="not_requested",
            created_at=datetime.now(UTC),
            ended_at=None,
        )
        return self._repository.save(encounter)

    def get_encounter(self, encounter_id: UUID) -> EncounterResponse:
        """Retrieve an existing encounter or raise EncounterNotFoundError."""
        encounter = self._repository.get(encounter_id)
        if encounter is None:
            raise EncounterNotFoundError(encounter_id)
        return encounter

    def start_encounter(self, encounter_id: UUID) -> EncounterResponse:
        """Transition an encounter from 'created' to 'active'."""
        return self._transition(
            encounter_id=encounter_id,
            allowed_from={EncounterStatus.CREATED},
            target_status=EncounterStatus.ACTIVE,
            action="start",
        )

    def pause_encounter(self, encounter_id: UUID) -> EncounterResponse:
        """Transition an encounter from 'active' to 'paused'."""
        return self._transition(
            encounter_id=encounter_id,
            allowed_from={EncounterStatus.ACTIVE},
            target_status=EncounterStatus.PAUSED,
            action="pause",
        )

    def resume_encounter(self, encounter_id: UUID) -> EncounterResponse:
        """Transition an encounter from 'paused' to 'active'."""
        return self._transition(
            encounter_id=encounter_id,
            allowed_from={EncounterStatus.PAUSED},
            target_status=EncounterStatus.ACTIVE,
            action="resume",
        )

    def end_encounter(self, encounter_id: UUID) -> EncounterResponse:
        """Transition an 'active' or 'paused' encounter through 'finalizing' to 'completed'."""
        finalizing = self._transition(
            encounter_id=encounter_id,
            allowed_from={EncounterStatus.ACTIVE, EncounterStatus.PAUSED},
            target_status=EncounterStatus.FINALIZING,
            action="end",
        )
        completed = finalizing.model_copy(
            update={
                "status": EncounterStatus.COMPLETED,
                "ended_at": datetime.now(UTC),
            }
        )
        return self._repository.save(completed)

    def attach_note_id(self, encounter_id: UUID, note_id: UUID) -> EncounterResponse:
        """Attach the generated note_id to a completed encounter."""
        encounter = self.get_encounter(encounter_id)
        updated = encounter.model_copy(update={"note_id": note_id})
        return self._repository.save(updated)

    def update_email_delivery_status(
        self, encounter_id: UUID, delivery_status: EmailDeliveryStatus
    ) -> EncounterResponse:
        """Update the PDF report email delivery status on an encounter."""
        encounter = self.get_encounter(encounter_id)
        updated = encounter.model_copy(
            update={"email_delivery_status": delivery_status}
        )
        return self._repository.save(updated)

    def _transition(
        self,
        encounter_id: UUID,
        allowed_from: set[EncounterStatus],
        target_status: EncounterStatus,
        action: str,
    ) -> EncounterResponse:
        encounter = self.get_encounter(encounter_id)
        if encounter.status not in allowed_from:
            raise InvalidEncounterStateError(
                encounter_id=encounter_id,
                current_status=encounter.status,
                action=action,
            )
        updated = encounter.model_copy(update={"status": target_status})
        return self._repository.save(updated)
