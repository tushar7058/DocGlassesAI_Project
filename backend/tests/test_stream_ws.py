"""Integration tests for WebSocket /api/v1/encounters/{encounter_id}/stream."""

import base64
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import create_app


def _create_active_encounter(client: TestClient) -> str:
    encounter_id = client.post("/api/v1/encounters").json()["encounter_id"]
    client.post(f"/api/v1/encounters/{encounter_id}/start")
    return encounter_id


def test_ws_ping_and_audio_stream_emits_transcript_and_deduplicates() -> None:
    client = TestClient(create_app())
    encounter_id = _create_active_encounter(client)
    encoded = base64.b64encode(b"synthetic-pcm-chunk").decode()

    with client.websocket_connect(f"/api/v1/encounters/{encounter_id}/stream") as ws:
        ws.send_json({"type": "ping"})
        assert ws.receive_json() == {"type": "pong"}

        ws.send_json(
            {
                "type": "audio.start",
                "sample_rate": 16000,
                "encoding": "pcm_s16le",
                "channels": 1,
            }
        )
        ws.send_json(
            {
                "type": "audio.chunk",
                "sequence": 1,
                "encoding": "pcm_s16le",
                "data": encoded,
            }
        )
        partial = ws.receive_json()
        final = ws.receive_json()
        assert partial["type"] == "transcript.partial"
        assert final["type"] == "transcript.final"
        assert partial["segment_id"] == final["segment_id"]

        # Re-send duplicate sequence; no new events or evidence should be created.
        ws.send_json(
            {
                "type": "audio.chunk",
                "sequence": 1,
                "encoding": "pcm_s16le",
                "data": encoded,
            }
        )
        ws.send_json({"type": "audio.stop"})
        ws.send_json({"type": "ping"})
        assert ws.receive_json() == {"type": "pong"}

    evidence = client.get(f"/api/v1/encounters/{encounter_id}/evidence").json()
    assert len(evidence) == 1
    assert evidence[0]["source_type"] == "audio_transcript"


def test_ws_rejects_non_active_encounter_and_missing_encounter() -> None:
    client = TestClient(create_app())

    with client.websocket_connect(f"/api/v1/encounters/{uuid4()}/stream") as ws:
        err = ws.receive_json()
        assert err["type"] == "error"
        assert err["code"] == "ENCOUNTER_NOT_FOUND"

    created_id = client.post("/api/v1/encounters").json()["encounter_id"]
    encoded = base64.b64encode(b"audio").decode()
    with client.websocket_connect(f"/api/v1/encounters/{created_id}/stream") as ws:
        ws.send_json(
            {
                "type": "audio.chunk",
                "sequence": 0,
                "encoding": "pcm_s16le",
                "data": encoded,
            }
        )
        err = ws.receive_json()
        assert err["type"] == "error"
        assert err["code"] == "INVALID_ENCOUNTER_STATE"
