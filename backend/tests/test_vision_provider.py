"""Unit tests for media validation, MockVisionProvider, and VisionService."""

import pytest

from app.core.media_validation import (
    InvalidMediaTypeError,
    PayloadTooLargeError,
    validate_image_upload,
)
from app.providers.vision.mock import MockVisionProvider
from app.schemas.encounter import EncounterCreateRequest
from app.schemas.evidence import EvidenceSourceType, ImageCaptureSource
from app.services.encounter_service import EncounterService, InvalidEncounterStateError
from app.services.vision_service import VisionService
from app.storage.encounter_repository import InMemoryEncounterRepository
from app.storage.evidence_repository import InMemoryEvidenceRepository

JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBPVP8 "


def test_validate_image_upload_accepts_valid_signatures() -> None:
    assert validate_image_upload(JPEG_BYTES, "image/jpeg", 1024) == "image/jpeg"
    assert validate_image_upload(JPEG_BYTES, "image/jpg", 1024) == "image/jpeg"
    assert validate_image_upload(PNG_BYTES, "image/png", 1024) == "image/png"
    assert validate_image_upload(WEBP_BYTES, "image/webp", 1024) == "image/webp"


def test_validate_image_upload_rejects_spoofed_or_unsupported_types() -> None:
    with pytest.raises(InvalidMediaTypeError):
        validate_image_upload(b"not-an-image", "image/jpeg", 1024)

    with pytest.raises(InvalidMediaTypeError):
        validate_image_upload(PNG_BYTES, "image/jpeg", 1024)

    with pytest.raises(InvalidMediaTypeError):
        validate_image_upload(JPEG_BYTES, "application/pdf", 1024)

    with pytest.raises(InvalidMediaTypeError):
        validate_image_upload(b"", "image/jpeg", 1024)


def test_validate_image_upload_rejects_oversized_payload() -> None:
    with pytest.raises(PayloadTooLargeError):
        validate_image_upload(JPEG_BYTES, "image/jpeg", max_bytes=5)


def test_mock_vision_provider_returns_non_diagnostic_labeled_observation() -> None:
    provider = MockVisionProvider()
    result = provider.describe_image(JPEG_BYTES, "image/jpeg", "webcam_capture")

    assert result.provider == "mock-vision"
    assert result.confidence is None
    assert "not a diagnosis" in result.limitations.lower()
    assert "[Mock observation]" in result.description


def test_vision_service_stores_source_linked_evidence_for_active_encounter() -> None:
    encounter_service = EncounterService(InMemoryEncounterRepository())
    evidence_repo = InMemoryEvidenceRepository()
    vision_service = VisionService(
        encounter_service=encounter_service,
        evidence_repository=evidence_repo,
        vision_provider=MockVisionProvider(),
        max_image_bytes=1024 * 1024,
    )

    encounter = encounter_service.create_encounter(EncounterCreateRequest())
    with pytest.raises(InvalidEncounterStateError):
        vision_service.process_image(
            encounter.encounter_id,
            JPEG_BYTES,
            "image/jpeg",
            ImageCaptureSource.WEBCAM_CAPTURE,
        )

    encounter_service.start_encounter(encounter.encounter_id)
    evidence = vision_service.process_image(
        encounter.encounter_id,
        JPEG_BYTES,
        "image/jpeg",
        ImageCaptureSource.WEBCAM_CAPTURE,
    )

    assert evidence.encounter_id == encounter.encounter_id
    assert evidence.source_type == EvidenceSourceType.IMAGE
    assert evidence.source_asset_id is not None
    assert evidence.confidence is None
    assert evidence.content["limitations"] == "Image description only; not a diagnosis."

    items = vision_service.list_encounter_evidence(encounter.encounter_id)
    assert len(items) == 1
    assert items[0].evidence_id == evidence.evidence_id
