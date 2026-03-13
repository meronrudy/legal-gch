from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, load_json, validate_ir_schema


REPO_ROOT = Path(__file__).resolve().parents[1]
IR_FIXTURE = REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_outcome_eval.json"
CHECKPOINT_MANIFEST = REPO_ROOT / "6-processing" / "neural" / "checkpoint_manifest.json"
DATASET_LOCK = REPO_ROOT / "data" / "dataset_lock.json"
RUN_MANIFEST = REPO_ROOT / ".benchmarks" / "lexglue-dryrun" / "run_manifest.json"
SHADOW_ARTIFACT = REPO_ROOT / ".benchmarks" / "neural_shadow_latest.json"
REQUIRED_TASKS = {"ledgar", "ecthr_a", "case_hold"}


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _shadow_metrics() -> tuple[Dict[str, Any], bool]:
    if not CHECKPOINT_MANIFEST.exists():
        return (
            {
                "error_code": "CHECKPOINT_MANIFEST_MISSING",
                "error_class": "environment",
                "message": "Checkpoint manifest is required for neural shadow demo",
                "details": {"path": str(CHECKPOINT_MANIFEST)},
                "deterministic": True,
            },
            False,
        )

    checkpoint_manifest = _read_json(CHECKPOINT_MANIFEST)
    dataset_lock = _read_json(DATASET_LOCK) if DATASET_LOCK.exists() else {}
    run_manifest = _read_json(RUN_MANIFEST) if RUN_MANIFEST.exists() else {}

    models = checkpoint_manifest.get("models", {})
    pinned_models = sorted(models.keys()) if isinstance(models, dict) else []
    pinned_file_count = sum(len(files) for files in models.values()) if isinstance(models, dict) else 0
    has_required_tasks = REQUIRED_TASKS.issubset(set(task.split("/")[-1] for task in pinned_models))

    gate_results = run_manifest.get("gate_results", {})
    gate_tasks = gate_results.get("tasks", {}) if isinstance(gate_results, dict) else {}
    evaluated_tasks = [name for name, entry in gate_tasks.items() if entry.get("status") == "pass"]

    summary: Dict[str, Any] = {
        "checkpoint_manifest_schema_version": str(checkpoint_manifest.get("schema_version", "missing")),
        "checkpoint_manifest_hash": hash_payload(checkpoint_manifest),
        "dataset_lock_schema_version": str(dataset_lock.get("schema_version", "missing")),
        "dataset_lock_hash": hash_payload(dataset_lock) if dataset_lock else "missing",
        "run_manifest_present": RUN_MANIFEST.exists(),
        "pinned_models": pinned_models,
        "pinned_model_count": len(pinned_models),
        "pinned_file_count": pinned_file_count,
        "required_shadow_tasks": sorted(REQUIRED_TASKS),
        "required_shadow_tasks_present": has_required_tasks,
        "evaluated_task_count": len(evaluated_tasks),
        "evaluated_tasks": sorted(evaluated_tasks),
        "gate_overall_pass": bool(gate_results.get("overall_pass")) if isinstance(gate_results, dict) else False,
        "shadow_mode": "artifact_validated",
    }
    success = (
        summary["checkpoint_manifest_schema_version"] == "1"
        and summary["dataset_lock_schema_version"] == "1"
        and summary["pinned_model_count"] >= 3
        and summary["required_shadow_tasks_present"] is True
    )
    return summary, success


def run_demo() -> DemoResult:
    ir = load_json(IR_FIXTURE)

    valid, error = validate_ir_schema(ir)
    if not valid:
        return {
            "demo": "neural_shadow",
            "demo_version": "2",
            "success": False,
            "canonical_summary": attach_fingerprint(error, ir),
            "artifacts": {"ir": ir},
        }

    summary, success = _shadow_metrics()
    summary["semantic_fingerprint"] = semantic_fingerprint(ir)
    summary["deterministic"] = True

    SHADOW_ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    SHADOW_ARTIFACT.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")

    return {
        "demo": "neural_shadow",
        "demo_version": "2",
        "success": success,
        "canonical_summary": summary,
        "artifacts": {
            "ir": ir,
            "artifact_path": str(SHADOW_ARTIFACT),
            "checkpoint_manifest": str(CHECKPOINT_MANIFEST),
            "run_manifest": str(RUN_MANIFEST),
        },
    }
