"""Debounced, evidence-validated suggestion orchestration."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.providers.llm.base import LanguageModelProvider
from app.schemas.encounter import EncounterStatus
from app.schemas.suggestion import SuggestionResponse
from app.services.context_manager import ContextManager
from app.services.encounter_service import EncounterService, InvalidEncounterStateError
from app.storage.suggestion_repository import InMemorySuggestionRepository


class InvalidModelOutputError(Exception):
    """Raised when a model response fails schema or evidence-ID validation."""


class ProviderTimeoutError(Exception):
    """Raised when a model provider exceeds its configured timeout."""


class SuggestionOrchestrator:
    """Coordinates debounced, bounded-concurrency suggestion generation."""

    def __init__(
        self,
        encounter_service: EncounterService,
        context_manager: ContextManager,
        suggestion_repository: InMemorySuggestionRepository,
        llm_provider: LanguageModelProvider | Callable[[], LanguageModelProvider],
        debounce_seconds: float = 0.5,
        timeout_seconds: float = 10.0,
    ) -> None:
        self._encounter_service = encounter_service
        self._context_manager = context_manager
        self._suggestion_repository = suggestion_repository
        self._llm_provider = llm_provider
        self._debounce_seconds = debounce_seconds
        self._timeout_seconds = timeout_seconds
        self._semaphore = asyncio.Semaphore(1)
        self._pending_tasks: dict[UUID, asyncio.Task[None]] = {}

    def _get_provider(self) -> LanguageModelProvider:
        if callable(self._llm_provider):
            return self._llm_provider()
        return self._llm_provider

    def list_suggestions(self, encounter_id: UUID) -> list[SuggestionResponse]:
        """Return stored suggestions for an existing encounter."""
        self._encounter_service.get_encounter(encounter_id)
        return self._suggestion_repository.list_for_encounter(encounter_id)

    async def generate_suggestion(
        self, encounter_id: UUID
    ) -> SuggestionResponse | None:
        """Generate and validate a follow-up question for an active encounter."""
        encounter = self._encounter_service.get_encounter(encounter_id)
        if encounter.status != EncounterStatus.ACTIVE:
            raise InvalidEncounterStateError(
                encounter_id=encounter_id,
                current_status=encounter.status,
                action="generate suggestion for",
            )

        snapshot = self._context_manager.build_snapshot(encounter_id)
        if not snapshot.has_sufficient_context:
            return None

        async with self._semaphore:
            try:
                draft = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._get_provider().generate_follow_up_question, snapshot
                    ),
                    timeout=self._timeout_seconds,
                )
            except TimeoutError as exc:
                raise ProviderTimeoutError(
                    "Suggestion generation timed out."
                ) from exc

        if draft is None:
            return None

        if draft.kind != "follow_up_question" or not draft.text.strip():
            raise InvalidModelOutputError(
                "Model output must be a non-empty follow_up_question."
            )

        valid_ids = set(snapshot.active_evidence_ids)
        if not draft.evidence_ids or not set(draft.evidence_ids).issubset(valid_ids):
            raise InvalidModelOutputError(
                "Model output referenced unknown or missing evidence IDs."
            )

        # Re-verify encounter is still active before storing late results.
        current_encounter = self._encounter_service.get_encounter(encounter_id)
        if current_encounter.status != EncounterStatus.ACTIVE:
            return None

        suggestion = SuggestionResponse(
            suggestion_id=uuid4(),
            encounter_id=encounter_id,
            text=draft.text.strip(),
            evidence_ids=list(dict.fromkeys(draft.evidence_ids)),
            created_at=datetime.now(UTC),
            provider=draft.provider,
        )
        return self._suggestion_repository.add(suggestion)

    def schedule_debounced_suggestion(
        self,
        encounter_id: UUID,
        on_created: Callable[[SuggestionResponse], Awaitable[None]],
    ) -> None:
        """Schedule debounced suggestion generation, cancelling any prior pending task."""
        existing = self._pending_tasks.get(encounter_id)
        if existing is not None and not existing.done():
            existing.cancel()

        async def _runner() -> None:
            try:
                await asyncio.sleep(self._debounce_seconds)
                suggestion = await self.generate_suggestion(encounter_id)
                if suggestion is not None:
                    await on_created(suggestion)
            except asyncio.CancelledError:
                return
            except (
                InvalidEncounterStateError,
                InvalidModelOutputError,
                ProviderTimeoutError,
            ):
                return

        self._pending_tasks[encounter_id] = asyncio.create_task(_runner())
