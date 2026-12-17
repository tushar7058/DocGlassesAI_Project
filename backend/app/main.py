"""FastAPI application entrypoint for DocLens AI."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.encounters import router as encounters_router
from app.api.health import router as health_router
from app.api.providers import router as providers_router
from app.core.config import get_settings
from app.core.media_validation import InvalidMediaTypeError, PayloadTooLargeError
from app.providers.stt.base import SpeechToTextProvider
from app.providers.stt.faster_whisper import FasterWhisperProvider
from app.providers.stt.mock import MockSpeechToTextProvider
from app.providers.vision.mock import MockVisionProvider
from app.schemas.error import ErrorDetail, ErrorResponse
from app.services.encounter_service import (
    EncounterNotFoundError,
    EncounterService,
    InvalidEncounterStateError,
)
from app.services.transcription_service import TranscriptionService
from app.services.vision_service import VisionService
from app.storage.encounter_repository import InMemoryEncounterRepository
from app.storage.evidence_repository import InMemoryEvidenceRepository


def _build_stt_provider(provider_name: str) -> SpeechToTextProvider:
    if provider_name.strip().lower() == "faster_whisper":
        return FasterWhisperProvider()
    return MockSpeechToTextProvider()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="DocLens AI API",
        version=settings.app_version,
        description="Local-first synthetic clinical consultation simulator API.",
    )

    encounter_service = EncounterService(InMemoryEncounterRepository())
    evidence_repository = InMemoryEvidenceRepository()
    stt_provider = _build_stt_provider(settings.stt_provider)
    vision_service = VisionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repository,
        vision_provider=MockVisionProvider(),
        max_image_bytes=settings.max_image_bytes,
    )
    transcription_service = TranscriptionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repository,
        stt_provider=stt_provider,
        max_audio_chunk_bytes=settings.max_audio_chunk_bytes,
    )

    app.state.encounter_service = encounter_service
    app.state.vision_service = vision_service
    app.state.stt_provider = stt_provider
    app.state.transcription_service = transcription_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type"],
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

    app.include_router(health_router)
    app.include_router(providers_router)
    app.include_router(encounters_router)
    return app


app = create_app()
