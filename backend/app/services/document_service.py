"""Document upload validation, PyMuPDF extraction, and OCR orchestration."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

import fitz

from app.core.media_validation import PayloadTooLargeError, validate_document_upload
from app.providers.ocr.base import OCRProvider
from app.schemas.encounter import EncounterStatus
from app.schemas.evidence import (
    EvidenceResponse,
    EvidenceSourceType,
    ReviewStatus,
)
from app.services.encounter_service import EncounterService, InvalidEncounterStateError
from app.storage.evidence_repository import InMemoryEvidenceRepository

OCR_UNVERIFIED_NOTICE = "OCR text may contain errors; verify against source document."


class DocumentService:
    """Processes synthetic PDF, JPEG, and PNG documents for active encounters."""

    def __init__(
        self,
        encounter_service: EncounterService,
        evidence_repository: InMemoryEvidenceRepository,
        ocr_provider: OCRProvider | Callable[[], OCRProvider],
        max_document_bytes: int,
        max_pdf_pages: int,
    ) -> None:
        self._encounter_service = encounter_service
        self._evidence_repository = evidence_repository
        self._ocr_provider = ocr_provider
        self._max_document_bytes = max_document_bytes
        self._max_pdf_pages = max_pdf_pages

    def _get_provider(self) -> OCRProvider:
        if callable(self._ocr_provider):
            return self._ocr_provider()
        return self._ocr_provider

    @property
    def max_document_bytes(self) -> int:
        """Maximum allowed document payload size in bytes."""
        return self._max_document_bytes

    def process_document(
        self,
        encounter_id: UUID,
        document_bytes: bytes,
        declared_content_type: str | None,
        captured_at: datetime | None = None,
    ) -> EvidenceResponse:
        """Validate encounter & document, extract text/OCR, and store unverified evidence."""
        encounter = self._encounter_service.get_encounter(encounter_id)
        if encounter.status != EncounterStatus.ACTIVE:
            raise InvalidEncounterStateError(
                encounter_id=encounter_id,
                current_status=encounter.status,
                action="upload document for",
            )

        verified_mime = validate_document_upload(
            data=document_bytes,
            declared_content_type=declared_content_type,
            max_bytes=self._max_document_bytes,
        )

        page_texts: list[dict[str, object]] = []
        if verified_mime == "application/pdf":
            with fitz.open(stream=document_bytes, filetype="pdf") as pdf_doc:
                pages = len(pdf_doc)
                if pages > self._max_pdf_pages:
                    raise PayloadTooLargeError(
                        f"PDF page count ({pages}) exceeds limit of {self._max_pdf_pages}."
                    )
                for idx, page in enumerate(pdf_doc):
                    text = page.get_text("text").strip()
                    page_texts.append({"page": idx + 1, "text": text})

            combined_text = "\n\n".join(
                f"[Page {item['page']}] {item['text']}"
                for item in page_texts
                if item["text"]
            ).strip()

            if combined_text:
                provider_name = "pymupdf"
                model_version = fitz.__version__
                confidence = None
            else:
                ocr_res = self._get_provider().extract_text(document_bytes, verified_mime)
                combined_text = ocr_res.text
                provider_name = ocr_res.provider
                model_version = ocr_res.model_version
                confidence = ocr_res.confidence
        else:
            ocr_res = self._get_provider().extract_text(document_bytes, verified_mime)
            combined_text = ocr_res.text
            pages = ocr_res.pages
            page_texts = [{"page": 1, "text": combined_text}]
            provider_name = ocr_res.provider
            model_version = ocr_res.model_version
            confidence = ocr_res.confidence

        source_asset_id = uuid4()
        evidence = EvidenceResponse(
            evidence_id=uuid4(),
            encounter_id=encounter_id,
            source_type=EvidenceSourceType.DOCUMENT_OCR,
            captured_at=captured_at or datetime.now(UTC),
            content={
                "mime_type": verified_mime,
                "text": combined_text,
                "pages": pages,
                "page_texts": page_texts,
                "review_required": True,
                "notice": OCR_UNVERIFIED_NOTICE,
            },
            provider=provider_name,
            model_version=model_version,
            confidence=confidence,
            source_asset_id=source_asset_id,
            review_status=ReviewStatus.UNREVIEWED,
        )
        return self._evidence_repository.add(evidence)
