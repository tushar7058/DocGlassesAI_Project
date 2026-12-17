"""Image upload validation and vision observation orchestration."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.media_validation import validate_image_upload
from app.providers.vision.base import VisionProvider
from app.schemas.encounter import EncounterStatus
from app.schemas.evidence import (
    EvidenceResponse,
    EvidenceSourceType,
    ImageCaptureSource,
    ReviewStatus,
)
from app.services.encounter_service import EncounterService, InvalidEncounterStateError
from app.storage.evidence_repository import InMemoryEvidenceRepository


class VisionService:
    """Processes validated still images for active encounters via a VisionProvider."""

    def __init__(
        self,
        encounter_service: EncounterService,
        evidence_repository: InMemoryEvidenceRepository,
        vision_provider: VisionProvider | Callable[[], VisionProvider],
        max_image_bytes: int,
    ) -> None:
        self._encounter_service = encounter_service
        self._evidence_repository = evidence_repository
        self._vision_provider = vision_provider
        self._max_image_bytes = max_image_bytes

    def _get_provider(self) -> VisionProvider:
        if callable(self._vision_provider):
            return self._vision_provider()
        return self._vision_provider

    @property
    def max_image_bytes(self) -> int:
        """Maximum allowed image payload size in bytes."""
        return self._max_image_bytes

    def process_image(
        self,
        encounter_id: UUID,
        image_bytes: bytes,
        declared_content_type: str | None,
        source: ImageCaptureSource,
        captured_at: datetime | None = None,
    ) -> EvidenceResponse:
        """Validate encounter state and image payload, run vision provider, and store evidence."""
        encounter = self._encounter_service.get_encounter(encounter_id)
        if encounter.status != EncounterStatus.ACTIVE:
            raise InvalidEncounterStateError(
                encounter_id=encounter_id,
                current_status=encounter.status,
                action="upload image for",
            )

        verified_mime = validate_image_upload(
            data=image_bytes,
            declared_content_type=declared_content_type,
            max_bytes=self._max_image_bytes,
        )

        observation = self._get_provider().describe_image(
            image_bytes=image_bytes,
            mime_type=verified_mime,
            source=source.value,
        )

        source_asset_id = uuid4()
        evidence = EvidenceResponse(
            evidence_id=uuid4(),
            encounter_id=encounter_id,
            source_type=EvidenceSourceType.IMAGE,
            captured_at=captured_at or datetime.now(UTC),
            content={
                "source": source.value,
                "mime_type": verified_mime,
                "description": observation.description,
                "limitations": observation.limitations,
            },
            provider=observation.provider,
            model_version=observation.model_version,
            confidence=observation.confidence,
            source_asset_id=source_asset_id,
            review_status=ReviewStatus.UNREVIEWED,
        )
        return self._evidence_repository.add(evidence)

    def list_encounter_evidence(self, encounter_id: UUID) -> list[EvidenceResponse]:
        """Return all evidence records for an existing encounter."""
        self._encounter_service.get_encounter(encounter_id)
        return self._evidence_repository.list_for_encounter(encounter_id)
