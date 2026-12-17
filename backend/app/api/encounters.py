"""Encounter lifecycle and evidence REST API router."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from pydantic import ValidationError

from app.core.media_validation import (
    InvalidMediaTypeError,
    PayloadTooLargeError,
    read_upload_bounded,
)
from app.schemas.encounter import EncounterCreateRequest, EncounterResponse
from app.schemas.evidence import EvidenceResponse, ImageCaptureSource
from app.schemas.stream import (
    AudioChunkEvent,
    AudioStartEvent,
    AudioStopEvent,
    PingEvent,
    PongEvent,
    StreamErrorEvent,
)
from app.services.encounter_service import (
    EncounterNotFoundError,
    EncounterService,
    InvalidEncounterStateError,
)
from app.services.transcription_service import TranscriptionService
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


@router.websocket("/{encounter_id}/stream")
async def encounter_stream(websocket: WebSocket, encounter_id: UUID) -> None:
    """WebSocket stream for encounter audio chunks and transcript events."""
    await websocket.accept()
    encounter_service: EncounterService = websocket.app.state.encounter_service
    transcription_service: TranscriptionService = (
        websocket.app.state.transcription_service
    )

    try:
        encounter_service.get_encounter(encounter_id)
    except EncounterNotFoundError as exc:
        await websocket.send_json(
            StreamErrorEvent(
                code="ENCOUNTER_NOT_FOUND",
                message=str(exc),
                retryable=False,
            ).model_dump(mode="json")
        )
        await websocket.close(code=1008)
        return

    sample_rate = 16000
    encoding = "pcm_s16le"

    try:
        while True:
            raw_message = await websocket.receive_json()
            msg_type = raw_message.get("type") if isinstance(raw_message, dict) else None

            if msg_type == "ping":
                PingEvent.model_validate(raw_message)
                await websocket.send_json(PongEvent().model_dump(mode="json"))
            elif msg_type == "audio.start":
                start_evt = AudioStartEvent.model_validate(raw_message)
                sample_rate = start_evt.sample_rate
                encoding = start_evt.encoding
            elif msg_type == "audio.stop":
                AudioStopEvent.model_validate(raw_message)
            elif msg_type == "audio.chunk":
                try:
                    chunk_evt = AudioChunkEvent.model_validate(raw_message)
                    events = transcription_service.process_audio_chunk(
                        encounter_id=encounter_id,
                        sequence=chunk_evt.sequence,
                        encoded_data=chunk_evt.data,
                        sample_rate=sample_rate,
                        encoding=chunk_evt.encoding or encoding,
                    )
                    if events is not None:
                        partial_evt, final_evt = events
                        await websocket.send_json(partial_evt.model_dump(mode="json"))
                        await websocket.send_json(final_evt.model_dump(mode="json"))
                except ValidationError:
                    await websocket.send_json(
                        StreamErrorEvent(
                            code="INVALID_MEDIA_TYPE",
                            message="Malformed audio.chunk payload.",
                        ).model_dump(mode="json")
                    )
                except InvalidEncounterStateError as exc:
                    await websocket.send_json(
                        StreamErrorEvent(
                            code="INVALID_ENCOUNTER_STATE",
                            message=str(exc),
                        ).model_dump(mode="json")
                    )
                except InvalidMediaTypeError as exc:
                    await websocket.send_json(
                        StreamErrorEvent(
                            code="INVALID_MEDIA_TYPE",
                            message=str(exc),
                        ).model_dump(mode="json")
                    )
                except PayloadTooLargeError as exc:
                    await websocket.send_json(
                        StreamErrorEvent(
                            code="PAYLOAD_TOO_LARGE",
                            message=str(exc),
                        ).model_dump(mode="json")
                    )
            else:
                await websocket.send_json(
                    StreamErrorEvent(
                        code="INVALID_MEDIA_TYPE",
                        message=f"Unsupported WebSocket event type '{msg_type}'.",
                    ).model_dump(mode="json")
                )
    except WebSocketDisconnect:
        return
