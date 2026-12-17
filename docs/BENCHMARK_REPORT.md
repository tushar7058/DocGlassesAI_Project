# Benchmark Report — DocLens AI

## Hardware & Runtime Inventory

- **Date (UTC):** `2026-12-17T08:37:06.660283+00:00`
- **Device / Chip:** `Apple M1`
- **Unified Memory / RAM:** `8.0 GB`
- **OS:** `Darwin 26.5.2` (macOS)
- **Python:** `3.14.6`
- **Sequential Inference Default:** `true` (`InferenceCoordinator` serializes heavy model calls to bound peak memory on 8 GB RAM)
- **Command:** `backend/.venv/bin/python scripts/benchmark_models.py --profiles mock local cloud --runs 10`

## Measured Results (10 Synthetic Runs per Task)

| Profile | Task | Provider | Status | Median (ms) | P95 (ms) | RSS (MB) | Schema Pass |
|---|---|---|---|---:|---:|---:|---:|
| mock | STT | mock | ready | 0.002 | 0.015 | 47.6 | 10/10 |
| mock | Vision | mock-vision | ready | 0.001 | 0.008 | 47.6 | 10/10 |
| mock | OCR | mock-ocr | ready | 0.001 | 0.009 | 47.6 | 10/10 |
| mock | LLM (Suggestion) | mock | ready | 0.001 | 0.011 | 47.6 | 10/10 |
| mock | LLM (Note) | mock | ready | 0.003 | 0.023 | 47.6 | 10/10 |
| local | STT | faster-whisper | unavailable | N/A | N/A | N/A | N/A |
| local | Vision | ollama-vision | unavailable | N/A | N/A | N/A | N/A |
| local | OCR | tesseract | unavailable | N/A | N/A | N/A | N/A |
| local | LLM (Suggestion) | ollama | unavailable | N/A | N/A | N/A | N/A |
| local | LLM (Note) | ollama | unavailable | N/A | N/A | N/A | N/A |
| cloud | STT | deepgram | unavailable | N/A | N/A | N/A | N/A |
| cloud | Vision | gemini-vision | unavailable | N/A | N/A | N/A | N/A |
| cloud | OCR | gemini-ocr | unavailable | N/A | N/A | N/A | N/A |
| cloud | LLM (Suggestion) | gemini | unavailable | N/A | N/A | N/A | N/A |
| cloud | LLM (Note) | gemini | unavailable | N/A | N/A | N/A | N/A |

## Notes & How to Re-Run with Local or Cloud Models

- **Local profile (`local`):** Reported `unavailable` because `faster_whisper`, `tesseract`, and a running Ollama daemon (`127.0.0.1:11434`) were not installed/running during this benchmark run. Once installed (`ollama pull qwen2.5:1.5b`, `ollama pull qwen2.5vl:3b`), re-run `backend/.venv/bin/python scripts/benchmark_models.py --profiles local --runs 10` to measure real local latencies and memory.
- **Cloud profile (`cloud`):** Reported `unavailable` because `GOOGLE_API_KEY` and `DEEPGRAM_API_KEY` were not set in `.env` during this run. Once configured in `.env`, re-run `backend/.venv/bin/python scripts/benchmark_models.py --profiles cloud --runs 10` to measure real cloud latencies and schema pass rates.
- No clinical accuracy claims are made from this engineering benchmark.
