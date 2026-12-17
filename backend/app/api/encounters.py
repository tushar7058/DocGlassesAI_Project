"""Encounter lifecycle and evidence REST API router."""

import logging
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    Query,
    Request,
    Response,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from pydantic import ValidationError

from app.api.auth import get_optional_doctor
from app.core.logging import log_event
from app.core.media_validation import (
    InvalidMediaTypeError,
    PayloadTooLargeError,
    read_upload_bounded,
)
from app.orchestration.suggestion_orchestrator import SuggestionOrchestrator
from app.schemas.auth import DoctorProfile
from app.schemas.encounter import (
    EncounterCreateRequest,
    EncounterResponse,
    EncounterStatus,
)
from app.schemas.evidence import EvidenceResponse, ImageCaptureSource
from app.schemas.note import NotePatchRequest, NoteResponse
from app.schemas.stream import (
    AudioChunkEvent,
    AudioStartEvent,
    AudioStopEvent,
    PingEvent,
    PongEvent,
    StreamErrorEvent,
)
from app.schemas.suggestion import SuggestionCreatedEvent, SuggestionResponse
from app.services.document_service import DocumentService
from app.services.email_service import EmailDeliveryError, EmailService
from app.services.encounter_service import (
    EncounterNotFoundError,
    EncounterService,
    InvalidEncounterStateError,
)
from app.services.note_service import NoteService
from app.services.report_service import ReportService
from app.services.transcription_service import TranscriptionService
from app.services.vision_service import VisionService

router = APIRouter(
    prefix="/api/v1/encounters",
    tags=["encounters"],
    dependencies=[Depends(get_optional_doctor)],
)
logger = logging.getLogger("app.api.encounters")


def get_encounter_service(request: Request) -> EncounterService:
    """Resolve the application-scoped EncounterService."""
    return request.app.state.encounter_service


def get_vision_service(request: Request) -> VisionService:
    """Resolve the application-scoped VisionService."""
    return request.app.state.vision_service


def get_document_service(request: Request) -> DocumentService:
    """Resolve the application-scoped DocumentService."""
    return request.app.state.document_service


def get_suggestion_orchestrator(request: Request) -> SuggestionOrchestrator:
    """Resolve the application-scoped SuggestionOrchestrator."""
    return request.app.state.suggestion_orchestrator


def get_note_service(request: Request) -> NoteService:
    """Resolve the application-scoped NoteService."""
    return request.app.state.note_service


def get_report_service(request: Request) -> ReportService:
    """Resolve the application-scoped ReportService."""
    return request.app.state.report_service


def get_email_service(request: Request) -> EmailService:
    """Resolve the application-scoped EmailService."""
    return request.app.state.email_service


def _deliver_report_email(
    encounter_id: UUID,
    encounter: EncounterResponse,
    pdf_bytes: bytes,
    encounter_service: EncounterService,
    email_service: EmailService,
) -> None:
    try:
        email_service.send_encounter_report(encounter, pdf_bytes)
        encounter_service.update_email_delivery_status(encounter_id, "sent")
    except EmailDeliveryError:
        encounter_service.update_email_delivery_status(encounter_id, "failed")


@router.post("", response_model=EncounterResponse, status_code=status.HTTP_201_CREATED)
def create_encounter(
    service: Annotated[EncounterService, Depends(get_encounter_service)],
    doctor: Annotated[DoctorProfile | None, Depends(get_optional_doctor)] = None,
    payload: EncounterCreateRequest | None = None,
) -> EncounterResponse:
    """Create a new synthetic encounter in 'created' state."""
    encounter = service.create_encounter(
        payload or EncounterCreateRequest(),
        doctor=doctor,
    )
    log_event(
        logger,
        logging.INFO,
        "encounter_created",
        "Encounter created",
        encounter_id=str(encounter.encounter_id),
        patient_id=encounter.patient_id,
        status=encounter.status.value,
    )
    return encounter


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
    encounter = service.start_encounter(encounter_id)
    log_event(
        logger,
        logging.INFO,
        "encounter_started",
        "Encounter started",
        encounter_id=str(encounter_id),
        status=encounter.status.value,
    )
    return encounter


