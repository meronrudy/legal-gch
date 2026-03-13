from pathlib import Path
from typing import Any, Dict

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import (
    attach_fingerprint,
    ensure_neural_path,
    error_payload,
    load_json,
    run_catala_validation,
    validate_ir_schema,
)

ensure_neural_path()
from catala_wrapper import CatalaWrapper


VALID_IR = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_base_confidentiality.json"
INVALID_IR = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_invalid.json"


def run_demo() -> DemoResult:
    valid_ir = load_json(VALID_IR)
    invalid_ir = load_json(INVALID_IR)

    valid_schema, valid_error = validate_ir_schema(valid_ir)
    if not valid_schema:
        return {
            "demo": "catala_validation",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(valid_error, valid_ir),
            "artifacts": {"valid_ir": valid_ir},
        }

    wrapper = CatalaWrapper()
    try:
        valid_ok = run_catala_validation(wrapper, valid_ir)
    except Exception as exc:
        error_summary = error_payload(
            "CATALA_VALIDATE_FAILED",
            "execution",
            "Catala validation failed",
            {"error": str(exc)},
        )
        return {
            "demo": "catala_validation",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error_summary, valid_ir),
            "artifacts": {"valid_ir": valid_ir},
        }

    invalid_schema, invalid_error = validate_ir_schema(invalid_ir)
    invalid_ok = False
    invalid_payload: Dict[str, Any] = {}
    if invalid_schema:
        try:
            invalid_ok = run_catala_validation(wrapper, invalid_ir)
        except Exception as exc:
            invalid_ok = False
            invalid_payload = error_payload(
                "CATALA_VALIDATE_FAILED",
                "execution",
                "Catala validation failed",
                {"error": str(exc)},
            )
    else:
        invalid_payload = invalid_error

    summary: Dict[str, Any] = {
        "semantic_fingerprints": [
            semantic_fingerprint(valid_ir),
            semantic_fingerprint(invalid_ir),
        ],
        "valid_ir_ok": bool(valid_ok),
        "invalid_ir_ok": bool(invalid_ok),
        "invalid_ir_error": attach_fingerprint(invalid_payload, invalid_ir) if invalid_payload else None,
        "valid_ir_hash": hash_payload(valid_ir),
        "invalid_ir_hash": hash_payload(invalid_ir),
    }

    success = bool(valid_ok) and not bool(invalid_ok) and summary["invalid_ir_error"] is not None

    return {
        "demo": "catala_validation",
        "demo_version": "1",
        "success": success,
        "canonical_summary": summary,
        "artifacts": {"valid_ir": valid_ir, "invalid_ir": invalid_ir},
    }
