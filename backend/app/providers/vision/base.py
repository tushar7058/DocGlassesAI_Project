"""Vision provider protocol and structured output contract."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class VisionObservationResult:
    """Neutral, non-diagnostic visual observation returned by a VisionProvider."""

    description: str
    limitations: str
    provider: str
    model_version: str | None
    confidence: float | None = None


class VisionProvider(Protocol):
    """Interface for replaceable image observation providers."""

    name: str

    def describe_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        source: str,
    ) -> VisionObservationResult:
        """Return a neutral visual description for the given image bytes."""
        ...
