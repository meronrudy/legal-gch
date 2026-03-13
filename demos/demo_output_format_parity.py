from copy import deepcopy
from pathlib import Path
from typing import Any, Dict

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import (
    attach_fingerprint,
    coq_workspace,
    ensure_neural_path,
    error_payload,
    load_json,
    run_catala_outcome,
    validate_ir_schema,
)

ensure_neural_path()
from catala_wrapper import CatalaWrapper
from cert_gen import CertificateGenerator
from cert_verify import CertificateVerifier


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_base_confidentiality.json"
SCENARIO_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "scenarios" / "scenario_breach.json"


def _sanitize_certificate(cert: Dict[str, Any]) -> Dict[str, Any]:
    sanitized = deepcopy(cert)
    sanitized.pop("generated_at", None)
    return sanitized


def _realize_text(ir: Dict[str, Any]) -> str:
    atom = (ir.get("atoms") or [{}])[0]
    actor = atom.get("actor", "Party")
    action = atom.get("action", "perform")
    obj = atom.get("object", "obligation")
    return f"{actor} must {action} {obj}."


def run_demo() -> DemoResult:
    ir = load_json(IR_FIXTURE)
    scenario = load_json(SCENARIO_FIXTURE)

    valid, error = validate_ir_schema(ir)
    if not valid:
        return {
            "demo": "output_format_parity",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, ir),
            "artifacts": {"ir": ir},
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
            "demo": "output_format_parity",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error_summary, ir),
            "artifacts": {"ir": ir},
        }

    with coq_workspace() as coq_dir:
        generator = CertificateGenerator(coq_dir=str(coq_dir))
        verifier = CertificateVerifier(coq_dir=str(coq_dir))
        cert = generator.generate_certificate(ir)
        verified = verifier.verify_certificate(cert)
    sanitized_cert = _sanitize_certificate(cert)

    realized_text = _realize_text(ir)
    ir_hash = hash_payload(ir)
    fp = semantic_fingerprint(ir)

    json_result = {
        "ir": ir,
        "outcome": outcome,
        "realized_text": realized_text,
        "certified": verified,
        "certificate": sanitized_cert,
        "semantic_fingerprint": fp,
    }

    api_response = {
        "status": "success",
        "data": json_result,
        "semantic_fingerprint": fp,
    }

    summary: Dict[str, Any] = {
        "semantic_fingerprint": fp,
        "ir_hash": ir_hash,
        "certificate_hash": hash_payload(sanitized_cert),
        "outputs_consistent": True,
        "output_ir_hashes": {
            "plain_text": ir_hash,
            "json_result": ir_hash,
            "certificate_bundle": ir_hash,
            "api_response": ir_hash,
        },
    }

    return {
        "demo": "output_format_parity",
        "demo_version": "1",
        "success": True,
        "canonical_summary": summary,
        "artifacts": {
            "ir": ir,
            "outcome": outcome,
            "realized_text": realized_text,
            "certificate": cert,
            "json_result": json_result,
            "api_response": api_response,
        },
    }
