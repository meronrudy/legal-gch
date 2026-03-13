from copy import deepcopy
from pathlib import Path
from typing import Any, Dict

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, coq_workspace, ensure_neural_path, error_payload, load_json, validate_ir_schema

ensure_neural_path()
from cert_gen import CertificateGenerator
from cert_verify import CertificateVerifier


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_base_confidentiality.json"


def _sanitize_certificate(cert: Dict[str, Any]) -> Dict[str, Any]:
    sanitized = deepcopy(cert)
    sanitized.pop("generated_at", None)
    return sanitized


def run_demo() -> DemoResult:
    ir = load_json(IR_FIXTURE)

    valid, error = validate_ir_schema(ir)
    if not valid:
        return {
            "demo": "coq_certification",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, ir),
            "artifacts": {"ir": ir},
        }

    try:
        with coq_workspace() as coq_dir:
            generator = CertificateGenerator(coq_dir=str(coq_dir))
            cert = generator.generate_certificate(ir)
            verifier = CertificateVerifier(coq_dir=str(coq_dir))
            verified = verifier.verify_certificate(cert)
    except Exception as exc:
        error_summary = error_payload(
            "COQ_CERT_FAILED",
            "execution",
            "Coq certification failed",
            {"error": str(exc)},
        )
        return {
            "demo": "coq_certification",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error_summary, ir),
            "artifacts": {"ir": ir},
        }

    sanitized_cert = _sanitize_certificate(cert)
    summary: Dict[str, Any] = {
        "semantic_fingerprint": semantic_fingerprint(ir),
        "certificate_hash": hash_payload(sanitized_cert),
        "proofs_verified": verified,
        "verification_status": "verified" if verified else "failed",
        "jurisdiction": ir.get("jurisdiction"),
    }

    return {
        "demo": "coq_certification",
        "demo_version": "1",
        "success": verified,
        "canonical_summary": summary,
        "artifacts": {"ir": ir, "certificate": cert},
    }
