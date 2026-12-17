"""Google Gemini cloud vision provider adapter."""

import base64

import httpx

from app.providers.vision.base import VisionObservationResult

_VISION_SYSTEM_PROMPT = (
    "Describe only visible features in this synthetic image in 1-2 neutral sentences. "
    "Do not diagnose any medical condition, do not recommend treatment, and do not "
    "infer identity, age, or ethnicity."
)


class GeminiVisionProvider:
    """VisionProvider using Google Gemini generateContent REST API."""

    name = "gemini-vision"

    def __init__(
        self,
        api_key: str | None,
        model: str = "gemini-2.5-flash",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: float = 20.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = (api_key or "").strip() or None
        self.model_version = model
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    def is_ready(self) -> bool:
        """Return True when GOOGLE_API_KEY is configured."""
        return self._api_key is not None

    def describe_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        source: str,
    ) -> VisionObservationResult:
        if not self._api_key:
            raise RuntimeError("GOOGLE_API_KEY is not configured.")

        _ = source
        encoded = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "systemInstruction": {"parts": [{"text": _VISION_SYSTEM_PROMPT}]},
            "contents": [
                {
                    "parts": [
                        {"text": "Describe visible features only."},
                        {"inlineData": {"mimeType": mime_type, "data": encoded}},
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 200},
        }

        with httpx.Client(
            timeout=self._timeout_seconds, transport=self._transport
        ) as client:
            resp = client.post(
                f"{self._base_url}/models/{self.model_version}:generateContent",
                headers={"x-goog-api-key": self._api_key},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        parts = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])
        )
        description = str(parts[0].get("text", "")).strip()
        if not description:
            raise RuntimeError("Gemini vision returned empty description.")

        return VisionObservationResult(
            description=description,
            limitations="Image description only; not a diagnosis.",
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
