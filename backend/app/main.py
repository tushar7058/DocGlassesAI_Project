"""FastAPI application entrypoint for DocLens AI."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.encounters import router as encounters_router
from app.api.health import router as health_router
from app.core.config import get_settings
from app.schemas.error import ErrorDetail, ErrorResponse
from app.services.encounter_service import (
    EncounterNotFoundError,
    EncounterService,
    InvalidEncounterStateError,
)
from app.storage.encounter_repository import InMemoryEncounterRepository


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="DocLens AI API",
        version=settings.app_version,
        description="Local-first synthetic clinical consultation simulator API.",
    )

    app.state.encounter_service = EncounterService(InMemoryEncounterRepository())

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

    app.include_router(health_router)
    app.include_router(encounters_router)
    return app


app = create_app()
