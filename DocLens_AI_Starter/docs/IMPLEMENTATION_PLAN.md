# Implementation Plan — DocLens AI

**Goal:** Deliver a reliable, demonstrable local MVP before adding advanced model optimization.  
**Suggested duration:** 5–7 focused development days for a first prototype; adjust based on model setup and hardware.

## 0. Rules of execution

- Work in small vertical slices.
- Keep the app runnable after every milestone.
- Use mock providers before downloading large models.
- Do not implement diagnosis or treatment recommendations.
- Do not use real patient data.
- Add tests with each backend feature.
- Keep model/provider configuration in environment variables.
- Record actual benchmark results; never fabricate metrics.

## 1. Milestone 0 — Repository and environment

### Tasks
- [ ] Create repository and `backend/`, `frontend/`, `docs/`, `sample_data/`, `scripts/`.
- [ ] Add `.gitignore` for virtual environments, node modules, model files, uploads, `.env`, logs and caches.
- [ ] Create backend environment and install FastAPI, Uvicorn, Pydantic, pytest and required utilities.
- [ ] Scaffold React + TypeScript + Vite frontend.
- [ ] Add `/health` endpoint.
- [ ] Add a frontend health indicator.
- [ ] Add `.env.example` with non-secret defaults.
- [ ] Add setup/run instructions to README.

### Exit criteria
Backend and frontend run locally. Health check succeeds. No model download required.

## 2. Milestone 1 — Encounter lifecycle and UI shell

### Backend
- [ ] Define `Encounter` schema and lifecycle enum.
- [ ] Implement create, get, pause, resume and end endpoints.
- [ ] Add in-memory encounter repository.
- [ ] Add tests for valid and invalid state transitions.

### Frontend
- [ ] Build header, two-column layout and status bar.
- [ ] Add Start/Pause/Resume/End Visit controls.
- [ ] Connect controls to REST API.
- [ ] Show synthetic-data notice.
- [ ] Handle loading and errors.

### Exit criteria
User can create, pause, resume and complete a synthetic encounter.

## 3. Milestone 2 — Camera and image workflow

- [ ] Request camera permission using browser media APIs.
- [ ] Show local webcam preview.
- [ ] Stop all camera tracks when the visit ends or component unmounts.
- [ ] Add Capture Frame action.
- [ ] Send still image to backend.
- [ ] Add image upload endpoint.
- [ ] Implement mock vision provider returning a clearly labeled mock observation.
- [ ] Display observation and source image reference.
- [ ] Add file size and MIME validation.

### Exit criteria
A captured or uploaded image creates a source-linked observation in the UI.

## 4. Milestone 3 — Audio and transcription

- [ ] Request microphone permission.
- [ ] Capture audio with MediaRecorder or a compatible audio pipeline.
- [ ] Define chunk format, sample rate and sequence metadata.
- [ ] Implement WebSocket audio event handling.
- [ ] Implement mock STT provider.
- [ ] Integrate one actual STT provider behind the interface.
- [ ] Display partial and final transcript segments.
- [ ] Add timestamps and deduplication.
- [ ] Stop microphone tracks at pause/end.

### Exit criteria
A short synthetic conversation appears as timestamped transcript segments.

## 5. Milestone 4 — Context manager and multimodal prompts

- [ ] Define evidence schema and source types.
- [ ] Add transcript and vision observations to context.
- [ ] Add OCR/document evidence.
- [ ] Implement compact context snapshot.
- [ ] Implement suggestion provider interface.
- [ ] Add a safe prompt that asks for neutral follow-up questions only.
- [ ] Require evidence IDs in model output.
- [ ] Validate that evidence IDs exist.
- [ ] Debounce suggestion generation.
- [ ] Display suggestions with evidence references.

### Exit criteria
A suggestion is generated from both a transcript and visual observation, and the UI shows which evidence informed it.

## 6. Milestone 5 — Documents and report extraction

- [ ] Support synthetic PDF/JPEG/PNG uploads.
- [ ] Extract text from PDF with PyMuPDF.
- [ ] Run OCR on image-based documents.
- [ ] Preserve original extracted text and page/source references.
- [ ] Mark OCR output as unverified.
- [ ] Add document evidence to encounter context.

### Exit criteria
A synthetic lab report can be uploaded and its extracted text is visible and source-linked.

## 7. Milestone 6 — End Visit note generation

- [ ] Define strict clinical note JSON schema.
- [ ] Generate note from evidence snapshot only.
- [ ] Require source evidence IDs for factual statements where feasible.
- [ ] Represent missing information as `not_provided` or an empty field.
- [ ] Do not infer diagnosis, treatment or final billing code.
- [ ] Render editable note.
- [ ] Add clinician review checkbox/state.
- [ ] Add Markdown export.
- [ ] Ensure completed encounters reject late events.

### Exit criteria
End Visit produces a structured, editable draft without unsupported facts.

## 8. Milestone 7 — Real model integration and local optimization

- [ ] Integrate selected STT model.
- [ ] Integrate selected compact vision model.
- [ ] Integrate selected text LLM.
- [ ] Test each model independently before end-to-end use.
- [ ] Add timeouts and concurrency limits.
- [ ] Measure model load time, latency, memory and output quality.
- [ ] Compare at least two model sizes or quantization variants where feasible.
- [ ] Document hardware, runtime, model version and test dataset.
- [ ] Add optional sequential inference to reduce peak memory.

### Exit criteria
A reproducible benchmark report exists, and the app remains usable on the target laptop.

## 9. Milestone 8 — Demo polish

- [ ] Add sample synthetic patient scenario.
- [ ] Add sample synthetic lab report and non-identifiable skin image.
- [ ] Add a reset demo button.
- [ ] Add provider status and helpful failure states.
- [ ] Add short screen recording.
- [ ] Update README with screenshots, architecture and demo steps.
- [ ] Add limitations and safety notice.
- [ ] Verify clean setup from a fresh clone.

## 10. Suggested task order for an AI coding agent

Give the agent one task at a time:
1. Inspect repository and report current state.
2. Scaffold backend/frontend and health check.
3. Implement encounter lifecycle with tests.
4. Implement frontend shell.
5. Implement camera capture.
6. Implement mock vision pipeline.
7. Implement audio capture and mock STT.
8. Add real STT provider.
9. Implement evidence/context manager.
10. Add suggestion generation.
11. Add OCR/document workflow.
12. Add note generation.
13. Add real vision and LLM providers.
14. Add benchmarks and optimization.

Do not ask the agent to implement all milestones in one large change.

## 11. Definition of done for each task

A task is complete only when:
- Code is implemented and formatted.
- Relevant tests pass.
- Errors and edge cases are handled.
- No secrets or large model files are committed.
- README/configuration is updated if behavior changed.
- The agent summarizes files changed, commands run, test results and known limitations.
