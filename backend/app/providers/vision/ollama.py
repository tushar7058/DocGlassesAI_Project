"""Local Ollama vision-language model provider adapter."""

import base64

import httpx

from app.providers.vision.base import VisionObservationResult

_VISION_PROMPT = (
    "Describe only visible features in this synthetic image in 1-2 neutral sentences. "
    "Do not diagnose, do not recommend treatment, and do not infer identity, age, or ethnicity."
)


class OllamaVisionProvider:
    """VisionProvider calling a local Ollama /api/generate endpoint."""

    name = "ollama-vision"

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "qwen2.5vl:3b",
        timeout_seconds: float = 20.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.model_version = model
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    def is_ready(self) -> bool:
        """Check whether the local Ollama daemon responds on /api/tags."""
        try:
            with httpx.Client(timeout=2.0, transport=self._transport) as client:
                resp = client.get(f"{self._base_url}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False

    def describe_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        source: str,
    ) -> VisionObservationResult:
        _ = (mime_type, source)
        encoded = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "model": self.model_version,
            "prompt": _VISION_PROMPT,
            "images": [encoded],
            "stream": False,
        }

        with httpx.Client(
            timeout=self._timeout_seconds, transport=self._transport
        ) as client:
            resp = client.post(f"{self._base_url}/api/generate", json=payload)
            resp.raise_for_status()
            data = resp.json()

        description = str(data.get("response", "")).strip()
        if not description:
            raise RuntimeError("Ollama vision returned empty description.")

        return VisionObservationResult(
            description=description,
            limitations="Image description only; not a diagnosis.",
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
