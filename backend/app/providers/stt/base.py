"""Speech-to-text provider protocol and output contract."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class TranscriptChunkResult:
    """Result returned by a SpeechToTextProvider for an audio chunk."""

    partial_text: str
    final_text: str
    start_ms: int
    end_ms: int
    provider: str
    model_version: str | None = None
    confidence: float | None = None


class SpeechToTextProvider(Protocol):
    """Interface for replaceable speech-to-text providers."""

    name: str

    def is_ready(self) -> bool:
        """Return True if the provider is ready for inference."""
        ...

    def transcribe_chunk(
        self,
        audio_bytes: bytes,
        sequence: int,
        sample_rate: int,
        encoding: str,
    ) -> TranscriptChunkResult:
        """Transcribe a single bounded audio chunk."""
        ...
