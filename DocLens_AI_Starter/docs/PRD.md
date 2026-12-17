# Product Requirements Document — DocLens AI

**Version:** 0.1  
**Status:** Build-ready MVP definition  
**Product type:** Local-first, laptop-based multimodal clinical-assistant prototype

## 1. Product summary

DocLens AI simulates a pair of AI-enabled medical smart glasses using a laptop. The webcam acts as the camera and the microphone acts as the microphone. During a synthetic consultation, the application captures speech and selected visual inputs, organizes them into a shared encounter context, and provides contextual prompts to support a clinician.

At the end of the encounter, it creates an editable clinical note draft using only the information gathered during that encounter.

The project is intended to demonstrate practical engineering skills relevant to compact language models, vision-language models, real-time AI pipelines, edge inference, model optimization and product integration.

## 2. Problem statement

Clinical consultations can involve simultaneous conversation, visual examination and review of paper reports. Switching between these tasks and typing notes can interrupt the consultation.

DocLens AI explores a workflow where:
- Speech is transcribed while the consultation is in progress.
- Visual inputs and documents can be inspected without losing their source.
- Audio and visual evidence are brought together in one encounter context.
- The system suggests relevant questions and drafts documentation for clinician review.

This prototype does not claim to improve clinical outcomes or save a quantified amount of time. Such claims would require a properly designed evaluation.

## 3. Goals

### MVP goals
1. Demonstrate browser-based webcam and microphone capture.
2. Display incremental speech transcription.
3. Process selected webcam frames and uploaded images/documents.
4. Combine transcript and visual observations in a structured encounter state.
5. Generate short, evidence-grounded follow-up prompts.
6. Generate an editable structured note when the user ends the visit.
7. Keep model integrations replaceable and measure latency/resource use.
8. Run locally with synthetic sample data.

### Stretch goals
- Fully local speech, vision and language inference.
- Multilingual speech transcription, including selected Indian languages.
- Quantized model comparison.
- ONNX or another optimized runtime for a supported model.
- Export to PDF.
- Optional structured code suggestions with explicit uncertainty and mandatory human confirmation.

## 4. Non-goals

The MVP will not:
- Diagnose a patient or recommend treatment.
- Prescribe medication or dosage.
- Decide whether a patient needs emergency care.
- Replace a clinician's judgment.
- Automatically submit claims or finalize ICD/CPT/other billing codes.
- Connect to a hospital EHR or store real patient records.
- Perform continuous facial recognition, identity inference or patient identification.
- Claim regulatory approval, clinical validation or production readiness.
- Claim support for physical smart glasses; the laptop is a simulator.

## 5. Target user and demo scenario

**Primary demo user:** A developer or clinician evaluator reviewing a prototype.

**Synthetic scenario:** A simulated patient says, "My forearm has been itchy for three days and I have had a mild fever." The user shows a synthetic rash image and optionally uploads a fictional lab report.

The system should:
- Transcribe the spoken statement.
- Describe only visible features in the image, without diagnosing.
- Extract text from the sample report where possible.
- Combine these as separate evidence items.
- Suggest neutral follow-up questions, such as asking about new medications, allergies or recent exposures.
- Produce a draft note with explicit missing fields and source references.

## 6. User journey

### 6.1 Start visit
- User opens the app.
- User sees a clear prototype/synthetic-data notice.
- User clicks **Start Visit**.
- Browser requests camera and microphone permission.
- A new encounter ID is created.
- Camera preview appears.

### 6.2 Live consultation
- Audio is captured in short chunks.
- Transcript segments appear with timestamps and final/interim status.
- The user can pause/resume capture.
- The user can capture a still frame or enable low-frequency frame sampling.
- The user can upload a synthetic image or report.
- Vision/OCR observations appear with their source and processing status.
- Contextual prompts appear only when sufficient context exists.
- Every prompt is clearly labeled as an AI-generated suggestion, not a diagnosis.