@router.post("/{encounter_id}/pause", response_model=EncounterResponse)
def pause_encounter(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
) -> EncounterResponse:
    """Pause an active encounter."""
    encounter = service.pause_encounter(encounter_id)
    log_event(
        logger,
        logging.INFO,
        "encounter_paused",
        "Encounter paused",
        encounter_id=str(encounter_id),
        status=encounter.status.value,
    )
    return encounter


@router.post("/{encounter_id}/resume", response_model=EncounterResponse)
def resume_encounter(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
) -> EncounterResponse:
    """Resume a paused encounter."""
    encounter = service.resume_encounter(encounter_id)
    log_event(
        logger,
        logging.INFO,
        "encounter_resumed",
        "Encounter resumed",
        encounter_id=str(encounter_id),
        status=encounter.status.value,
    )
    return encounter


@router.post("/{encounter_id}/end", response_model=EncounterResponse)
def end_encounter(
    encounter_id: UUID,
    background_tasks: BackgroundTasks,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
    note_service: Annotated[NoteService, Depends(get_note_service)],
    vision_service: Annotated[VisionService, Depends(get_vision_service)],
    report_service: Annotated[ReportService, Depends(get_report_service)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
) -> EncounterResponse:
    """Finalize and complete an active or paused encounter and generate note draft."""
    current = service.get_encounter(encounter_id)
    if current.status == EncounterStatus.COMPLETED:
        if current.note_id is not None:
            return current
        note = note_service.generate_note_for_encounter(encounter_id)
        return service.attach_note_id(encounter_id, note.note_id)

    if current.status not in {EncounterStatus.ACTIVE, EncounterStatus.PAUSED}:
        raise InvalidEncounterStateError(
            encounter_id=encounter_id,
            current_status=current.status,
            action="end",
        )

    note = note_service.generate_note_for_encounter(encounter_id)
    service.end_encounter(encounter_id)
    completed = service.attach_note_id(encounter_id, note.note_id)

    if completed.doctor_email:
        evidence = vision_service.list_encounter_evidence(encounter_id)
        pdf_bytes = report_service.generate_pdf(completed, note, evidence)
        completed = service.update_email_delivery_status(encounter_id, "queued")
        background_tasks.add_task(
            _deliver_report_email,
            encounter_id,
            completed,
            pdf_bytes,
            service,
            email_service,
        )

    log_event(
        logger,
        logging.INFO,
        "encounter_ended",
        "Encounter completed and note generated",
        encounter_id=str(encounter_id),
        patient_id=completed.patient_id,
        status=completed.status.value,
        note_id=str(note.note_id),
        email_delivery_status=completed.email_delivery_status,
    )
    return completed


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
    evidence = vision_service.process_image(
        encounter_id=encounter_id,
        image_bytes=image_bytes,
        declared_content_type=file.content_type,
        source=source,
        captured_at=captured_at,
    )
    log_event(
        logger,
        logging.INFO,
        "image_uploaded",
        "Image processed for encounter",
        encounter_id=str(encounter_id),
        evidence_id=str(evidence.evidence_id),
        source=source.value,
        byte_size=len(image_bytes),
    )
    return evidence


@router.post(
    "/{encounter_id}/documents",
    response_model=EvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_encounter_document(
    encounter_id: UUID,
    document_service: Annotated[DocumentService, Depends(get_document_service)],
    file: Annotated[UploadFile, File(...)],
    captured_at: Annotated[datetime | None, Form()] = None,
) -> EvidenceResponse:
    """Upload a synthetic PDF, JPEG, or PNG report for an active encounter."""
    document_bytes = await read_upload_bounded(
        file, document_service.max_document_bytes
    )
    evidence = document_service.process_document(
        encounter_id=encounter_id,
        document_bytes=document_bytes,
        declared_content_type=file.content_type,
        captured_at=captured_at,
    )
    log_event(
        logger,
        logging.INFO,
        "document_uploaded",
        "Document processed for encounter",
        encounter_id=str(encounter_id),
        evidence_id=str(evidence.evidence_id),
        byte_size=len(document_bytes),
    )
    return evidence


@router.get("/{encounter_id}/evidence", response_model=list[EvidenceResponse])
def list_encounter_evidence(
    encounter_id: UUID,
    vision_service: Annotated[VisionService, Depends(get_vision_service)],
) -> list[EvidenceResponse]:
    """Return source-linked evidence metadata and observations for an encounter."""
    return vision_service.list_encounter_evidence(encounter_id)


@router.get("/{encounter_id}/suggestions", response_model=list[SuggestionResponse])
def list_encounter_suggestions(
    encounter_id: UUID,
    orchestrator: Annotated[
        SuggestionOrchestrator, Depends(get_suggestion_orchestrator)
    ],
) -> list[SuggestionResponse]:
    """Return generated follow-up suggestions for an encounter."""
    return orchestrator.list_suggestions(encounter_id)


@router.post("/{encounter_id}/suggestions", response_model=SuggestionResponse | None)
async def create_encounter_suggestion(
    encounter_id: UUID,
    orchestrator: Annotated[
        SuggestionOrchestrator, Depends(get_suggestion_orchestrator)
    ],
) -> SuggestionResponse | None:
    """Generate a new evidence-grounded follow-up question for an active encounter."""
    return await orchestrator.generate_suggestion(encounter_id)


@router.get("/{encounter_id}/note", response_model=NoteResponse)
def get_encounter_note(
    encounter_id: UUID,
    note_service: Annotated[NoteService, Depends(get_note_service)],
) -> NoteResponse:
    """Return the generated clinical note draft for an encounter."""
    return note_service.get_note(encounter_id)


@router.get("/{encounter_id}/report.pdf")
def download_encounter_report_pdf(
    encounter_id: UUID,
    service: Annotated[EncounterService, Depends(get_encounter_service)],
    note_service: Annotated[NoteService, Depends(get_note_service)],
    vision_service: Annotated[VisionService, Depends(get_vision_service)],
    report_service: Annotated[ReportService, Depends(get_report_service)],
) -> Response:
    """Generate and return a formatted PDF consultation report."""
    encounter = service.get_encounter(encounter_id)
    note = note_service.get_note(encounter_id)
    evidence = vision_service.list_encounter_evidence(encounter_id)
    pdf_bytes = report_service.generate_pdf(encounter, note, evidence)
    filename = f"consultation-report-{encounter.patient_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/{encounter_id}/note", response_model=NoteResponse)
def update_encounter_note(
    encounter_id: UUID,
    payload: NotePatchRequest,
    note_service: Annotated[NoteService, Depends(get_note_service)],
) -> NoteResponse:
    """Update clinician-edited note fields and review status."""
    return note_service.update_note(encounter_id, payload)


@router.get("/{encounter_id}/export")
def export_encounter_note(
    encounter_id: UUID,
    note_service: Annotated[NoteService, Depends(get_note_service)],
    format: Annotated[Literal["md"], Query()] = "md",
) -> Response:
    """Export the clinical note draft as Markdown."""
    _ = format
    markdown = note_service.export_markdown(encounter_id)
    return Response(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="encounter-{encounter_id}.md"'
        },
    )


