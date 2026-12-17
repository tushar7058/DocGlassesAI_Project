"""Encounter lifecycle and evidence REST API router."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status

from app.core.media_validation import read_upload_bounded
from app.schemas.encounter import EncounterCreateRequest, EncounterResponse
from app.schemas.evidence import EvidenceResponse, ImageCaptureSource
from app.services.encounter_service import EncounterService
from app.services.vision_service import VisionService

router = APIRouter(prefix="/api/v1/encounters", tags=["encounters"])


def get_encounter_service(request: Request) -> EncounterService:
    """Resolve the application-scoped EncounterService."""
    return request.app.state.encounter_service


def get_vision_service(request: Request) -> VisionService:
    """Resolve the application-scoped VisionService."""
    return request.app.state.vision_service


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


@router.post(
    "/{encounter_id}/images",
    response_model=EvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_encounter_image(
    encounter_id: UUID,
    vision_service: Annotated[VisionService, Depends(get_vision_service)],
    file: Annotated[UploadFile, File(...)],
    source: Annotated[ImageCaptureSource, Form()] = ImageCaptureSource.WEBCAM_CAPTURE,
    captured_at: Annotated[datetime | None, Form()] = None,
) -> EvidenceResponse:
    """Upload a captured frame or synthetic image for an active encounter."""
    image_bytes = await read_upload_bounded(file, vision_service.max_image_bytes)
    return vision_service.process_image(
        encounter_id=encounter_id,
        image_bytes=image_bytes,
        declared_content_type=file.content_type,
        source=source,
        captured_at=captured_at,
    )


@router.get("/{encounter_id}/evidence", response_model=list[EvidenceResponse])
def list_encounter_evidence(
    encounter_id: UUID,
    vision_service: Annotated[VisionService, Depends(get_vision_service)],
) -> list[EvidenceResponse]:
    """Return source-linked evidence metadata and observations for an encounter."""
    return vision_service.list_encounter_evidence(encounter_id)
