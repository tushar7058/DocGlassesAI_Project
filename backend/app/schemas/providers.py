"""Provider readiness and runtime switching schemas."""

from typing import Literal

from pydantic import BaseModel


class ProviderStatus(BaseModel):
    """Readiness state for a single AI provider category."""

    name: str
    mode: Literal["mock", "local", "cloud"] = "mock"
    status: Literal["ready", "unavailable"]


class ProvidersResponse(BaseModel):
    """Readiness summary for all DocLens AI provider interfaces."""

    profile: Literal["mock", "local", "cloud", "mixed"] = "mock"
    sequential_inference: bool = True
    stt: ProviderStatus
    vision: ProviderStatus
    ocr: ProviderStatus
    llm: ProviderStatus


class ProvidersPatchRequest(BaseModel):
    """Runtime provider switching payload."""

    profile: Literal["mock", "local", "cloud"] | None = None
    stt: Literal["mock", "faster_whisper", "deepgram", "elevenlabs"] | None = None
    vision: Literal["mock", "ollama", "gemini"] | None = None
    ocr: Literal["mock", "tesseract", "gemini"] | None = None
    llm: Literal["mock", "ollama", "gemini", "groq"] | None = None
