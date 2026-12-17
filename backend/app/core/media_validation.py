"""Validation helpers for uploaded images and media payloads."""

from fastapi import UploadFile

ALLOWED_IMAGE_MIME_TYPES: frozenset[str] = frozenset(
    {"image/jpeg", "image/png", "image/webp"}
)

_MIME_ALIASES: dict[str, str] = {
    "image/jpg": "image/jpeg",
}

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_DEFAULT_CHUNK_SIZE = 64 * 1024


class InvalidMediaTypeError(Exception):
    """Raised when an uploaded file has an unsupported MIME type or signature."""


class PayloadTooLargeError(Exception):
    """Raised when an uploaded file exceeds the configured byte limit."""


async def read_upload_bounded(
    upload: UploadFile,
    max_bytes: int,
    chunk_size: int = _DEFAULT_CHUNK_SIZE,
) -> bytes:
    """Read an UploadFile in bounded chunks, aborting if size exceeds max_bytes."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise PayloadTooLargeError(
                f"Image payload exceeds maximum allowed size of {max_bytes} bytes."
            )
        chunks.append(chunk)
    return b"".join(chunks)


def normalize_image_mime_type(declared_content_type: str | None) -> str:
    """Normalize declared Content-Type header and map common aliases."""
    normalized = (declared_content_type or "").split(";")[0].strip().lower()
    return _MIME_ALIASES.get(normalized, normalized)


def detect_image_mime_type(data: bytes) -> str | None:
    """Detect JPEG, PNG, or WebP from magic bytes, or return None."""
    if len(data) >= 3 and data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(data) >= 8 and data[:8] == _PNG_SIGNATURE:
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def validate_image_upload(
    data: bytes,
    declared_content_type: str | None,
    max_bytes: int,
) -> str:
    """Validate image size, declared MIME type, and magic-byte signature.

    Returns the verified canonical MIME type.
    """
    if len(data) == 0:
        raise InvalidMediaTypeError("Uploaded image payload is empty.")

    if len(data) > max_bytes:
        raise PayloadTooLargeError(
            f"Image payload exceeds maximum allowed size of {max_bytes} bytes."
        )

    normalized_mime = normalize_image_mime_type(declared_content_type)
    if normalized_mime not in ALLOWED_IMAGE_MIME_TYPES:
        raise InvalidMediaTypeError(
            f"Unsupported image media type '{declared_content_type or 'unknown'}'."
        )

    detected_mime = detect_image_mime_type(data)
    if detected_mime is None or detected_mime != normalized_mime:
        raise InvalidMediaTypeError(
            "Image file signature does not match declared JPEG, PNG, or WebP type."
        )

    return detected_mime
