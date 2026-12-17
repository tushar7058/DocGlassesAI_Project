"""Ordered fallback provider wrappers preventing single-provider failures."""

from collections.abc import Callable, Sequence
from typing import Protocol, TypeVar

import httpx

from app.orchestration.suggestion_orchestrator import InvalidModelOutputError
from app.providers.llm.base import LanguageModelProvider, NoteDraft, SuggestionDraft
from app.providers.ocr.base import OCRProvider, OCRResult
from app.providers.stt.base import SpeechToTextProvider, TranscriptChunkResult
from app.providers.vision.base import VisionObservationResult, VisionProvider
from app.schemas.context import ContextSnapshot


class _ReadyProvider(Protocol):
    name: str

    def is_ready(self) -> bool: ...


P = TypeVar("P", bound=_ReadyProvider)
R = TypeVar("R")


def _execute_with_fallback(
    providers: Sequence[P],
    invoke: Callable[[P], R],
) -> R:
    """Try each ready provider in order; raise the last error if all fail."""
    last_error: Exception | None = None
    for provider in providers:
        if not provider.is_ready():
            continue
        try:
            return invoke(provider)
        except (
            httpx.HTTPError,
            RuntimeError,
            TimeoutError,
            InvalidModelOutputError,
        ) as exc:
            last_error = exc
            continue

    if last_error is not None:
        raise last_error
    raise RuntimeError("No ready provider available in configured fallback chain.")


class FallbackSTTProvider:
    """SpeechToTextProvider delegating across an ordered provider chain."""

    def __init__(self, providers: Sequence[SpeechToTextProvider]) -> None:
        self._providers = list(providers)

    @property
    def name(self) -> str:
        return self._providers[0].name if self._providers else "none"

    def is_ready(self) -> bool:
        return any(p.is_ready() for p in self._providers)

    def transcribe_chunk(
        self,
        audio_bytes: bytes,
        sequence: int,
        sample_rate: int,
        encoding: str,
    ) -> TranscriptChunkResult:
        return _execute_with_fallback(
            self._providers,
            lambda p: p.transcribe_chunk(audio_bytes, sequence, sample_rate, encoding),
        )


class FallbackVisionProvider:
    """VisionProvider delegating across an ordered provider chain."""

    def __init__(self, providers: Sequence[VisionProvider]) -> None:
        self._providers = list(providers)

    @property
    def name(self) -> str:
        return self._providers[0].name if self._providers else "none"

    def is_ready(self) -> bool:
        return any(p.is_ready() for p in self._providers)

    def describe_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        source: str,
    ) -> VisionObservationResult:
        return _execute_with_fallback(
            self._providers,
            lambda p: p.describe_image(image_bytes, mime_type, source),
        )


class FallbackOCRProvider:
    """OCRProvider delegating across an ordered provider chain."""

    def __init__(self, providers: Sequence[OCRProvider]) -> None:
        self._providers = list(providers)

    @property
    def name(self) -> str:
        return self._providers[0].name if self._providers else "none"

    def is_ready(self) -> bool:
        return any(p.is_ready() for p in self._providers)

    def extract_text(self, document_bytes: bytes, mime_type: str) -> OCRResult:
        return _execute_with_fallback(
            self._providers,
            lambda p: p.extract_text(document_bytes, mime_type),
        )


class FallbackLLMProvider:
    """LanguageModelProvider delegating across an ordered provider chain."""

    def __init__(self, providers: Sequence[LanguageModelProvider]) -> None:
        self._providers = list(providers)

    @property
    def name(self) -> str:
        return self._providers[0].name if self._providers else "none"

    def is_ready(self) -> bool:
        return any(p.is_ready() for p in self._providers)

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        return _execute_with_fallback(
            self._providers,
            lambda p: p.generate_follow_up_question(snapshot),
        )

    def compose_note(self, snapshot: ContextSnapshot) -> NoteDraft:
        return _execute_with_fallback(
            self._providers,
            lambda p: p.compose_note(snapshot),
        )
