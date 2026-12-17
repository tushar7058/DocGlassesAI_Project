# DocLens AI

A local-first, laptop-based smart-glasses clinical consultation simulator. The laptop webcam represents the glasses camera and the microphone represents the glasses microphone.

> **Safety & Non-Diagnostic Notice:** Demo only — use synthetic data. **DocLens AI is NOT a medical device** and must never be used for real patient diagnosis, treatment, or clinical decision-making. All encounters and outputs are simulated for engineering demonstration.

## Architecture Overview

- **Backend (`backend/`)**: FastAPI + WebSocket streaming API, in-memory encounter/evidence/note repositories, sequential `InferenceCoordinator`, `ContextManager`, `SuggestionOrchestrator`, and `NoteService`.
- **Frontend (`frontend/`)**: React + TypeScript + Vite dashboard with live camera preview/frame capture, synthetic document upload, live microphone streaming, evidence-linked observations, follow-up suggestions, clinical note editor/Markdown export, provider status switcher, and **Reset Demo**.
- **Configurable Multimodal Providers & Fallback Chains**:
  - Profiles: `mock` (offline deterministic), `local` (`faster-whisper`, `Ollama`, `Tesseract`), and `cloud` (`Deepgram`, `ElevenLabs`, `Google Gemini`, `Groq`).
  - Per-modality overrides (`STT_PROVIDER`, `VISION_PROVIDER`, `OCR_PROVIDER`, `LLM_PROVIDER`) and ordered fallback chains (`STT_FALLBACK_PROVIDERS`, `VISION_FALLBACK_PROVIDERS`, `OCR_FALLBACK_PROVIDERS`, `LLM_FALLBACK_PROVIDERS`).
- **Structured Operational Logging**: Privacy-safe single-line JSON logs written to `stdout` (`LOG_LEVEL`), capturing HTTP timing and encounter/provider metadata while redacting API keys, transcripts, raw media, and document text.

## Documentation

Project specifications and guides are located in `DocLens_AI_Starter/docs/`:
- [PRD](DocLens_AI_Starter/docs/PRD.md)
- [Architecture](DocLens_AI_Starter/docs/ARCHITECTURE.md)
- [API Spec](DocLens_AI_Starter/docs/API_SPEC.md)
- [Safety and Privacy](DocLens_AI_Starter/docs/SAFETY_AND_PRIVACY.md)
- [Implementation Plan](DocLens_AI_Starter/docs/IMPLEMENTATION_PLAN.md)
- [Test Plan](DocLens_AI_Starter/docs/TEST_PLAN.md)
- [Model Evaluation](DocLens_AI_Starter/docs/MODEL_EVALUATION.md)
- [Agent Guide](DocLens_AI_Starter/docs/AGENT_GUIDE.md)

## Repository Structure

```text
DocGlassesAI_Project/
├── DocLens_AI_Starter/docs/   # Project specifications and guides
├── backend/                   # FastAPI application and pytest suite
├── frontend/                  # React + TypeScript + Vite dashboard
├── sample_data/               # Synthetic demo scenario, lab PDF, and PNG image
├── render.yaml                # Render deployment blueprint (API + static frontend)
├── .env.example               # Non-secret default environment variables
└── .gitignore
```

## Local Setup

### 1. Environment Variables

Copy `.env.example` to `.env` and configure your desired `MODEL_PROFILE` (`mock`, `local`, or `cloud`) and optional provider keys:

```bash
cp .env.example .env
```

Never commit `.env` or any real API keys.

### 2. Backend (FastAPI)

Requirements: Python 3.11+ and `uv` (or `pip`).

```bash
cd backend
uv venv .venv
uv pip install --python .venv/bin/python -e ".[dev]"
```

Run the backend server (binds to `127.0.0.1:8000` by default):

```bash
cd backend
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Run backend lint and tests:

```bash
cd backend
.venv/bin/ruff check app tests
.venv/bin/pytest -v
```

### 3. Frontend (React + TypeScript + Vite)

Requirements: Node.js 20 or 22+.

```bash
cd frontend
npm install
```

Run the frontend dev server (binds to `127.0.0.1:5173`):

```bash
cd frontend
npm run dev
```

Build and run frontend tests:

```bash
cd frontend
npm run build
npm test
```

## Render Deployment & Production Logging

`render.yaml` defines two services for Render:
1. **`doclens-api`** (`python`, `rootDir: backend`):
   - Build: `pip install -e .`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/health`
   - Set `CORS_ORIGINS` to your deployed frontend origin and configure `MODEL_PROFILE` plus any provider API keys (`GOOGLE_API_KEY`, `DEEPGRAM_API_KEY`, `ELEVENLABS_API_KEY`, `GROQ_API_KEY`) as secret environment variables in the Render dashboard.
   - For **Google Doctor Login & Gmail PDF Report Delivery**, configure:
     - `GOOGLE_CLIENT_ID` (Google Cloud OAuth 2.0 Web Client ID; also set `VITE_GOOGLE_CLIENT_ID` on `doclens-frontend`)
     - `AUTH_SECRET_KEY` (strong random secret for signing session tokens) and `AUTH_REQUIRED=true`
     - `EMAIL_PROVIDER=gmail_smtp`, `GMAIL_SMTP_USER` (your Gmail address), and `GMAIL_SMTP_APP_PASSWORD` (16-character Google App Password generated with 2-Step Verification enabled; use `EMAIL_PROVIDER=mock` for offline/local testing)
2. **`doclens-frontend`** (`static`, `rootDir: frontend`):
   - Build: `npm install && npm run build`
   - Publish path: `dist`
   - Set `VITE_API_BASE_URL` to your deployed `doclens-api` URL and `VITE_GOOGLE_CLIENT_ID` to your Google OAuth Web Client ID.

### Structured JSON Logging on Render

- All backend logs (startup, HTTP requests with `method`, `path`, `status_code`, `duration_ms`, encounter lifecycle events, and provider invocations/fallbacks) are emitted as single-line JSON to `stdout`, controlled by `LOG_LEVEL` (default `INFO`).
- Sensitive keys (`api_key`, `authorization`, `transcript`, `raw_audio`, `raw_image`, `document_text`, `audio`, `image`) are automatically redacted as `[REDACTED]`.

## 3-Minute Synthetic Demo Script

See [sample_data/scenario.md](sample_data/scenario.md) for the complete walkthrough using:
- [sample_data/images/synthetic_skin_patch.png](sample_data/images/synthetic_skin_patch.png)
- [sample_data/reports/synthetic_lab_report.pdf](sample_data/reports/synthetic_lab_report.pdf)

1. Start both backend and frontend servers.
2. Click **Start Visit** in the bottom status bar.
3. Upload `sample_data/images/synthetic_skin_patch.png` and `sample_data/reports/synthetic_lab_report.pdf` in **Visual Capture**.
4. Review **Observations**, click **Generate Follow-Up Question** in **Suggestions**, then click **End Visit** to generate and export the clinical note draft.
5. Click **Reset Demo** to stop active streams and reset the dashboard.

## Known Limitations

- **In-memory storage**: Encounters, evidence, suggestions, and notes are stored in memory and reset on server restart (prototype MVP).
- **Single-instance demo**: Designed for local or single-instance Render demo deployments without multi-worker state sharing or user authentication.
- **Not for clinical use**: Outputs are unverified AI/mock drafts and must never be treated as medical advice or diagnostic findings.
