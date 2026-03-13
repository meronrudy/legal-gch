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


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_outcome_eval.json"
SCENARIO_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "scenarios" / "scenario_breach.json"


def run_demo() -> DemoResult:
    base_ir = load_json(IR_FIXTURE)
    scenario = load_json(SCENARIO_FIXTURE)

    valid, error = validate_ir_schema(base_ir)
    if not valid:
        return {
            "demo": "non_equivalence",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, base_ir),
            "artifacts": {"ir": base_ir},
        }

    variant_ir = deepcopy(base_ir)
    if variant_ir.get("atoms"):
        variant_ir["atoms"][0]["modality"] = "MUST_NOT"

    wrapper = CatalaWrapper()
    try:
        outcome_base = run_catala_outcome(wrapper, base_ir, scenario)
        outcome_variant = run_catala_outcome(wrapper, variant_ir, scenario)
    except Exception as exc:
        error_summary = error_payload(
            "OUTCOME_EVAL_FAILED",
            "execution",
            "Outcome evaluation failed",
            {"error": str(exc)},
        )
        return {
            "demo": "non_equivalence",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error_summary, base_ir),
            "artifacts": {"ir": base_ir, "variant": variant_ir},
        }

    base_fp = semantic_fingerprint(base_ir)
    variant_fp = semantic_fingerprint(variant_ir)
    fingerprints_equal = base_fp == variant_fp

    outcome_equal = hash_payload(outcome_base) == hash_payload(outcome_variant)

    summary: Dict[str, Any] = {
        "semantic_fingerprints": [base_fp, variant_fp],
        "semantic_fingerprints_equal": fingerprints_equal,
        "outcomes": [outcome_base, outcome_variant],
        "outcomes_equal": outcome_equal,
        "reason_code": "MODALITY_DELTA",
        "jurisdiction": base_ir.get("jurisdiction"),
    }

    success = not fingerprints_equal and not outcome_equal

    return {
        "demo": "non_equivalence",
        "demo_version": "1",
        "success": success,
        "canonical_summary": summary,
        "artifacts": {"ir": base_ir, "variant": variant_ir, "scenario": scenario},
    }
