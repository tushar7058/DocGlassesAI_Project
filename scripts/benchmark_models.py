"""Reproducible synthetic benchmark runner for DocLens AI providers."""

from __future__ import annotations

import argparse
import platform
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.providers.registry import ProviderRegistry  # noqa: E402
from app.schemas.context import ContextEvidenceItem, ContextSnapshot  # noqa: E402
from app.schemas.evidence import EvidenceSourceType  # noqa: E402

SYNTHETIC_JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
SYNTHETIC_AUDIO = b"\x00\x01" * 1600


def _hardware_inventory() -> dict[str, str]:
    cpu = "unknown"
    mem_gb = "unknown"
    try:
        cpu = subprocess.check_output(
            ["sysctl", "-n", "machdep.cpu.brand_string"], text=True
        ).strip()
        mem_bytes = int(
            subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip()
        )
        mem_gb = f"{mem_bytes / (1024 ** 3):.1f} GB"
    except Exception:
        pass
    return {
        "os": f"{platform.system()} {platform.mac_ver()[0] or platform.release()}",
        "cpu": cpu,
        "memory": mem_gb,
        "python": platform.python_version(),
    }


def _peak_rss_mb() -> float | None:
    try:
        import psutil

        return psutil.Process().memory_info().rss / (1024 * 1024)
    except Exception:
        return None


def _percentile_95(values: list[float]) -> float:
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(0.95 * (len(ordered) - 1)))))
    return ordered[idx]


def _make_snapshot() -> ContextSnapshot:
    ev_audio = uuid4()
    ev_image = uuid4()
    now = datetime.now(UTC)
    return ContextSnapshot(
        encounter_id=uuid4(),
        transcript_items=[
            ContextEvidenceItem(
                evidence_id=ev_audio,
                source_type=EvidenceSourceType.AUDIO_TRANSCRIPT,
                captured_at=now,
                summary="My forearm has been itchy for three days.",
            )
        ],
        image_items=[
            ContextEvidenceItem(
                evidence_id=ev_image,
                source_type=EvidenceSourceType.IMAGE,
                captured_at=now,
                summary="Visible pink patch on forearm.",
            )
        ],
        document_items=[],
        clinician_notes=[],
        active_evidence_ids=[ev_audio, ev_image],
        has_sufficient_context=True,
    )


def benchmark_profile(profile: str, runs: int) -> list[dict[str, str]]:
    settings = Settings(
        model_profile=profile,  # type: ignore[arg-type]
        stt_provider=None,
        vision_provider=None,
        ocr_provider=None,
        llm_provider=None,
    )
    registry = ProviderRegistry(settings)
    snapshot = _make_snapshot()
    rows: list[dict[str, str]] = []

    tasks = [
        ("STT", registry.stt, lambda: registry.stt.transcribe_chunk(SYNTHETIC_AUDIO, 0, 16000, "pcm_s16le")),
        ("Vision", registry.vision, lambda: registry.vision.describe_image(SYNTHETIC_JPEG, "image/jpeg", "webcam_capture")),
        ("OCR", registry.ocr, lambda: registry.ocr.extract_text(SYNTHETIC_JPEG, "image/jpeg")),
        ("LLM (Suggestion)", registry.llm, lambda: registry.llm.generate_follow_up_question(snapshot)),
        ("LLM (Note)", registry.llm, lambda: registry.llm.compose_note(snapshot)),
    ]

    for task_name, provider, fn in tasks:
        if not provider.is_ready():
            rows.append(
                {
                    "profile": profile,
                    "task": task_name,
                    "provider": provider.name,
                    "status": "unavailable",
                    "median_ms": "N/A",
                    "p95_ms": "N/A",
                    "rss_mb": "N/A",
                    "schema_pass": "N/A",
                }
            )
            continue

        latencies_ms: list[float] = []
        passed = 0
        for _ in range(runs):
            t0 = time.perf_counter()
            try:
                out = fn()
                if out is not None:
                    passed += 1
            except Exception:
                pass
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        rss = _peak_rss_mb()
        rows.append(
            {
                "profile": profile,
                "task": task_name,
                "provider": provider.name,
                "status": "ready",
                "median_ms": f"{statistics.median(latencies_ms):.3f}",
                "p95_ms": f"{_percentile_95(latencies_ms):.3f}",
                "rss_mb": f"{rss:.1f}" if rss is not None else "N/A",
                "schema_pass": f"{passed}/{runs}",
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark DocLens AI providers.")
    parser.add_argument(
        "--profiles",
        nargs="+",
        default=["mock", "local", "cloud"],
        choices=["mock", "local", "cloud"],
    )
    parser.add_argument("--runs", type=int, default=10)
    args = parser.parse_args()

    hw = _hardware_inventory()
    print(f"Date: {datetime.now(UTC).isoformat()}")
    print(f"Hardware: {hw['cpu']} | RAM: {hw['memory']} | OS: {hw['os']} | Python: {hw['python']}")
    print(f"Runs per provider: {args.runs}")
    print("")
    print("| Profile | Task | Provider | Status | Median (ms) | P95 (ms) | RSS (MB) | Schema Pass |")
    print("|---|---|---|---|---:|---:|---:|---:|")
    for profile in args.profiles:
        for row in benchmark_profile(profile, args.runs):
            print(
                f"| {row['profile']} | {row['task']} | {row['provider']} | "
                f"{row['status']} | {row['median_ms']} | {row['p95_ms']} | "
                f"{row['rss_mb']} | {row['schema_pass']} |"
            )


if __name__ == "__main__":
    main()
