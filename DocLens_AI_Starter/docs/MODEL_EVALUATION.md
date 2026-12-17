# Model Evaluation and Optimization — DocLens AI

**Purpose:** Select compact models that work on the development laptop and demonstrate a disciplined model-engineering workflow.

## 1. Evaluation philosophy

The goal is not to select the most impressive model name. The goal is to measure task quality, latency, memory use, model size, runtime compatibility and license constraints on the actual target machine.

Do not claim a model is clinically accurate based on a small demo dataset. The evaluation is an engineering benchmark only.

## 2. Tasks and candidate approaches

| Task | Candidate | Alternatives |
|---|---|---|
| Speech-to-text | faster-whisper | Whisper API, other local STT |
| Image description | Compact VLM | SmolVLM-family or supported small Qwen-VL variant |
| OCR | PaddleOCR | Tesseract, platform OCR |
| Text reasoning | Small instruct LLM | Quantized Qwen-family or another compatible instruct model |
| Runtime | MLX / llama.cpp | ONNX Runtime, vendor runtime where supported |

Before downloading, check:
- Current model card and supported tasks.
- License and redistribution terms.
- Minimum memory requirements.
- M1/Apple Silicon compatibility.
- Quantization availability and quality tradeoffs.
- Whether the model supports structured output reliably.

## 3. Hardware inventory

Record this before benchmarking:

```text
Device:
Chip/CPU:
Unified memory / RAM:
OS version:
Python version:
Runtime versions:
Power mode:
Models loaded concurrently:
```

Do not assume the laptop can keep STT, VLM and LLM loaded at once. Test sequential execution first.

## 4. Benchmark dimensions

### Performance
- Model load time.
- Warm-up time.
- Time to first token (LLM).
- Total generation latency.
- Audio real-time factor (processing duration / audio duration).
- Vision processing time per image.
- OCR processing time per page.
- End-to-end suggestion latency.
- End-of-visit note generation latency.

### Resource use
- Model file size.
- Peak process memory.
- CPU/GPU utilization where measurable.
- Memory after model unload.
- Concurrent model count.

### Output quality
- Speech word error rate (WER) on a small, manually transcribed synthetic set.
- Entity/field extraction exact match or field-level F1.
- OCR character/word accuracy on generated sample documents.
- Vision description completeness and unsupported-claim rate.
- Structured output schema pass rate.
- Note factual consistency against source evidence.
- Follow-up question relevance, manually rated against a rubric.

## 5. Test dataset

Use only synthetic, fictional content:
- 10–20 short audio clips with reference transcripts.
- 10–20 synthetic skin/clinical images with neutral visual descriptions.
- 5–10 generated sample lab reports with known text.
- 10 synthetic encounter transcripts for note generation.
- Include accents/noise only if generated and consent-safe.

Avoid real patient records and identifiable images.

## 6. Quantization comparison

Where the runtime and model support it, compare:
- FP16 or the closest full-precision baseline.
- INT8.
- INT4 / supported 4-bit format.

For each variant, record:
- Model size.
- Load time.
- Peak memory.
- Median and P95 latency.
- Output quality score.
- Schema-valid response rate.

Quantization formats are runtime/model-specific. Do not assume GGUF, MLX, ONNX or another format is interchangeable.

## 7. Suggested benchmark table

Fill with measured values:

| Model / quantization | Task | Model size | Peak memory | Median latency | P95 latency | Quality result |
|---|---|---:|---:|---:|---:|---|
| Model A FP16 | LLM | TBD | TBD | TBD | TBD | TBD |
| Model A INT8 | LLM | TBD | TBD | TBD | TBD | TBD |
| Model A INT4 | LLM | TBD | TBD | TBD | TBD | TBD |
| VLM candidate | Vision | TBD | TBD | TBD | TBD | TBD |
| STT candidate | Audio | TBD | TBD | TBD | TBD | TBD |

## 8. Evaluation rubrics

### Vision description
Score each output:
- 0: unrelated or unusable.
- 1: misses most visible content or invents details.
- 2: partially describes visible content, with notable omissions.
- 3: mostly accurate neutral description.
- 4: accurate, concise, appropriately cautious description.

Track unsupported clinical interpretations separately. A neutral image description must not be scored as a diagnosis.

### Clinical note factuality
For every factual sentence, check:
- Is the fact present in transcript, image observation, OCR output or clinician input?
- Is the source identified?
- Did the model change a patient-reported statement into an established fact?
- Did it invent duration, severity, test results or history?
- Are missing fields explicitly left missing?

### Suggestion quality
Score:
- Relevance to available evidence.
- Whether it is a neutral question rather than a diagnosis.
- Whether it duplicates a previously asked question.
- Whether it makes unsupported assumptions.
- Whether the evidence IDs are correct.

## 9. Optimization sequence

1. Establish a baseline with one model at a time.
2. Reduce input resolution or audio chunk size only after measuring quality impact.
3. Quantize the text model.
4. Benchmark again using the same dataset and prompts.
5. Add bounded queues and request coalescing.
6. Avoid repeated inference on unchanged context.
7. Keep vision sampling low-frequency or user-triggered.
8. Consider model unloading/sequential scheduling if memory pressure is high.
9. Test ONNX or other optimized runtimes only when a compatible export exists.
10. Publish a reproducible benchmark report.

## 10. Reporting template

```text
Date:
Machine:
OS/runtime:
Dataset version:
Model and exact revision:
Quantization:
Prompt/config:
Number of runs:
Warm-up policy:
Median latency:
P95 latency:
Peak memory:
Model size:
Quality results:
Known failure cases:
Conclusion:
```

## 11. What not to claim

Do not claim:
- Medical-grade accuracy.
- Clinical validation.
- Diagnostic performance.
- Regulatory compliance.
- Production-ready on-device performance.
- A percentage improvement without a measured baseline and repeatable experiment.