@router.websocket("/{encounter_id}/stream")
async def encounter_stream(websocket: WebSocket, encounter_id: UUID) -> None:
    """WebSocket stream for encounter audio chunks and transcript events."""
    await websocket.accept()
    encounter_service: EncounterService = websocket.app.state.encounter_service
    transcription_service: TranscriptionService = (
        websocket.app.state.transcription_service
    )
    orchestrator: SuggestionOrchestrator = (
        websocket.app.state.suggestion_orchestrator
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

                        async def _emit_suggestion(
                            suggestion: SuggestionResponse,
                        ) -> None:
                            evt = SuggestionCreatedEvent(
                                suggestion_id=suggestion.suggestion_id,
                                text=suggestion.text,
                                evidence_ids=suggestion.evidence_ids,
                                disclaimer=suggestion.disclaimer,
                            )
                            await websocket.send_json(evt.model_dump(mode="json"))

                        orchestrator.schedule_debounced_suggestion(
                            encounter_id, _emit_suggestion
                        )
                except ValidationError:
                    await websocket.send_json(
                        StreamErrorEvent(
                            code="INVALID_MEDIA_TYPE",
                            message="Malformed audio.chunk payload.",
                        ).model_dump(mode="json")
                    )
                except InvalidEncounterStateError as exc:
                    if exc.current_status in {
                        EncounterStatus.FINALIZING,
                        EncounterStatus.COMPLETED,
                    }:
                        continue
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
