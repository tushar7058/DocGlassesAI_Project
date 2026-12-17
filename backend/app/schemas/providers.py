"""Provider readiness schemas."""

from typing import Literal

from pydantic import BaseModel


class ProviderStatus(BaseModel):
    """Readiness state for a single AI provider category."""

    name: str
    status: Literal["ready", "unavailable"]


class ProvidersResponse(BaseModel):
    """Readiness summary for all DocLens AI provider interfaces."""

    stt: ProviderStatus
    vision: ProviderStatus
    ocr: ProviderStatus
    llm: ProviderStatus