### 6.3 End visit
- User clicks **End Visit**.
- Capture stops and in-flight processing is finalized or safely cancelled.
- The system creates a note draft using structured encounter evidence.
- The draft shows missing information rather than inventing it.
- User can edit the draft and mark it reviewed.
- User can export the draft.

## 7. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Start, pause, resume and end an encounter | P0 |
| FR-02 | Request camera and microphone permissions explicitly | P0 |
| FR-03 | Display live webcam preview | P0 |
| FR-04 | Stream audio chunks to backend or STT provider | P0 |
| FR-05 | Display interim/final transcript segments | P0 |
| FR-06 | Capture a still frame on demand | P0 |
| FR-07 | Upload image and PDF/JPEG/PNG sample report | P0 |
| FR-08 | Run image observation and OCR as separate tasks | P0 |
| FR-09 | Store source-linked evidence in encounter context | P0 |
| FR-10 | Generate grounded follow-up prompts | P0 |
| FR-11 | Generate editable note draft at end of visit | P0 |
| FR-12 | Show model/provider status and errors clearly | P0 |
| FR-13 | Provide synthetic-data and non-medical-device notice | P0 |
| FR-14 | Export note as Markdown | P1 |
| FR-15 | Export note as PDF | P2 |
| FR-16 | Benchmark latency and memory for selected models | P1 |
| FR-17 | Compare quantized model variants | P1 |
| FR-18 | Add multilingual evaluation set | P2 |

## 8. User interface requirements

### Main layout
- Header: DocLens AI, encounter status and synthetic demo notice.
- Left panel: camera preview with capture control and lightweight overlay.
- Right panel: tabs or sections for transcript, visual observations, suggestions and note.
- Bottom bar: Start/Pause/Resume/End Visit.
- Status area: microphone, camera, STT, vision and LLM availability.

### Visual design
- Clean, restrained clinical dashboard.
- High-contrast text and readable timestamps.
- Do not use visual styling that implies a diagnosis is confirmed.
- Distinguish patient-reported statements, model observations and clinician-entered facts.
- Label uncertain or incomplete outputs.

## 9. Data requirements

Every piece of evidence must preserve:
- `evidence_id`
- `encounter_id`
- `source_type` (`audio_transcript`, `image`, `document_ocr`, `clinician_note`)
- `captured_at`
- `content`
- `model/provider`
- `confidence` only if the provider supplies a meaningful calibrated score
- `source_reference` or local asset identifier
- `review_status`

Do not invent confidence values. If a model does not provide a calibrated confidence, use `null` and display a qualitative review label.

## 10. Acceptance criteria

The MVP is accepted when:
- The app starts locally using documented commands.
- Camera and microphone permissions can be granted and denied gracefully.
- A user can complete a short synthetic consultation.
- Transcript segments are displayed with timestamps.
- A captured/uploaded image produces a visual description linked to that image.
- An uploaded synthetic report produces extracted text linked to the document.
- The context manager can retrieve audio and visual evidence separately and together.
- A prompt can be traced to the evidence that triggered it.
- The final note includes only supported facts and marks missing information.
- End Visit reliably stops capture and prevents late results from modifying a closed encounter.
- Automated tests cover the main API and orchestration paths.
- No real patient data is required for the demo.

## 11. Success measures

Record actual results; do not make up targets as achieved outcomes.

- Time from audio chunk arrival to transcript event.
- Time from frame submission to visual observation.
- Time from context update to suggestion.
- Time to first token and total note-generation time.
- Peak memory and model disk size.
- Percentage of generated note statements traceable to evidence.
- Number of unsupported statements found in a manually reviewed test set.
- Successful visit completion rate in repeated local demos.

## 12. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Laptop cannot run multiple models concurrently | Sequential scheduling; smaller models; provider abstraction |
| Webcam frames contain sensitive content | Synthetic images only; explicit capture; no default persistence |
| LLM invents clinical details | Evidence IDs, constrained schema, missing-field handling, review |
| Slow real-time suggestions | Debounce context updates; low-frequency vision sampling |
| OCR errors | Preserve extracted text and source; label as unverified |
| Scope expands too quickly | Complete P0 vertical slice before optimization |
