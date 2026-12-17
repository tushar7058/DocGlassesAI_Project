"""Sequential and bounded-concurrency inference coordinator."""

import asyncio
from collections.abc import Callable
from typing import TypeVar

from app.orchestration.suggestion_orchestrator import ProviderTimeoutError

T = TypeVar("T")


class InferenceCoordinator:
    """Coordinates provider calls with optional sequential locking and timeouts."""

    def __init__(self, sequential: bool = True) -> None:
        self._sequential = sequential
        self._lock = asyncio.Lock()

    @property
    def sequential(self) -> bool:
        """Return whether inference calls are serialized."""
        return self._sequential

    async def run_blocking(
        self,
        fn: Callable[..., T],
        *args: object,
        timeout_seconds: float,
    ) -> T:
        """Run a blocking provider call in a thread with timeout and optional lock."""
        if self._sequential:
            async with self._lock:
                return await self._execute(fn, *args, timeout_seconds=timeout_seconds)
        return await self._execute(fn, *args, timeout_seconds=timeout_seconds)

    async def _execute(
        self,
        fn: Callable[..., T],
        *args: object,
        timeout_seconds: float,
    ) -> T:
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(fn, *args),
                timeout=timeout_seconds,
            )
        except TimeoutError as exc:
            raise ProviderTimeoutError(
                f"Inference timed out after {timeout_seconds:.1f}s."
            ) from exc
