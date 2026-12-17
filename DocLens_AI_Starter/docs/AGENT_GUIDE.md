# Coding Agent Guide — DocLens AI

This file defines how an AI coding agent should work on the repository.

## 1. Mission

Build DocLens AI as a local-first, laptop-based multimodal clinical-assistant simulator. The webcam is the simulated glasses camera and the microphone is the simulated glasses microphone.

The priority is a reliable, testable MVP—not a broad collection of unfinished features.

## 2. Read these documents first

Before coding, read:
1. `README.md`
2. `docs/PRD.md`
3. `docs/ARCHITECTURE.md`
4. `docs/SAFETY_AND_PRIVACY.md`
5. `docs/API_SPEC.md`
6. `docs/IMPLEMENTATION_PLAN.md`
7. `docs/TEST_PLAN.md`
8. `docs/MODEL_EVALUATION.md`

If the repository structure differs, inspect it and adapt without deleting existing work.

## 3. Non-negotiable constraints

- Use synthetic patient data only.
- Do not build diagnosis, treatment or prescription functionality.
- Do not represent AI-generated observations as confirmed clinical facts.
- Do not automatically finalize medical codes.
- Preserve source/evidence references.
- Do not fabricate confidence scores or benchmark metrics.
- Do not log raw audio, images, transcripts or document contents by default.
- Do not commit API keys, `.env`, model weights, uploads or generated patient data.
- Keep model providers behind interfaces.
- Add tests for every meaningful backend behavior.
- Keep the app runnable after each task.

## 4. Working protocol

At the start of each task:
1. Inspect repository state and relevant files.
2. Summarize the planned change in 3–6 bullets.
3. Identify files likely to change.
4. Note any assumptions or missing decisions.
5. Implement only the requested milestone/task.

After implementation:
1. Run relevant formatting/lint checks.
2. Run tests.
3. Report exact commands and pass/fail results.
4. Summarize files changed.
5. List known limitations and next recommended task.
6. Do not claim tests passed if they were not run.

## 5. Architecture rules

### Backend
- Use FastAPI routers for HTTP and WebSocket endpoints.
- Use Pydantic schemas for request/response contracts.
- Keep route handlers thin.
- Put encounter lifecycle logic in a service.
- Put evidence aggregation in a context manager.
- Put provider integrations in provider adapters.
- Put orchestration, cancellation, timeouts and concurrency limits in a dedicated module.
- Use dependency injection or a provider registry for mock/local/cloud implementations.
- Keep local prototype storage simple; avoid adding Redis or a distributed architecture unless justified.

### Frontend
- Use React + TypeScript.
- Keep browser media capture in reusable hooks/services.
- Clean up MediaStream tracks on pause/end/unmount.
- Keep API and WebSocket clients separate from presentation components.
- Define shared TypeScript types matching API schemas.
- Display loading, permission-denied, provider-error and disconnected states.
- Never show a diagnosis-like visual status badge.

### Model providers
- Implement mock providers first.
- Define explicit input/output schemas.
- Include provider/model identifiers in metadata.
- Add timeout and error handling.
- Validate all structured output.
- Do not couple UI components to a specific model vendor.
- Keep inference resource limits configurable.

## 6. Prompting rules

For vision:
- Describe visible features only.
- Do not diagnose.
- Do not infer identity, age, ethnicity or other sensitive attributes.
- Return concise structured observations and limitations.

For suggestions:
- Generate neutral follow-up questions only.
- Use available evidence IDs.
- Avoid treatment or medication advice.
- Return no suggestion if context is insufficient.

For note generation:
- Use only encounter evidence and clinician-entered facts.
- Preserve attribution (patient-reported, image-described, OCR-extracted).
- Leave missing values blank or mark them not provided.
- Never invent vitals, age, history, lab values or diagnosis.
- Return strict JSON matching the schema.

## 7. Scope control

Do not implement the following unless explicitly requested after MVP:
- Authentication/multi-tenant accounts.
- Cloud deployment.
- EHR integration.
- Real patient data workflows.
- Complex agent frameworks.
- Multi-agent architecture.
- Vector database/RAG unless a concrete requirement appears.
- Continuous video streaming.
- Autonomous clinical coding.
- Mobile app or physical glasses integration.

## 8. First task prompt

Use this as the first instruction to the coding agent:

> Read `README.md` and all files in `docs/`. Inspect the current repository and report its state. Then implement only Milestone 0 from `docs/IMPLEMENTATION_PLAN.md`: scaffold the FastAPI backend and React + TypeScript frontend, add a health endpoint and frontend health indicator, create `.env.example` and `.gitignore`, and document local setup/run commands. Use mock/no model providers for now. Add a basic health endpoint test. Do not implement camera, microphone, model downloads or clinical reasoning yet. Follow `AGENT_GUIDE.md` and report exact commands and test results.

## 9. Subsequent task prompt template

> Implement only [MILESTONE/TASK] from `docs/IMPLEMENTATION_PLAN.md`. First inspect the existing implementation and identify the smallest safe change. Follow the architecture, API contracts, safety constraints and test plan. Do not rewrite unrelated modules. Add/update tests, run them, and report changed files, exact commands, results, assumptions and limitations.
