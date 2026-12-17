"""FastAPI application entrypoint for DocLens AI."""

import logging
import time

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.auth import router as auth_router
from app.api.encounters import router as encounters_router
from app.api.health import router as health_router
from app.api.providers import router as providers_router
from app.core.config import get_settings
from app.core.logging import configure_logging, log_event
from app.core.media_validation import InvalidMediaTypeError, PayloadTooLargeError
from app.orchestration.inference_coordinator import InferenceCoordinator
from app.orchestration.suggestion_orchestrator import (
    InvalidModelOutputError,
    ProviderTimeoutError,
    SuggestionOrchestrator,
)
from app.providers.registry import ProviderRegistry
from app.schemas.error import ErrorDetail, ErrorResponse
from app.services.auth_service import AuthError, AuthService
from app.services.context_manager import ContextManager
from app.services.document_service import DocumentService
from app.services.email_service import EmailService
from app.services.encounter_service import (
    EncounterNotFoundError,
    EncounterService,
    InvalidEncounterStateError,
)
from app.services.note_service import NoteNotFoundError, NoteService
from app.services.report_service import ReportService
from app.services.transcription_service import TranscriptionService
from app.services.vision_service import VisionService
from app.storage.encounter_repository import InMemoryEncounterRepository
from app.storage.evidence_repository import InMemoryEvidenceRepository
from app.storage.note_repository import InMemoryNoteRepository
from app.storage.suggestion_repository import InMemorySuggestionRepository


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level, service_name=settings.app_name)
    logger = logging.getLogger("app.main")

    app = FastAPI(
        title="DocLens AI API",
        version=settings.app_version,
        description="Local-first synthetic clinical consultation simulator API.",
    )

    provider_registry = ProviderRegistry(settings)
    auth_service = AuthService(settings)
    inference_coordinator = InferenceCoordinator(
        sequential=settings.sequential_inference
    )

    encounter_service = EncounterService(InMemoryEncounterRepository())
    evidence_repository = InMemoryEvidenceRepository()
    vision_service = VisionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repository,
        vision_provider=lambda: provider_registry.vision,
        max_image_bytes=settings.max_image_bytes,
    )
    document_service = DocumentService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repository,
        ocr_provider=lambda: provider_registry.ocr,
        max_document_bytes=settings.max_document_bytes,
        max_pdf_pages=settings.max_pdf_pages,
    )
    transcription_service = TranscriptionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repository,
        stt_provider=lambda: provider_registry.stt,
        max_audio_chunk_bytes=settings.max_audio_chunk_bytes,
    )
    context_manager = ContextManager(evidence_repository)
    suggestion_repository = InMemorySuggestionRepository()
    suggestion_orchestrator = SuggestionOrchestrator(
        encounter_service=encounter_service,
        context_manager=context_manager,
        suggestion_repository=suggestion_repository,
        llm_provider=lambda: provider_registry.llm,
        debounce_seconds=settings.suggestion_debounce_seconds,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    note_service = NoteService(
        encounter_service=encounter_service,
        context_manager=context_manager,
        note_repository=InMemoryNoteRepository(),
        llm_provider=lambda: provider_registry.llm,
    )
    report_service = ReportService()
    email_service = EmailService(settings)

    app.state.provider_registry = provider_registry
    app.state.auth_service = auth_service
    app.state.inference_coordinator = inference_coordinator
    app.state.encounter_service = encounter_service
    app.state.vision_service = vision_service
    app.state.document_service = document_service
    app.state.transcription_service = transcription_service
    app.state.context_manager = context_manager
    app.state.suggestion_orchestrator = suggestion_orchestrator
    app.state.note_service = note_service
    app.state.report_service = report_service
    app.state.email_service = email_service

    @app.middleware("http")
    async def log_http_requests(request: Request, call_next):
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            log_event(
                logger,
                logging.ERROR,
                "unhandled_exception",
                f"Unhandled {type(exc).__name__} on {request.method} {request.url.path}",
                method=request.method,
                path=request.url.path,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                duration_ms=duration_ms,
                error_code=type(exc).__name__,
            )
            body = ErrorResponse(
                error=ErrorDetail(
                    code="INTERNAL_SERVER_ERROR",
                    message=f"Internal server error ({type(exc).__name__})",
                )
            )
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content=body.model_dump(),
            )

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        log_event(
            logger,
            logging.INFO,
            "http_request",
            f"{request.method} {request.url.path} -> {response.status_code}",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.exception_handler(EncounterNotFoundError)
    async def handle_encounter_not_found(
        _request: Request, exc: EncounterNotFoundError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(code="ENCOUNTER_NOT_FOUND", message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=body.model_dump(),
        )

    @app.exception_handler(InvalidEncounterStateError)
    async def handle_invalid_encounter_state(
        _request: Request, exc: InvalidEncounterStateError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(code="INVALID_ENCOUNTER_STATE", message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=body.model_dump(),
        )

    @app.exception_handler(InvalidMediaTypeError)
    async def handle_invalid_media_type(
        _request: Request, exc: InvalidMediaTypeError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(code="INVALID_MEDIA_TYPE", message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            content=body.model_dump(),
        )

    @app.exception_handler(PayloadTooLargeError)
    async def handle_payload_too_large(
        _request: Request, exc: PayloadTooLargeError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(code="PAYLOAD_TOO_LARGE", message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            content=body.model_dump(),
        )

    @app.exception_handler(InvalidModelOutputError)
    async def handle_invalid_model_output(
        _request: Request, exc: InvalidModelOutputError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(code="INVALID_MODEL_OUTPUT", message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content=body.model_dump(),
        )

    @app.exception_handler(ProviderTimeoutError)
    async def handle_provider_timeout(
        _request: Request, exc: ProviderTimeoutError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(code="PROVIDER_TIMEOUT", message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            content=body.model_dump(),
        )

    @app.exception_handler(NoteNotFoundError)
    async def handle_note_not_found(
        _request: Request, exc: NoteNotFoundError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(code="NOTE_NOT_FOUND", message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=body.model_dump(),
        )

    @app.exception_handler(AuthError)
    async def handle_auth_error(_request: Request, exc: AuthError) -> JSONResponse:
        body = ErrorResponse(error=ErrorDetail(code=exc.code, message=exc.message))
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content=body.model_dump(),
        )

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(providers_router)
    app.include_router(encounters_router)
    log_event(
        logger,
        logging.INFO,
        "app_started",
        "DocLens AI API initialized",
        app_env=settings.app_env,
        model_profile=settings.model_profile,
    )
    return app


app = create_app()
