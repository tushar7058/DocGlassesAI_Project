"""Local Ollama language model provider adapter."""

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


class OllamaLanguageModelProvider:
    """LanguageModelProvider calling a local Ollama /api/chat endpoint."""

    name = "ollama"

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "qwen2.5:1.5b",
        timeout_seconds: float = 15.0,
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

    def _call_ollama(self, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": self.model_version,
            "format": "json",
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(
            timeout=self._timeout_seconds, transport=self._transport
        ) as client:
            resp = client.post(f"{self._base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()

        return str(data.get("message", {}).get("content", "")).strip()

    def _repair_json(self, broken_text: str) -> str:
        return self._call_ollama(
            "Return ONLY valid JSON matching the requested schema.",
            broken_text,
        )

    def generate_follow_up_question(
        self, snapshot: ContextSnapshot
    ) -> SuggestionDraft | None:
        if not snapshot.has_sufficient_context:
            return None
        raw = self._call_ollama(
            SUGGESTION_SYSTEM_PROMPT,
            build_suggestion_user_prompt(snapshot),
        )
        return parse_suggestion_draft(raw, self.name, self._repair_json)

    def compose_note(self, snapshot: ContextSnapshot) -> NoteDraft:
        raw = self._call_ollama(
            NOTE_SYSTEM_PROMPT,
            build_suggestion_user_prompt(snapshot),
        )
        return parse_note_draft(raw, self.name, self._repair_json)
