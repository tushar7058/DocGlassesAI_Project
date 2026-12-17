"""Unit tests for EncounterService lifecycle transitions."""

from uuid import uuid4

import pytest

from app.schemas.encounter import EncounterCreateRequest, EncounterStatus
from app.services.encounter_service import (
    EncounterNotFoundError,
    EncounterService,
    InvalidEncounterStateError,
)
from app.storage.encounter_repository import InMemoryEncounterRepository


def make_service() -> EncounterService:
    return EncounterService(InMemoryEncounterRepository())


def test_create_encounter_starts_in_created_state() -> None:
    service = make_service()
    encounter = service.create_encounter(EncounterCreateRequest())

    assert encounter.status == EncounterStatus.CREATED
    assert encounter.mode == "synthetic_demo"
    assert encounter.locale == "en-IN"
    assert encounter.ended_at is None


def test_valid_lifecycle_create_start_pause_resume_end() -> None:
    service = make_service()
    created = service.create_encounter(EncounterCreateRequest())
    active = service.start_encounter(created.encounter_id)
    assert active.status == EncounterStatus.ACTIVE

    paused = service.pause_encounter(created.encounter_id)
    assert paused.status == EncounterStatus.PAUSED

    resumed = service.resume_encounter(created.encounter_id)
    assert resumed.status == EncounterStatus.ACTIVE

    completed = service.end_encounter(created.encounter_id)
    assert completed.status == EncounterStatus.COMPLETED
    assert completed.ended_at is not None


def test_end_from_paused_succeeds() -> None:
    service = make_service()
    created = service.create_encounter(EncounterCreateRequest())
    service.start_encounter(created.encounter_id)
    service.pause_encounter(created.encounter_id)

    completed = service.end_encounter(created.encounter_id)
    assert completed.status == EncounterStatus.COMPLETED
    assert completed.ended_at is not None


def test_get_missing_encounter_raises_not_found() -> None:
    service = make_service()
    with pytest.raises(EncounterNotFoundError):
        service.get_encounter(uuid4())


def test_invalid_transitions_raise_invalid_state_error() -> None:
    service = make_service()
    created = service.create_encounter(EncounterCreateRequest())

    with pytest.raises(InvalidEncounterStateError):
        service.pause_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.resume_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.end_encounter(created.encounter_id)

    service.start_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.start_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.resume_encounter(created.encounter_id)

    service.pause_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.pause_encounter(created.encounter_id)

    service.end_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.end_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.pause_encounter(created.encounter_id)
    with pytest.raises(InvalidEncounterStateError):
        service.resume_encounter(created.encounter_id)
