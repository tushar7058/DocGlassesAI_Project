# System Architecture — DocLens AI

**Version:** 0.1  
**Architecture style:** Modular monolith with asynchronous inference workers  
**Deployment target:** Local laptop development

## 1. Architecture principles

1. Build a working vertical slice before adding complex infrastructure.
2. Keep model providers behind interfaces.
3. Preserve provenance: every observation must point to its source.
4. Keep audio transcription, visual observation, OCR and language reasoning as distinct tasks.
5. Do not send every frame and the entire transcript to the LLM repeatedly.
6. Use bounded queues and cancellation to prevent overload.
7. Default to no persistent storage of raw audio/video.
8. Treat model output as untrusted draft content.

## 2. High-level architecture

```mermaid
flowchart LR
    subgraph Browser
      CAM[Webcam]
      MIC[Microphone]
      UI[React Dashboard]
    end

    subgraph API[FastAPI Application]
      WS[WebSocket Gateway]
      REST[REST API]
      ENC[Encounter Manager]
      CTX[Context Manager]
      ORCH[Inference Orchestrator]
    end

    subgraph Workers[AI Providers / Workers]
      STT[Speech-to-Text]
      VLM[Vision-Language Model]
      OCR[OCR Worker]
      LLM[Text LLM]
      NOTE[Note Composer]
    end

    CAM --> UI
    MIC --> UI
    UI <--> WS
    UI <--> REST
    WS --> ENC
    REST --> ENC
    ENC --> CTX
    ENC --> ORCH
    ORCH --> STT
    ORCH --> VLM
    ORCH --> OCR
    CTX --> ORCH
    ORCH --> LLM
    LLM --> NOTE
    NOTE --> UI
    STT --> CTX
    VLM --> CTX
    OCR --> CTX
```

## 3. Suggested repository structure

```text
doclens-ai/
├── README.md
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── IMPLEMENTATION_PLAN.md
│   ├── API_SPEC.md
│   ├── MODEL_EVALUATION.md
│   ├── SAFETY_AND_PRIVACY.md
│   ├── TEST_PLAN.md
│   └── AGENT_GUIDE.md
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── providers/
│   │   │   ├── stt/
│   │   │   ├── vision/
│   │   │   ├── ocr/
│   │   │   └── llm/
│   │   ├── orchestration/
│   │   └── storage/
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── features/encounter/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── types/
│   └── package.json
├── models/
├── sample_data/
│   ├── images/
│   └── reports/
└── scripts/
```

## 4. Backend modules

### 4.1 API layer
Responsibilities:
- Validate requests and payload sizes.
- Create and close encounters.
- Accept image/document uploads.
- Manage WebSocket connections.
- Return structured errors.
- Never contain model-specific logic.

### 4.2 Encounter manager
Owns encounter lifecycle:
- `created`
- `active`
- `paused`
- `finalizing`
- `completed`
- `failed`

Reject new capture events for closed encounters. Attach a monotonically increasing sequence number to events where ordering matters.

### 4.3 Context manager
Maintains a compact structured state:
- Transcript segments.
- Visual observations.
- OCR/document observations.
- Clinician-entered facts.
- Open questions / missing information.
- Evidence references.

The context manager should support:
- Add evidence.
- Query evidence by source.
- Build a compact reasoning snapshot.
- Return evidence IDs supporting a generated suggestion.
- Exclude superseded or rejected items.

### 4.4 Inference orchestrator
Coordinates provider calls and resource use:
- Bounded queues for audio and images.
- Per-provider timeouts.
- Cancellation when encounter ends.
- Debouncing for suggestions.
- Concurrency limits.
- Sequential model scheduling if RAM is constrained.
- Retry only safe transient failures; avoid duplicate event creation.

### 4.5 Provider interfaces
Define protocols/abstract interfaces for:
- `SpeechToTextProvider.transcribe_chunk(...)`
- `VisionProvider.describe_image(...)`
- `OCRProvider.extract_text(...)`
- `LanguageModelProvider.generate_structured(...)`

Implement at least a mock provider for tests. Keep local/cloud providers interchangeable.

