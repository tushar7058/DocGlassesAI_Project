"""Shared pytest fixtures isolating tests from local .env overrides."""

from collections.abc import Iterator

import pytest

from app.core.config import get_settings


@pytest.fixture(autouse=True)
def _isolate_auth_required(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Ensure local .env overrides do not leak into unit tests."""
    monkeypatch.setenv("AUTH_REQUIRED", "false")
    monkeypatch.setenv("MODEL_PROFILE", "mock")
    monkeypatch.setenv("STT_PROVIDER", "")
    monkeypatch.setenv("VISION_PROVIDER", "")
    monkeypatch.setenv("OCR_PROVIDER", "")
    monkeypatch.setenv("LLM_PROVIDER", "")
    monkeypatch.setenv("EMAIL_PROVIDER", "mock")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
