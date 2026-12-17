"""Optional local faster-whisper STT provider adapter."""

import importlib.util

from app.providers.stt.base import TranscriptChunkResult


class FasterWhisperProvider:
    """Adapter for local faster-whisper inference when installed."""

    name = "faster-whisper"
    model_version = "base"

    def __init__(self, model_size: str = "base") -> None:
        self.model_version = model_size
        self._model = None

    def is_ready(self) -> bool:
        """Check whether faster_whisper is importable without downloading weights."""
        return importlib.util.find_spec("faster_whisper") is not None

    def transcribe_chunk(
        self,
        audio_bytes: bytes,
        sequence: int,
        sample_rate: int,
        encoding: str,
    ) -> TranscriptChunkResult:
        if not self.is_ready():
            raise RuntimeError(
                "faster_whisper package is not installed; use STT_PROVIDER=mock."
            )
        raise RuntimeError(
            "FasterWhisperProvider requires Milestone 7 model configuration."
        )
