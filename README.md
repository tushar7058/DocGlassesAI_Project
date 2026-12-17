# DocLens AI

A local-first, laptop-based smart-glasses clinical consultation simulator. The laptop webcam represents the glasses camera and the microphone represents the glasses microphone.

> **Safety boundary:** Demo only — use synthetic data. Not for diagnosis or treatment. This is an educational engineering prototype, not a medical device.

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
├── sample_data/               # Synthetic images and reports (future milestones)
├── scripts/                   # Utility scripts
├── .env.example               # Non-secret default environment variables
└── .gitignore
```

## Local Setup (Milestone 0)

### 1. Environment Variables

Copy the example environment file if you want to customize defaults:

```bash
cp .env.example .env
```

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

Run frontend build and tests:

```bash
cd frontend
npm run build
npm test
```

## Verification

1. Start the backend on `http://127.0.0.1:8000`.
2. Start the frontend on `http://127.0.0.1:5173`.
3. Open `http://127.0.0.1:5173` in a browser and confirm the Backend API indicator shows `Connected (doclens-api v0.1.0)`.
