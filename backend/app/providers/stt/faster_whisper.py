"""Optional local faster-whisper STT provider adapter."""

import importlib.util
import io

from app.providers.stt.base import TranscriptChunkResult


class FasterWhisperProvider:
    """Adapter for local faster-whisper inference when installed."""

    name = "faster-whisper"

    def __init__(self, model_size: str = "base") -> None:
        self.model_version = model_size
        self._model = None

    def is_ready(self) -> bool:
        """Check whether faster_whisper is importable without downloading weights."""
        return importlib.util.find_spec("faster_whisper") is not None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                self.model_version,
                device="cpu",
                compute_type="int8",
            )
        return self._model

    def transcribe_chunk(
        self,
        audio_bytes: bytes,
        sequence: int,
        sample_rate: int,
        encoding: str,
    ) -> TranscriptChunkResult:
        if not self.is_ready():
            raise RuntimeError(
                "faster_whisper package is not installed; switch STT_PROVIDER to mock or deepgram."
            )

        _ = (sample_rate, encoding)
        model = self._get_model()
        segments, _info = model.transcribe(io.BytesIO(audio_bytes), beam_size=1)
        text = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
        start_ms = sequence * 1000
        end_ms = start_ms + 1000
        return TranscriptChunkResult(
            partial_text=text or f"[faster-whisper chunk #{sequence}]",
            final_text=text or f"[faster-whisper chunk #{sequence}: no speech detected]",
            start_ms=start_ms,
            end_ms=end_ms,
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
