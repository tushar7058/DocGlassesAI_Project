"""Mock vision provider for Milestone 2 vertical-slice testing."""

from app.providers.vision.base import VisionObservationResult

DEFAULT_VISION_LIMITATIONS = "Image description only; not a diagnosis."


class MockVisionProvider:
    """Returns a clearly labeled mock visual observation without model weights."""

    name = "mock-vision"
    model_version = "mock-v0"

    def is_ready(self) -> bool:
        return True

    def describe_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        source: str,
    ) -> VisionObservationResult:
        size_kb = max(1, round(len(image_bytes) / 1024))
        source_label = "webcam still frame" if source == "webcam_capture" else "uploaded image"
        return VisionObservationResult(
            description=(
                f"[Mock observation] Received {source_label} ({mime_type}, ~{size_kb} KB). "
                "Visible region captured for clinician review; no automated clinical "
                "interpretation performed."
            ),
            limitations=DEFAULT_VISION_LIMITATIONS,
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
