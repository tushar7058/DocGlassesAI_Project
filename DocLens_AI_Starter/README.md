# DocLens AI — Project Starter Pack

A laptop-based smart-glasses simulator for a **synthetic clinical consultation**. The laptop webcam represents the glasses camera, and the microphone represents the glasses microphone.

DocLens AI demonstrates:
- Live speech transcription.
- Periodic visual observations from webcam frames and uploaded sample documents.
- A shared encounter context that combines audio and visual evidence.
- Contextual, non-diagnostic prompts for the clinician.
- A structured clinical note draft after the visit.
- Local model inference and measurable model/runtime optimization.

> **Safety boundary:** This is an educational engineering prototype, not a medical device. Use synthetic data only. It must not diagnose, prescribe, triage emergencies, or autonomously select final billing codes. All generated content must be marked as a draft for clinician review.

## Documentation map

| File | Purpose |
|---|---|
| `PRD.md` | Product scope, users, workflows and acceptance criteria |
| `ARCHITECTURE.md` | Components, data flow, model boundaries and deployment |
| `IMPLEMENTATION_PLAN.md` | Milestones and task breakdown for the coding agent |
| `API_SPEC.md` | REST endpoints, WebSocket events and data contracts |
| `MODEL_EVALUATION.md` | Model selection, evaluation and optimization plan |
| `SAFETY_AND_PRIVACY.md` | Safety, privacy, data handling and clinical boundaries |
| `TEST_PLAN.md` | Functional, integration, performance and safety tests |
| `AGENT_GUIDE.md` | Instructions and working agreement for the coding agent |

## Suggested repository layout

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
├── frontend/
├── models/
├── sample_data/
└── scripts/
```

## Recommended initial development environment

- Python 3.11 or 3.12
- Node.js 20 or 22
- FastAPI + Uvicorn
- React + TypeScript + Vite
- WebSocket for live events
- SQLite for local prototype metadata (optional in MVP)
- OpenCV for frame handling
- faster-whisper or another interchangeable speech-to-text backend
- A locally runnable vision-language model and text LLM, selected after hardware smoke tests

Do not download large models until the application skeleton and provider interfaces work.

## Definition of a successful first demo

A user can:
1. Start a synthetic consultation.
2. Grant browser microphone and camera permissions.
3. See the webcam preview.
4. Speak and see transcript updates.
5. Trigger or upload a visual observation and see a grounded description.
6. See a suggestion that references the available evidence and asks a useful follow-up question.
7. End the visit and review/edit a structured draft note.
8. Export the note as Markdown or PDF (PDF is optional for the first milestone).

## Build principle

Ship a reliable vertical slice before optimizing. Keep model providers behind interfaces so the project can switch between cloud APIs and local models without changing the UI or encounter orchestration.
