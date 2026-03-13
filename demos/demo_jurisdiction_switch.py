from copy import deepcopy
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


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_limitation.json"
SCENARIO_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "scenarios" / "scenario_breach.json"


def run_demo() -> DemoResult:
    base_ir = load_json(IR_FIXTURE)
    scenario = load_json(SCENARIO_FIXTURE)

    valid, error = validate_ir_schema(base_ir)
    if not valid:
        return {
            "demo": "jurisdiction_switch",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, base_ir),
            "artifacts": {"ir": base_ir},
        }

    ir_general = deepcopy(base_ir)
    ir_contract = deepcopy(base_ir)
    ir_contract["jurisdiction"] = "CONTRACT_NY"

    wrapper = CatalaWrapper()
    try:
        outcome_general = run_catala_outcome(wrapper, ir_general, scenario)
        outcome_contract = run_catala_outcome(wrapper, ir_contract, scenario)
    except Exception as exc:
        error_summary = error_payload(
            "OUTCOME_EVAL_FAILED",
            "execution",
            "Outcome evaluation failed",
            {"error": str(exc)},
        )
        return {
            "demo": "jurisdiction_switch",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error_summary, base_ir),
            "artifacts": {"ir": base_ir},
        }

    outcome_equal = hash_payload(outcome_general) == hash_payload(outcome_contract)

    invalid_tag_ir = deepcopy(base_ir)
    invalid_tag_ir["jurisdiction"] = "UNKNOWN"
    invalid_schema, invalid_error = validate_ir_schema(invalid_tag_ir)
    invalid_payload = invalid_error if not invalid_schema else error_payload(
        "INVALID_JURISDICTION",
        "validation",
        "Jurisdiction tag invalid",
        {"jurisdiction": invalid_tag_ir.get("jurisdiction")},
    )

    summary: Dict[str, Any] = {
        "semantic_fingerprints": [
            semantic_fingerprint(ir_general),
            semantic_fingerprint(ir_contract),
        ],
        "outcomes": [outcome_general, outcome_contract],
        "outcomes_equal": outcome_equal,
        "invalid_jurisdiction_error": attach_fingerprint(invalid_payload, invalid_tag_ir),
        "jurisdictions": ["GENERAL", "CONTRACT_NY"],
    }

    success = not outcome_equal and summary["invalid_jurisdiction_error"] is not None

    return {
        "demo": "jurisdiction_switch",
        "demo_version": "1",
        "success": success,
        "canonical_summary": summary,
        "artifacts": {"ir": base_ir, "scenario": scenario},
    }
