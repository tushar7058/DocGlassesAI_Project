"""Deepgram cloud speech-to-text provider adapter."""

from typing import Any

import httpx

from app.providers.stt.base import TranscriptChunkResult


def _detect_audio_content_type(audio_bytes: bytes, encoding: str) -> str:
    """Detect container MIME type from magic bytes or encoding hint."""
    if len(audio_bytes) >= 4 and audio_bytes[:4] == b"\x1a\x45\xdf\xa3":
        return "audio/webm"
    if len(audio_bytes) >= 4 and audio_bytes[:4] == b"OggS":
        return "audio/ogg"
    if len(audio_bytes) >= 12 and audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE":
        return "audio/wav"
    if len(audio_bytes) >= 8 and audio_bytes[4:8] == b"ftyp":
        return "audio/mp4"

    lowered = encoding.lower()
    if "webm" in lowered:
        return "audio/webm"
    if "ogg" in lowered:
        return "audio/ogg"
    if "mp4" in lowered or "m4a" in lowered:
        return "audio/mp4"
    if "wav" in lowered:
        return "audio/wav"
    return "audio/raw"


class DeepgramSTTProvider:
    """Speech-to-text adapter using Deepgram /v1/listen REST API."""

    name = "deepgram"

    def __init__(
        self,
        api_key: str | None,
        model: str = "nova-2",
        base_url: str = "https://api.deepgram.com/v1",
        timeout_seconds: float = 20.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = (api_key or "").strip() or None
        self.model_version = model
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    def is_ready(self) -> bool:
        """Return True when a Deepgram API key is configured."""
        return self._api_key is not None

    def transcribe_chunk(
        self,
        audio_bytes: bytes,
        sequence: int,
        sample_rate: int,
        encoding: str,
    ) -> TranscriptChunkResult:
        if not self._api_key:
            raise RuntimeError("DEEPGRAM_API_KEY is not configured.")

        content_type = _detect_audio_content_type(audio_bytes, encoding)
        params: dict[str, Any] = {
            "model": self.model_version,
            "smart_format": "true",
        }
        if content_type == "audio/raw":
            params["encoding"] = "linear16"
            params["sample_rate"] = str(sample_rate)

        with httpx.Client(
            timeout=self._timeout_seconds, transport=self._transport
        ) as client:
            resp = client.post(
                f"{self._base_url}/listen",
                params=params,
                headers={
                    "Authorization": f"Token {self._api_key}",
                    "Content-Type": content_type,
                },
                content=audio_bytes,
            )
            resp.raise_for_status()
            payload = resp.json()

        alt = (
            payload.get("results", {})
            .get("channels", [{}])[0]
            .get("alternatives", [{}])[0]
        )
        transcript = str(alt.get("transcript", "")).strip()
        start_ms = sequence * 1000
        end_ms = start_ms + 1000

        return TranscriptChunkResult(
            partial_text=transcript or f"[Deepgram chunk #{sequence}]",
            final_text=transcript or f"[Deepgram chunk #{sequence}: no speech detected]",
            start_ms=start_ms,
            end_ms=end_ms,
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
