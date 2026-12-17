"""Mock speech-to-text provider for Milestone 3 vertical-slice testing."""

from app.providers.stt.base import TranscriptChunkResult


class MockSpeechToTextProvider:
    """Deterministic mock STT provider requiring no model weights."""

    name = "mock"
    model_version = "mock-stt-v0"

    def is_ready(self) -> bool:
        return True

    def transcribe_chunk(
        self,
        audio_bytes: bytes,
        sequence: int,
        sample_rate: int,
        encoding: str,
    ) -> TranscriptChunkResult:
        start_ms = sequence * 1000
        end_ms = start_ms + 1000
        byte_count = len(audio_bytes)
        return TranscriptChunkResult(
            partial_text=f"[Mock partial #{sequence}] ({byte_count} bytes)",
            final_text=(
                f"[Mock transcript #{sequence}] Synthetic speech segment "
                f"({sample_rate} Hz {encoding}, {byte_count} bytes)."
            ),
            start_ms=start_ms,
            end_ms=end_ms,
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
