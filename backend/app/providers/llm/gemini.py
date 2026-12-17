"""Google Gemini cloud language model provider adapter."""

import httpx

from app.providers.llm.base import NoteDraft, SuggestionDraft
from app.providers.llm.json_utils import (
    NOTE_SYSTEM_PROMPT,
    SUGGESTION_SYSTEM_PROMPT,
    build_suggestion_user_prompt,
    parse_note_draft,
    parse_suggestion_draft,
)
from app.schemas.context import ContextSnapshot


class GeminiLanguageModelProvider:
    """LanguageModelProvider using Google Gemini generateContent JSON mode."""

    name = "gemini"

    def __init__(
        self,
        api_key: str | None,
        model: str = "gemini-2.5-flash",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: float = 15.0,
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

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        if not self._api_key:
            raise RuntimeError("GOOGLE_API_KEY is not configured.")

        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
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
        return str(parts[0].get("text", "")).strip()

    def _repair_json(self, broken_text: str) -> str:
        return self._call_gemini(
            "Fix the following into valid JSON matching the requested schema only.",
            broken_text,
        )

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        if not snapshot.has_sufficient_context:
            return None
        raw = self._call_gemini(
            SUGGESTION_SYSTEM_PROMPT,
            build_suggestion_user_prompt(snapshot),
        )
        return parse_suggestion_draft(raw, self.name, self._repair_json)

    def compose_note(self, snapshot: ContextSnapshot) -> NoteDraft:
        raw = self._call_gemini(
            NOTE_SYSTEM_PROMPT,
            build_suggestion_user_prompt(snapshot),
        )
        return parse_note_draft(raw, self.name, self._repair_json)
