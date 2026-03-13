from __future__ import annotations

import json
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List

from demos.canonical import semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, load_json, validate_ir_schema


REPO_ROOT = Path(__file__).resolve().parents[1]
IR_FIXTURE = REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_outcome_eval.json"
PERF_ARTIFACT = REPO_ROOT / ".benchmarks" / "perf_smoke_latest.json"


def _measure_fingerprint_cost(ir: dict[str, Any], runs: int = 50) -> List[float]:
    timings_ms: List[float] = []
    for _ in range(runs):
        start_ns = time.perf_counter_ns()
        _ = semantic_fingerprint(ir)
        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
        timings_ms.append(elapsed_ms)
    return timings_ms


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = int(round((pct / 100.0) * (len(ordered) - 1)))
    return ordered[idx]


def run_demo() -> DemoResult:
    ir = load_json(IR_FIXTURE)

    valid, error = validate_ir_schema(ir)
    if not valid:
        return {
            "demo": "perf_smoke",
            "demo_version": "2",
            "success": False,
            "canonical_summary": attach_fingerprint(error, ir),
            "artifacts": {"ir": ir},
        }

    timings_ms = _measure_fingerprint_cost(ir, runs=50)
    p50 = _percentile(timings_ms, 50)
    p95 = _percentile(timings_ms, 95)
    mean_ms = statistics.mean(timings_ms)
    throughput_ops_per_sec = (1000.0 / mean_ms) if mean_ms > 0 else 0.0

    thresholds = {
        "p95_ms_max": 5.0,
        "throughput_min_ops_per_sec": 150.0,
    }
    meets_threshold = p95 <= thresholds["p95_ms_max"] and throughput_ops_per_sec >= thresholds["throughput_min_ops_per_sec"]

    summary: Dict[str, Any] = {
        "semantic_fingerprint": semantic_fingerprint(ir),
        "runs": len(timings_ms),
        "latency_ms": {
            "mean": round(mean_ms, 4),
            "p50": round(p50, 4),
            "p95": round(p95, 4),
            "min": round(min(timings_ms), 4),
            "max": round(max(timings_ms), 4),
        },
        "throughput_ops_per_sec": round(throughput_ops_per_sec, 2),
        "thresholds": thresholds,
        "meets_threshold": meets_threshold,
        "deterministic": False,
    }

    PERF_ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    PERF_ARTIFACT.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")

    return {
        "demo": "perf_smoke",
        "demo_version": "2",
        "success": meets_threshold,
        "canonical_summary": summary,
        "artifacts": {
            "ir": ir,
            "artifact_path": str(PERF_ARTIFACT),
            "raw_timings_ms": [round(v, 6) for v in timings_ms],
        },
    }
