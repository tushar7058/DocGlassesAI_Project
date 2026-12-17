"""Encounter lifecycle REST API router."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status

from app.schemas.encounter import EncounterCreateRequest, EncounterResponse
from app.services.encounter_service import EncounterService

router = APIRouter(prefix="/api/v1/encounters", tags=["encounters"])


def get_encounter_service(request: Request) -> EncounterService:
    """Resolve the application-scoped EncounterService."""
    return request.app.state.encounter_service


@router.post("", response_model=EncounterResponse, status_code=status.HTTP_201_CREATED)
def create_encounter(
    service: Annotated[EncounterService, Depends(get_encounter_service)],
    payload: EncounterCreateRequest | None = None,
) -> EncounterResponse:
    """Create a new synthetic encounter in 'created' state."""
    return service.create_encounter(payload or EncounterCreateRequest())


@router.get("/{encounter_id}", response_model=EncounterResponse)
def get_encounter(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
) -> EncounterResponse:
    """Retrieve encounter metadata and lifecycle status."""
    return service.get_encounter(encounter_id)


@router.post("/{encounter_id}/start", response_model=EncounterResponse)
def start_encounter(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
) -> EncounterResponse:
    """Start an encounter, transitioning from 'created' to 'active'."""
    return service.start_encounter(encounter_id)


@router.post("/{encounter_id}/pause", response_model=EncounterResponse)
def pause_encounter(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
) -> EncounterResponse:
    """Pause an active encounter."""
    return service.pause_encounter(encounter_id)


@router.post("/{encounter_id}/resume", response_model=EncounterResponse)
def resume_encounter(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
) -> EncounterResponse:
    """Resume a paused encounter."""
    return service.resume_encounter(encounter_id)


@router.post("/{encounter_id}/end", response_model=EncounterResponse)
def end_encounter(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
) -> EncounterResponse:
    """Finalize and complete an active or paused encounter."""
    return service.end_encounter(encounter_id)
