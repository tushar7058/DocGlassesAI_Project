"""ElevenLabs cloud speech-to-text provider adapter."""

import httpx

from app.providers.stt.base import TranscriptChunkResult
from app.providers.stt.deepgram import _detect_audio_content_type


class ElevenLabsSTTProvider:
    """Speech-to-text adapter using ElevenLabs /v1/speech-to-text REST API."""

    name = "elevenlabs"

    def __init__(
        self,
        api_key: str | None,
        model: str = "scribe_v1",
        base_url: str = "https://api.elevenlabs.io/v1",
        timeout_seconds: float = 20.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = (api_key or "").strip() or None
        self.model_version = model
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    def is_ready(self) -> bool:
        """Return True when ELEVENLABS_API_KEY is configured."""
        return self._api_key is not None

    def transcribe_chunk(
        self,
        audio_bytes: bytes,
        sequence: int,
        sample_rate: int,
        encoding: str,
    ) -> TranscriptChunkResult:
        if not self._api_key:
            raise RuntimeError("ELEVENLABS_API_KEY is not configured.")

        _ = sample_rate
        content_type = _detect_audio_content_type(audio_bytes, encoding)
        ext = "webm" if "webm" in content_type else "ogg" if "ogg" in content_type else "wav"

        with httpx.Client(
            timeout=self._timeout_seconds, transport=self._transport
        ) as client:
            resp = client.post(
                f"{self._base_url}/speech-to-text",
                headers={"xi-api-key": self._api_key},
                data={"model_id": self.model_version},
                files={"file": (f"chunk.{ext}", audio_bytes, content_type)},
            )
            resp.raise_for_status()
            payload = resp.json()

        transcript = str(payload.get("text", "")).strip()
        start_ms = sequence * 1000
        end_ms = start_ms + 1000

        return TranscriptChunkResult(
            partial_text=transcript or f"[ElevenLabs chunk #{sequence}]",
            final_text=transcript
            or f"[ElevenLabs chunk #{sequence}: no speech detected]",
            start_ms=start_ms,
            end_ms=end_ms,
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
