"""Pytest fixtures isolating tests from local .env provider overrides."""

import pytest

from app.core.config import get_settings


@pytest.fixture(autouse=True)
def isolate_test_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Force deterministic mock providers during automated tests."""
    monkeypatch.setenv("MODEL_PROFILE", "mock")
    for var in (
        "STT_PROVIDER",
        "VISION_PROVIDER",
        "OCR_PROVIDER",
        "LLM_PROVIDER",
        "GOOGLE_API_KEY",
        "GEMINI_API_KEY",
        "DEEPGRAM_API_KEY",
    ):
        monkeypatch.setenv(var, "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
