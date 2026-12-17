# DocLens AI

**Hands-free, multimodal AI assistant for clinical consultations** — simulating smart glasses using a laptop webcam and microphone to transcribe speech, analyze visual/lab evidence, suggest evidence-grounded follow-up questions, generate structured clinical notes, and automatically email a formatted PDF report to the doctor.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://docglassesai-project-1.onrender.com/)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React%2019-TypeScript-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![Tests](https://img.shields.io/badge/Tests-59%20Backend%20%7C%2027%20Frontend-2ea44f?style=for-the-badge)

> **Safety & Non-Diagnostic Notice:** Demo only — use synthetic data. **DocLens AI is NOT a medical device** and must never be used for real patient diagnosis, treatment, or clinical decision-making. All encounters and outputs are simulated for engineering demonstration.

---

## Live Deployment

- **Frontend App:** [https://docglassesai-project-1.onrender.com/](https://docglassesai-project-1.onrender.com/)
- **Backend API Health:** [https://docglassesai-project.onrender.com/health](https://docglassesai-project.onrender.com/health)

*(Hosted on Render's Free tier — if the backend has been idle for 15+ minutes, allow ~30–50 seconds for the initial cold start.)*

---

## Why DocLens AI?

Clinicians spend significant consultation time typing notes and switching between lab PDFs and exam findings. DocLens AI demonstrates how a smart-glasses companion can reduce charting overhead:

1. **Hands-Free Live Capture:** Streams microphone audio over WebSockets for real-time transcription while capturing camera frames and lab PDFs.
2. **Evidence-Grounded Reasoning:** Connects spoken symptoms, visual observations, and extracted document findings to suggest relevant follow-up questions—never fabricating evidence citations.
3. **One-Click Visit Closeout:** Ending a visit generates an editable clinical note draft, renders a formatted multi-section PDF report tagged with a synthetic Patient ID, and automatically emails it to the signed-in doctor.

---

## System Architecture

```mermaid
flowchart LR
    UI["Doctor Dashboard (React + Vite + Google Sign-In)"] -->|WSS Audio + REST Media| API["FastAPI Backend (Auth + Encounter Lifecycle)"]
    API --> Router["Provider Fallback Router (Cloud / Local / Mock)"]
    Router -->|STT| STT["ElevenLabs -> Deepgram -> Faster-Whisper"]
    Router -->|Vision & OCR| VIS["Gemini -> Ollama / Tesseract"]
    Router -->|LLM| LLM["Gemini -> Groq -> Ollama"]
    API --> Ground["Context Manager & Evidence Guard"]
    Ground --> Note["Clinical Note & PyMuPDF Report"]
    Note -->|Background Task| Mail["Gmail OAuth2 / SMTP Delivery"]
```

---

## Engineering Highlights

- **Resilient Multi-Provider Fallback Chains:** Hot-swappable `mock`, `local` (`Ollama`, `faster-whisper`, `Tesseract`), and `cloud` (`Gemini`, `Groq`, `Deepgram`, `ElevenLabs`) profiles with ordered automatic fallbacks so no single API outage breaks a consultation.
- **Anti-Hallucination Provenance Guard:** Every AI suggestion and clinical note section validates `evidence_id` references against stored encounter evidence and rejects fabricated citations.
- **Google Sign-In & Automated PDF Emailing:** Verifies Google ID tokens (`POST /api/v1/auth/google`), issues HMAC-SHA256 bearer sessions, generates multi-section PDFs with `PyMuPDF`, and dispatches them asynchronously via Gmail OAuth2 (`gmail_oauth`) or Gmail SMTP (`gmail_smtp`).
- **Privacy-Safe Production Observability:** Emits single-line JSON `stdout` logs for Render (`LOG_LEVEL`) with HTTP latency and provider/encounter metadata while automatically redacting API keys, authorization headers, raw media, transcripts, and document text.
- **Automated Verification:** **59 backend `pytest` tests** + **27 frontend `vitest` tests** + `ruff` static checks.

---

## 3-Minute Demo Walkthrough

Try it on the [Live Demo](https://docglassesai-project-1.onrender.com/) or locally using the synthetic assets in `sample_data/` ([scenario guide](sample_data/scenario.md)):
- [sample_data/images/synthetic_skin_patch.png](sample_data/images/synthetic_skin_patch.png)
- [sample_data/reports/synthetic_lab_report.pdf](sample_data/reports/synthetic_lab_report.pdf)

1. Click **Sign in with Google** in the header (when `AUTH_REQUIRED=true`).
2. Enter a synthetic Patient ID (e.g., `DEMO-PAT-001`) and click **Start Visit**.
3. Speak into the microphone, capture a webcam frame, or upload the synthetic PNG and lab PDF in **Visual Capture**.
4. Review **Observations** and click **Generate Follow-Up Question** in **Suggestions**.
5. Click **End Visit** to generate the structured note draft, download the PDF via **Download PDF**, and receive the consultation report in your inbox.
6. Click **Reset Demo** to stop active streams and reset the workspace.

---

## Local Setup (Offline `mock` or Live `cloud`/`local`)

### 1. Configure Environment
```bash
cp .env.example .env
```
By default, `MODEL_PROFILE=mock` and `AUTH_REQUIRED=false` let you run the entire app offline with zero API keys. Never commit `.env` or real credentials.

### 2. Backend (FastAPI)
Requirements: Python 3.11+ and `uv` (or `pip`).

```bash
cd backend
uv venv .venv
uv pip install --python .venv/bin/python -e ".[dev]"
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
npm run dev
```

Build and run frontend tests:
```bash
cd frontend
npm run build
npm test
```

---

## Render Deployment & Production Logging

[render.yaml](render.yaml) defines the Render Blueprint for both services on the Free tier:

1. **`doclens-api`** (`python`, `plan: free`, `rootDir: backend`):
   - Build: `pip install -e .` | Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT` | Health check: `/health`
   - Configure `CORS_ORIGINS` (your frontend origin), `MODEL_PROFILE` + provider keys (`GOOGLE_API_KEY`, `DEEPGRAM_API_KEY`, `ELEVENLABS_API_KEY`, `GROQ_API_KEY`), `GOOGLE_CLIENT_ID`, `AUTH_SECRET_KEY`, `AUTH_REQUIRED=true`, and either:
     - **Gmail OAuth2 (`EMAIL_PROVIDER=gmail_oauth`)**: `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `GOOGLE_OAUTH_REFRESH_TOKEN`, `OWNER_EMAIL`, or
     - **Gmail SMTP (`EMAIL_PROVIDER=gmail_smtp`)**: `GMAIL_SMTP_USER`, `GMAIL_SMTP_APP_PASSWORD`.
2. **`doclens-frontend`** (`static`, `rootDir: frontend`):
   - Build: `npm install && npm run build` | Publish: `dist`
   - Set `VITE_API_BASE_URL` and `VITE_GOOGLE_CLIENT_ID` before building, and register the frontend origin under **Authorized JavaScript origins** in Google Cloud Console.

---

## Known Limitations & Production Roadmap

| Current Prototype Scope | Enterprise Production Next Step |
| --- | --- |
| In-memory encounter & evidence storage | PostgreSQL + Redis persistence |
| Single-instance Render Free tier demo | Autoscaling workers + persistent object storage |
| Synthetic demo data only (non-diagnostic) | HIPAA/BAA infrastructure, audit trails, HL7/FHIR EHR export |

---

## Project Specifications

Detailed architecture and design docs live in `DocLens_AI_Starter/docs/`:
- [PRD](DocLens_AI_Starter/docs/PRD.md) · [Architecture](DocLens_AI_Starter/docs/ARCHITECTURE.md) · [API Spec](DocLens_AI_Starter/docs/API_SPEC.md) · [Safety & Privacy](DocLens_AI_Starter/docs/SAFETY_AND_PRIVACY.md) · [Implementation Plan](DocLens_AI_Starter/docs/IMPLEMENTATION_PLAN.md) · [Test Plan](DocLens_AI_Starter/docs/TEST_PLAN.md)
