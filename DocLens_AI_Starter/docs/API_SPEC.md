# API Specification — DocLens AI

**Version:** 0.1  
**Base URL:** `http://localhost:8000/api/v1`  
**Realtime endpoint:** `ws://localhost:8000/api/v1/encounters/{encounter_id}/stream`

This is an initial contract. Keep request/response schemas in Pydantic and mirror relevant types in the frontend.

## 1. Conventions

- JSON for REST requests/responses.
- WebSocket JSON control/events.
- Binary audio frames may be sent as binary WebSocket messages after an explicit metadata event, or as base64 during the first simple prototype. Prefer binary messages for efficiency once the pipeline is stable.
- Timestamps use ISO 8601 UTC.
- IDs are UUIDs.
- Return structured errors.
- Enforce request size, MIME type and duration limits.

## 2. REST endpoints

### `GET /health`
Returns service health.

Response:
```json
{
  "status": "ok",
  "service": "doclens-api",
  "version": "0.1.0"
}
```

### `GET /api/v1/providers`
Returns provider readiness without exposing secrets.

Response:
```json
{
  "stt": {"name": "mock", "status": "ready"},
  "vision": {"name": "mock", "status": "ready"},
  "ocr": {"name": "mock", "status": "ready"},
  "llm": {"name": "mock", "status": "ready"}
}
```

### `POST /api/v1/encounters`
Create a new encounter.

Request:
```json
{
  "mode": "synthetic_demo",
  "locale": "en-IN"
}
```

Response:
```json
{
  "encounter_id": "uuid",
  "status": "created",
  "created_at": "2026-01-01T10:00:00Z"
}
```

### `GET /api/v1/encounters/{encounter_id}`
Return encounter status and current structured context summary. Do not return raw media by default.

### `POST /api/v1/encounters/{encounter_id}/pause`
Pause capture/processing.

### `POST /api/v1/encounters/{encounter_id}/resume`
Resume a paused encounter.

### `POST /api/v1/encounters/{encounter_id}/end`
Finalize encounter and generate a note draft.

Response:
```json
{
  "encounter_id": "uuid",
  "status": "completed",
  "note_id": "uuid",
  "completed_at": "2026-01-01T10:10:00Z"
}
```

### `POST /api/v1/encounters/{encounter_id}/images`
Upload a captured frame or image.

Multipart fields:
- `file`: JPEG/PNG/WebP.
- `source`: `webcam_capture` or `user_upload`.
- `captured_at`: optional ISO 8601 timestamp.

Response:
```json
{
  "evidence_id": "uuid",
  "status": "processing",
  "source_type": "image"
}
```

### `POST /api/v1/encounters/{encounter_id}/documents`
Upload a synthetic PDF or image report.

Response:
```json
{
  "evidence_id": "uuid",
  "status": "processing",
  "source_type": "document"
}
```

### `GET /api/v1/encounters/{encounter_id}/evidence`
Return evidence metadata, transcript segments, observations and source references. Do not expose local filesystem paths.

### `GET /api/v1/encounters/{encounter_id}/note`
Return current note draft, if available.

### `PATCH /api/v1/encounters/{encounter_id}/note`
Update clinician-edited note fields and review status.

Request:
```json
{
  "note": {
    "chief_complaint": "Itching on forearm",
    "history_of_present_illness": "Synthetic example text",
    "observations": ["Visible redness described in image"],
    "assessment": null,
    "plan": null
  },
  "review_status": "reviewed"
}
```

### `GET /api/v1/encounters/{encounter_id}/export?format=md`
Export note as Markdown. PDF may be added later.

## 3. WebSocket protocol

Connect:
`/api/v1/encounters/{encounter_id}/stream`

### Client events

#### `audio.start`
```json
{
  "type": "audio.start",
  "sample_rate": 16000,
  "encoding": "pcm_s16le",
  "channels": 1
}
```

#### `audio.chunk` metadata
For a JSON/base64 prototype:
```json
{
  "type": "audio.chunk",
  "sequence": 12,
  "timestamp": "2026-01-01T10:01:00Z",
  "encoding": "pcm_s16le",
  "data": "<base64-audio>"
}
```

For binary mode, send a JSON metadata event followed by a binary frame and correlate it with the sequence number.

#### `audio.stop`
```json
{"type": "audio.stop"}
```

