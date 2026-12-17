"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ModelProfile = Literal["mock", "local", "cloud"]

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_REPO_ROOT_DIR = _BACKEND_DIR.parent
_ENV_FILES = (str(_REPO_ROOT_DIR / ".env"), str(_BACKEND_DIR / ".env"))


class Settings(BaseSettings):
    """Runtime settings for the DocLens AI backend."""

    app_name: str = "doclens-api"
    app_version: str = "0.1.0"
    app_env: str = "development"
    log_level: str = "INFO"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_image_bytes: int = 5 * 1024 * 1024
    max_document_bytes: int = 10 * 1024 * 1024
    max_pdf_pages: int = 10
    max_audio_chunk_bytes: int = 512 * 1024

    # Provider switching: profile sets defaults; per-modality values override if set.
    model_profile: ModelProfile = "mock"
    stt_provider: str | None = None
    vision_provider: str | None = None
    ocr_provider: str | None = None
    llm_provider: str | None = None

    # Comma-separated fallback chains per modality (e.g. "elevenlabs,faster_whisper,mock")
    stt_fallback_providers: str = ""
    vision_fallback_providers: str = ""
    ocr_fallback_providers: str = ""
    llm_fallback_providers: str = ""

    # Local model settings (Ollama / faster-whisper / Tesseract)
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_vision_model: str = "qwen2.5vl:3b"
    ollama_llm_model: str = "qwen2.5:1.5b"
    faster_whisper_model: str = "base"

    # Cloud model settings (Deepgram STT + Google Gemini Vision/OCR/LLM)
    google_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    )
    gemini_model: str = "gemini-2.5-flash"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    deepgram_api_key: str | None = None
    deepgram_model: str = "nova-2"
    deepgram_base_url: str = "https://api.deepgram.com/v1"
    elevenlabs_api_key: str | None = None
    elevenlabs_stt_model: str = "scribe_v1"
    elevenlabs_base_url: str = "https://api.elevenlabs.io/v1"
    groq_api_key: str | None = None
    groq_llm_model: str = "llama-3.3-70b-versatile"
    groq_base_url: str = "https://api.groq.com/openai/v1"

    # Orchestration & resource limits
    sequential_inference: bool = True
    suggestion_debounce_seconds: float = 0.5
    llm_timeout_seconds: float = 30.0
    vision_timeout_seconds: float = 30.0
    stt_timeout_seconds: float = 20.0

    # Doctor Google Sign-In & session settings
    google_client_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("GOOGLE_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_ID"),
    )
    auth_secret_key: str = "dev-insecure-change-me-in-production"
    auth_required: bool = False
    session_ttl_seconds: int = 86400

    # Google Gmail report delivery settings (mock | gmail_smtp | gmail_oauth)
    email_provider: Literal["mock", "gmail_smtp", "gmail_oauth"] = "mock"
    gmail_smtp_user: str | None = None
    gmail_smtp_app_password: str | None = None
    gmail_from_name: str = "DocLens AI"
    google_oauth_client_id: str | None = None
    google_oauth_client_secret: str | None = None
    google_oauth_token_file: str = "token.json"
    google_oauth_refresh_token: str | None = None
    owner_email: str | None = None

    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return non-empty CORS origins parsed from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
