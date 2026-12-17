"""Mock OCR provider for Milestone 5."""

from app.providers.ocr.base import OCRResult


class MockOCRProvider:
    """Returns clearly labeled mock OCR output for image-based documents."""

    name = "mock-ocr"
    model_version = "mock-ocr-v0"

    def is_ready(self) -> bool:
        return True

    def extract_text(self, document_bytes: bytes, mime_type: str) -> OCRResult:
        size_kb = max(1, round(len(document_bytes) / 1024))
        return OCRResult(
            text=(
                f"[Mock OCR] Extracted text placeholder from {mime_type} "
                f"document (~{size_kb} KB). Verify values against source document."
            ),
            pages=1,
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