#### `ping`
```json
{"type": "ping"}
```

### Server events

#### `transcript.partial`
```json
{
  "type": "transcript.partial",
  "segment_id": "uuid",
  "sequence": 12,
  "text": "My arm has been itching",
  "is_final": false,
  "start_ms": 0,
  "end_ms": 1800
}
```

#### `transcript.final`
```json
{
  "type": "transcript.final",
  "segment_id": "uuid",
  "sequence": 12,
  "text": "My arm has been itching for three days.",
  "is_final": true,
  "start_ms": 0,
  "end_ms": 2400,
  "evidence_id": "uuid"
}
```

#### `vision.observation`
```json
{
  "type": "vision.observation",
  "evidence_id": "uuid",
  "description": "Visible redness on the forearm.",
  "limitations": "Image description only; not a diagnosis.",
  "source_asset_id": "uuid",
  "created_at": "2026-01-01T10:02:00Z"
}
```

#### `document.extracted`
```json
{
  "type": "document.extracted",
  "evidence_id": "uuid",
  "text": "Synthetic report text...",
  "pages": 1,
  "review_required": true
}
```

#### `suggestion.created`
```json
{
  "type": "suggestion.created",
  "suggestion_id": "uuid",
  "text": "Ask whether any new medication or skin product was recently introduced.",
  "kind": "follow_up_question",
  "evidence_ids": ["uuid", "uuid"],
  "disclaimer": "AI-generated prompt. Clinician judgment is required."
}
```

#### `processing.status`
```json
{
  "type": "processing.status",
  "task_id": "uuid",
  "stage": "vision",
  "status": "running"
}
```

#### `error`
```json
{
  "type": "error",
  "code": "PROVIDER_TIMEOUT",
  "message": "Vision processing timed out.",
  "retryable": true
}
```

#### `pong`
```json
{"type": "pong"}
```

## 4. Core data models

### Encounter
```json
{
  "encounter_id": "uuid",
  "status": "active",
  "mode": "synthetic_demo",
  "locale": "en-IN",
  "created_at": "ISO-8601",
  "ended_at": null
}
```

### Evidence
```json
{
  "evidence_id": "uuid",
  "encounter_id": "uuid",
  "source_type": "audio_transcript",
  "captured_at": "ISO-8601",
  "content": {},
  "provider": "provider-name",
  "model_version": "optional",
  "confidence": null,
  "source_asset_id": null,
  "review_status": "unreviewed"
}
```

### Suggestion
```json
{
  "suggestion_id": "uuid",
  "kind": "follow_up_question",
  "text": "Ask about recent exposure to new products.",
  "evidence_ids": ["uuid"],
  "created_at": "ISO-8601",
  "status": "pending"
}
```

### Note
```json
{
  "note_id": "uuid",
  "encounter_id": "uuid",
  "status": "draft",
  "sections": {
    "chief_complaint": null,
    "history_of_present_illness": null,
    "reported_symptoms": [],
    "visual_observations": [],
    "document_findings": [],
    "assessment": null,
    "plan": null,
    "missing_information": []
  },
  "evidence_map": {},
  "reviewed_by_clinician": false
}
```

## 5. Error codes

| Code | Meaning |
|---|---|
| `ENCOUNTER_NOT_FOUND` | Encounter ID does not exist |
| `INVALID_ENCOUNTER_STATE` | Operation not allowed in current state |
| `INVALID_MEDIA_TYPE` | Unsupported upload type |
| `PAYLOAD_TOO_LARGE` | Upload/audio chunk exceeds configured limit |
| `PROVIDER_UNAVAILABLE` | Model provider is unavailable |
| `PROVIDER_TIMEOUT` | Provider exceeded timeout |
| `INVALID_MODEL_OUTPUT` | Model response failed schema validation |
| `RATE_LIMITED` | Request rate/concurrency limit reached |
| `INTERNAL_ERROR` | Unexpected server error |

## 6. API implementation notes

- Use Pydantic models for all JSON contracts.
- Add WebSocket authentication only if the app moves beyond local-only use.
- Validate encounter ownership if multi-user support is introduced.
- Set upload limits and timeouts.
- Never return absolute file paths.
- Never trust model-generated evidence IDs; validate them against the encounter store.
- Ensure event sequence numbers are monotonic per stream.
