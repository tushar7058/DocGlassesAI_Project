"""Local Tesseract OCR provider adapter."""

import importlib.util
import io
import shutil

from app.providers.ocr.base import OCRResult


class TesseractOCRProvider:
    """Local OCRProvider using pytesseract and the system tesseract binary."""

    name = "tesseract"
    model_version = "local"

    def is_ready(self) -> bool:
        """Return True if pytesseract, Pillow, and tesseract binary are available."""
        return (
            importlib.util.find_spec("pytesseract") is not None
            and importlib.util.find_spec("PIL") is not None
            and shutil.which("tesseract") is not None
        )

    def extract_text(self, document_bytes: bytes, mime_type: str) -> OCRResult:
        if not self.is_ready():
            raise RuntimeError(
                "Tesseract OCR is unavailable; switch OCR_PROVIDER to mock or gemini."
            )
        _ = mime_type
        import pytesseract
        from PIL import Image

        with Image.open(io.BytesIO(document_bytes)) as img:
            text = pytesseract.image_to_string(img).strip()

        return OCRResult(
            text=text or "[Tesseract OCR] No text detected.",
            pages=1,
            provider=self.name,
            model_version=self.model_version,
            confidence=None,
        )
