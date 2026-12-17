"""OCR provider protocol and extracted text contract."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class OCRResult:
    """Unverified OCR text extracted from an image-based document."""

    text: str
    pages: int
    provider: str
    model_version: str | None = None
    confidence: float | None = None


class OCRProvider(Protocol):
    """Interface for replaceable OCR providers."""

    name: str

    def extract_text(self, document_bytes: bytes, mime_type: str) -> OCRResult:
        """Extract text from an image-based document."""
        ...
