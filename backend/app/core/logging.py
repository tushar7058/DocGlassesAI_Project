"""Privacy-safe structured JSON logging for Render and local stdout."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

REDACTED_VALUE = "[REDACTED]"

SENSITIVE_KEYS = frozenset(
    {
        "api_key",
        "authorization",
        "transcript",
        "raw_audio",
        "raw_image",
        "document_text",
        "audio",
        "image",
        "data",
        "token",
        "secret",
        "password",
    }
)

_STANDARD_RECORD_ATTRS = frozenset(
    {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "message",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "thread",
        "threadName",
        "taskName",
    }
)


def _is_sensitive_key(key: str) -> bool:
    normalized = key.lower()
    if normalized in SENSITIVE_KEYS:
        return True
    return any(
        marker in normalized
        for marker in ("api_key", "authorization", "secret", "token", "password")
    )


def redact_sensitive(value: Any, key: str | None = None) -> Any:
    """Recursively redact sensitive keys from structured log payloads."""
    if key is not None and _is_sensitive_key(key):
        return REDACTED_VALUE
    if isinstance(value, dict):
        return {k: redact_sensitive(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    if isinstance(value, tuple):
        return [redact_sensitive(item) for item in value]
    return value


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects with sensitive-key redaction."""

    def __init__(self, service_name: str = "doclens-api") -> None:
        super().__init__()
        self.service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": self.service_name,
        }

        for attr_key, attr_val in record.__dict__.items():
            if attr_key in _STANDARD_RECORD_ATTRS or attr_key.startswith("_"):
                continue
            payload[attr_key] = redact_sensitive(attr_val, key=attr_key)

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(log_level: str = "INFO", service_name: str = "doclens-api") -> None:
    """Configure root and Uvicorn loggers to emit single-line JSON to stdout."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    if not isinstance(numeric_level, int):
        numeric_level = logging.INFO

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(numeric_level)
    handler.setFormatter(JsonFormatter(service_name=service_name))

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(numeric_level)

    for logger_name in ("uvicorn", "uvicorn.error"):
        uv_logger = logging.getLogger(logger_name)
        uv_logger.handlers.clear()
        uv_logger.addHandler(handler)
        uv_logger.setLevel(numeric_level)
        uv_logger.propagate = False

    # HTTP request timing middleware logs all HTTP requests in structured JSON.
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.propagate = False


def log_event(
    logger: logging.Logger,
    level: int,
    event_type: str,
    message: str,
    **fields: Any,
) -> None:
    """Emit a structured operational log event with automatic redaction."""
    extra = {"event_type": event_type, **fields}
    logger.log(level, message, extra=extra)
