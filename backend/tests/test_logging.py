"""Tests for privacy-safe structured JSON logging."""

from __future__ import annotations

import io
import json
import logging

from fastapi.testclient import TestClient

from app.core.logging import REDACTED_VALUE, JsonFormatter, configure_logging, log_event
from app.main import create_app


def test_json_formatter_outputs_single_line_json_and_redacts_sensitive_keys() -> None:
    formatter = JsonFormatter(service_name="doclens-api")
    record = logging.LogRecord(
        name="app.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=20,
        msg="Provider call",
        args=(),
        exc_info=None,
    )
    record.event_type = "provider_invoked"
    record.encounter_id = "enc-123"
    record.api_key = "sk-secret-value"
    record.transcript = "patient says fever"
    record.document_text = "WBC 11.2"
    record.audio = b"raw-bytes"
    record.image = b"png-bytes"
    record.nested = {"authorization": "Bearer abc", "provider": "gemini"}

    formatted = formatter.format(record)
    assert "\n" not in formatted

    parsed = json.loads(formatted)
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "app.test"
    assert parsed["message"] == "Provider call"
    assert parsed["service"] == "doclens-api"
    assert parsed["event_type"] == "provider_invoked"
    assert parsed["encounter_id"] == "enc-123"
    assert "timestamp" in parsed

    assert parsed["api_key"] == REDACTED_VALUE
    assert parsed["transcript"] == REDACTED_VALUE
    assert parsed["document_text"] == REDACTED_VALUE
    assert parsed["audio"] == REDACTED_VALUE
    assert parsed["image"] == REDACTED_VALUE
    assert parsed["nested"]["authorization"] == REDACTED_VALUE
    assert parsed["nested"]["provider"] == "gemini"


def test_configure_logging_respects_log_level_and_writes_json_to_stdout(
    monkeypatch,
) -> None:
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stdout", buffer)

    configure_logging("WARNING", service_name="doclens-api")
    test_logger = logging.getLogger("app.level_test")
    log_event(test_logger, logging.INFO, "ignored_event", "Should be filtered")
    log_event(
        test_logger,
        logging.WARNING,
        "provider_fallback",
        "Fallback triggered",
        provider="deepgram",
    )

    lines = [line for line in buffer.getvalue().splitlines() if line.strip()]
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["level"] == "WARNING"
    assert payload["event_type"] == "provider_fallback"
    assert payload["provider"] == "deepgram"


def test_http_request_middleware_emits_structured_json_log(monkeypatch) -> None:
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stdout", buffer)

    app = create_app()
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200

    lines = [json.loads(line) for line in buffer.getvalue().splitlines() if line.strip()]
    http_logs = [entry for entry in lines if entry.get("event_type") == "http_request"]
    assert http_logs, f"Expected http_request log in {lines}"
    entry = http_logs[-1]
    assert entry["method"] == "GET"
    assert entry["path"] == "/health"
    assert entry["status_code"] == 200
    assert isinstance(entry["duration_ms"], float)
