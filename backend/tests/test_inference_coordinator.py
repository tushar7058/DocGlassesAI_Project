"""Unit tests for InferenceCoordinator sequential scheduling and timeouts."""

import asyncio
import time

import pytest

from app.orchestration.inference_coordinator import InferenceCoordinator
from app.orchestration.suggestion_orchestrator import ProviderTimeoutError


@pytest.mark.anyio
async def test_sequential_coordinator_serializes_concurrent_calls() -> None:
    coordinator = InferenceCoordinator(sequential=True)
    events: list[tuple[str, float]] = []

    def slow_task(label: str) -> str:
        events.append((f"start:{label}", time.monotonic()))
        time.sleep(0.05)
        events.append((f"end:{label}", time.monotonic()))
        return label

    results = await asyncio.gather(
        coordinator.run_blocking(slow_task, "a", timeout_seconds=2.0),
        coordinator.run_blocking(slow_task, "b", timeout_seconds=2.0),
    )
    assert results == ["a", "b"]
    # First task must finish before second task starts when sequential=True.
    assert events[1][0].startswith("end:")
    assert events[2][0].startswith("start:")


@pytest.mark.anyio
async def test_coordinator_raises_provider_timeout_on_slow_task() -> None:
    coordinator = InferenceCoordinator(sequential=True)

    def hang() -> None:
        time.sleep(0.2)

    with pytest.raises(ProviderTimeoutError):
        await coordinator.run_blocking(hang, timeout_seconds=0.05)
