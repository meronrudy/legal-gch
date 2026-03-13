from pathlib import Path
from typing import Any, Dict

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import (
    attach_fingerprint,
    ensure_neural_path,
    error_payload,
    load_json,
    run_catala_outcome,
    validate_ir_schema,
)

ensure_neural_path()
from catala_wrapper import CatalaWrapper


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_outcome_eval.json"
SCENARIO_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "scenarios" / "scenario_breach.json"


def run_demo() -> DemoResult:
    ir = load_json(IR_FIXTURE)
    scenario = load_json(SCENARIO_FIXTURE)

    valid, error = validate_ir_schema(ir)
    if not valid:
        return {
            "demo": "outcome_eval",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, ir),
            "artifacts": {"ir": ir, "scenario": scenario},
        }

    wrapper = CatalaWrapper()
    try:
        outcome = run_catala_outcome(wrapper, ir, scenario)
    except Exception as exc:
        error_summary = error_payload(
            "OUTCOME_EVAL_FAILED",
            "execution",
            "Outcome evaluation failed",
            {"error": str(exc)},
        )
        return {
            "demo": "outcome_eval",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error_summary, ir),
            "artifacts": {"ir": ir, "scenario": scenario},
        }

    summary: Dict[str, Any] = {
        "semantic_fingerprint": semantic_fingerprint(ir),
        "outcome_hash": hash_payload(outcome),
        "outcome": outcome,
    }

    return {
        "demo": "outcome_eval",
        "demo_version": "1",
        "success": True,
        "canonical_summary": summary,
        "artifacts": {"ir": ir, "scenario": scenario, "outcome": outcome},
    }
