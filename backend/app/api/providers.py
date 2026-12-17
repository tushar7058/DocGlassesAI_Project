"""Provider readiness and runtime switching router."""

from fastapi import APIRouter, Request

from app.providers.registry import ProviderRegistry
from app.schemas.providers import ProvidersPatchRequest, ProvidersResponse

router = APIRouter(prefix="/api/v1", tags=["providers"])


@router.get("/providers", response_model=ProvidersResponse)
def get_providers(request: Request) -> ProvidersResponse:
    """Return provider readiness without exposing secrets or local paths."""
    registry: ProviderRegistry = request.app.state.provider_registry
    return ProvidersResponse.model_validate(registry.status_snapshot())


@router.patch("/providers", response_model=ProvidersResponse)
def update_providers(
    payload: ProvidersPatchRequest,
    request: Request,
) -> ProvidersResponse:
    """Switch active provider profile or individual modality providers at runtime."""
    registry: ProviderRegistry = request.app.state.provider_registry
    registry.configure(
        profile=payload.profile,
        stt=payload.stt,
        vision=payload.vision,
        ocr=payload.ocr,
        llm=payload.llm,
    )
    return ProvidersResponse.model_validate(registry.status_snapshot())
