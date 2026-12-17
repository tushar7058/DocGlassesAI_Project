"""Provider readiness router."""

from fastapi import APIRouter, Request

from app.schemas.providers import ProvidersResponse, ProviderStatus

router = APIRouter(prefix="/api/v1", tags=["providers"])


@router.get("/providers", response_model=ProvidersResponse)
def get_providers(request: Request) -> ProvidersResponse:
    """Return provider readiness without exposing secrets or local paths."""
    stt_provider = request.app.state.stt_provider
    stt_status = "ready" if stt_provider.is_ready() else "unavailable"

    return ProvidersResponse(
        stt=ProviderStatus(name=stt_provider.name, status=stt_status),
        vision=ProviderStatus(name="mock-vision", status="ready"),
        ocr=ProviderStatus(name="mock", status="ready"),
        llm=ProviderStatus(name="mock", status="ready"),
    )
