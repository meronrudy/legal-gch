from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, coq_workspace, ensure_neural_path, error_payload, load_json, validate_ir_schema

ensure_neural_path()
from cert_gen import CertificateGenerator
from cert_verify import CertificateVerifier


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_outcome_eval.json"


def _sanitize_certificate(cert: Dict[str, Any]) -> Dict[str, Any]:
    sanitized = deepcopy(cert)
    sanitized.pop("generated_at", None)
    return sanitized


def run_demo() -> DemoResult:
    base_ir = load_json(IR_FIXTURE)

    valid, error = validate_ir_schema(base_ir)
    if not valid:
        return {
            "demo": "certificate_reuse",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, base_ir),
            "artifacts": {"ir": base_ir},
        }

    try:
        with coq_workspace() as coq_dir:
            generator = CertificateGenerator(coq_dir=str(coq_dir))
            verifier = CertificateVerifier(coq_dir=str(coq_dir))
            cert = generator.generate_certificate(base_ir)
            verified = verifier.verify_certificate(cert)
    except Exception as exc:
        error_summary = error_payload(
            "CERT_REUSE_FAILED",
            "execution",
            "Certificate generation failed",
            {"error": str(exc)},
        )
        return {
            "demo": "certificate_reuse",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error_summary, base_ir),
            "artifacts": {"ir": base_ir},
        }

    # Semantics-preserving variants
    paraphrase_ir = deepcopy(base_ir)
    if paraphrase_ir.get("atoms"):
        paraphrase_ir["atoms"][0]["evidence_list"] = ["fixture:notice_b"]

    formatting_ir = deepcopy(base_ir)
    if formatting_ir.get("atoms"):
        formatting_ir["atoms"][0]["clauses"] = ["formatting-only"]

    semantic_change_ir = deepcopy(base_ir)
    if semantic_change_ir.get("atoms"):
        semantic_change_ir["atoms"][0]["modality"] = "MUST_NOT"

    base_fp = semantic_fingerprint(base_ir)
    variants = [
        ("paraphrase_variant", paraphrase_ir, "SEMANTIC_EQUIVALENT"),
        ("formatting_variant", formatting_ir, "SEMANTIC_EQUIVALENT"),
        ("semantic_change", semantic_change_ir, "SEMANTIC_MISMATCH"),
    ]

    reuse_decisions: List[Dict[str, Any]] = []
    for name, variant, reason in variants:
        fp = semantic_fingerprint(variant)
        allowed = fp == base_fp
        reuse_decisions.append(
            {
                "variant": name,
                "semantic_fingerprint": fp,
                "allowed": allowed,
                "reason": reason,
            }
        )

    summary: Dict[str, Any] = {
        "semantic_fingerprint": base_fp,
        "certificate_hash": hash_payload(_sanitize_certificate(cert)),
        "proofs_verified": verified,
        "reuse_decisions": reuse_decisions,
    }

    success = verified and reuse_decisions[0]["allowed"] and reuse_decisions[1]["allowed"] and not reuse_decisions[2]["allowed"]

    return {
        "demo": "certificate_reuse",
        "demo_version": "1",
        "success": success,
        "canonical_summary": summary,
        "artifacts": {"ir": base_ir, "certificate": cert},
    }