## 5. Frontend modules

- `EncounterPage`: main layout and lifecycle.
- `CameraPanel`: permission, preview, still capture.
- `AudioCapture`: microphone permission and chunking.
- `TranscriptPanel`: interim/final segments.
- `ObservationPanel`: visual and OCR results.
- `SuggestionPanel`: contextual prompts with evidence references.
- `NoteEditor`: editable draft and review state.
- `ConnectionStatus`: provider health and reconnect state.

Browser APIs should be wrapped in hooks/services and cleaned up on component unmount. Stop media tracks when the encounter ends.

## 6. Event/data flow

### Audio path
1. Browser captures microphone audio.
2. Browser sends bounded audio chunks with encounter ID and sequence number.
3. Backend forwards to STT provider.
4. STT returns transcript segment(s).
5. Backend stores segment in encounter context.
6. Backend emits `transcript.partial` or `transcript.final`.
7. Orchestrator may schedule a suggestion after a meaningful context update.

### Visual path
1. Browser shows live preview locally.
2. User explicitly captures a still frame, or enables low-frequency sampling.
3. Backend validates MIME type and file size.
4. Vision provider returns visible observations.
5. OCR is run separately when a document is selected.
6. Evidence is added to context with source reference.
7. Backend emits `vision.observation` and/or `document.extracted`.

Do not transmit continuous high-resolution video in the MVP. Start with manual still capture and optionally add a configurable low frame rate later.

### Suggestion path
1. Context manager creates a compact snapshot.
2. Orchestrator invokes LLM with strict instruction and output schema.
3. Validate response.
4. Verify referenced evidence IDs exist.
5. Emit suggestion with rationale and evidence references.
6. UI labels it as an AI suggestion requiring clinician judgment.

### Note path
1. User ends visit.
2. Encounter transitions to `finalizing`.
3. Capture stops and queues drain or cancel according to timeout policy.
4. Note composer receives evidence snapshot.
5. Structured output is validated.
6. Encounter transitions to `completed`.
7. UI displays editable draft.

## 7. Model deployment strategy

### Development sequence
- First use mock providers to complete UI/API integration.
- Add one STT provider.
- Add one vision provider.
- Add OCR.
- Add one text LLM.
- Benchmark each provider separately.
- Try fully local execution after the vertical slice is stable.

### Laptop constraints
The MacBook Air M1 has limited unified memory compared with a dedicated inference server. Do not assume all models can remain resident simultaneously. Use small models, low concurrency, and sequential inference where needed. Record actual memory and latency.

### Suggested initial candidates
These are candidates to evaluate, not mandatory dependencies:
- STT: faster-whisper / Whisper.
- Vision: a compact VLM such as SmolVLM or a small Qwen-VL variant supported by the available runtime.
- Text LLM: a small quantized Qwen-family instruct model or another locally supported instruct model.
- OCR: PaddleOCR or Tesseract.

Check model licenses, hardware support, model-card limitations and current runtime compatibility before selecting.

## 8. Persistence

MVP default:
- In-memory encounter state.
- Temporary upload directory for the active encounter only.
- Delete temporary files after encounter completion or explicit reset.
- Optional SQLite metadata only if required for local demo history.
- Do not persist raw microphone audio or webcam video by default.

If persistence is added, document retention, deletion and access behavior.

## 9. Observability

Log structured operational metadata:
- encounter ID (random, non-identifying)
- event type
- provider name/version
- processing start/end
- latency
- queue wait
- status/error category
- model/runtime configuration

Do not log raw audio, images, full transcripts or personal data by default.

## 10. Error handling

- Permission denied: show clear browser guidance; allow demo using uploaded sample data.
- Provider unavailable: show provider-specific degraded mode.
- Inference timeout: emit an error event; do not fabricate a result.
- Invalid model JSON: validate, retry once with repair prompt if safe, otherwise return structured failure.
- WebSocket disconnect: reconnect with encounter ID and last acknowledged sequence; prevent duplicate evidence.
- End Visit during inference: cancel or mark in-flight work and prevent late updates to completed encounters.
