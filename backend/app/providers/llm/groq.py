"""Groq cloud language model provider adapter (OpenAI-compatible API)."""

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


class GroqLanguageModelProvider:
    """LanguageModelProvider using Groq OpenAI-compatible chat completions API."""

    name = "groq"

    def __init__(
        self,
        api_key: str | None,
        model: str = "llama-3.3-70b-versatile",
        base_url: str = "https://api.groq.com/openai/v1",
        timeout_seconds: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = (api_key or "").strip() or None
        self.model_version = model
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    def is_ready(self) -> bool:
        """Return True when GROQ_API_KEY is configured."""
        return self._api_key is not None

    def _call_groq(self, system_prompt: str, user_prompt: str) -> str:
        if not self._api_key:
            raise RuntimeError("GROQ_API_KEY is not configured.")

        payload = {
            "model": self.model_version,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(
            timeout=self._timeout_seconds, transport=self._transport
        ) as client:
            resp = client.post(
                f"{self._base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        return (
            str(data.get("choices", [{}])[0].get("message", {}).get("content", ""))
            .strip()
        )

    def _repair_json(self, broken_text: str) -> str:
        return self._call_groq(
            "Return ONLY valid JSON matching the requested schema.",
            broken_text,
        )

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        if not snapshot.has_sufficient_context:
            return None
        raw = self._call_groq(
            SUGGESTION_SYSTEM_PROMPT,
            build_suggestion_user_prompt(snapshot),
        )
        return parse_suggestion_draft(raw, self.name, self._repair_json)

    def compose_note(self, snapshot: ContextSnapshot) -> NoteDraft:
        raw = self._call_groq(
            NOTE_SYSTEM_PROMPT,
            build_suggestion_user_prompt(snapshot),
        )
        return parse_note_draft(raw, self.name, self._repair_json)
