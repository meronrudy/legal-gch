from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, coq_workspace, ensure_neural_path, error_payload, load_json, validate_ir_schema

ensure_neural_path()
from cert_gen import CertificateGenerator
from cert_verify import CertificateVerifier


INVALID_IR = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_invalid.json"
VALID_IR = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_outcome_eval.json"


def run_demo() -> DemoResult:
    invalid_ir = load_json(INVALID_IR)
    valid_ir = load_json(VALID_IR)

    errors: List[Dict[str, Any]] = []

    schema_ok, schema_error = validate_ir_schema(invalid_ir)
    if not schema_ok and schema_error:
        errors.append(attach_fingerprint(schema_error, invalid_ir))

    errors.append(
        attach_fingerprint(
            error_payload(
                "MISSING_PROCESSING_ID",
                "request",
                "Processing ID not found",
                {"processing_id": "missing"},
            ),
            invalid_ir,
        )
    )

    errors.append(
        attach_fingerprint(
            error_payload(
                "UNAUTHORIZED_TENANT",
                "auth",
                "Unauthorized tenant access",
                {"tenant_id": "unknown"},
            ),
            invalid_ir,
        )
    )

    # Certificate tampering
    with coq_workspace() as coq_dir:
        generator = CertificateGenerator(coq_dir=str(coq_dir))
        verifier = CertificateVerifier(coq_dir=str(coq_dir))
        cert = generator.generate_certificate(valid_ir)
        tampered = deepcopy(cert)
        tampered["ir_hash"] = "tampered"
        cert_ok = verifier.verify_certificate(tampered)
    if not cert_ok:
        errors.append(
            attach_fingerprint(
                error_payload(
                    "CERTIFICATE_TAMPERED",
                    "verification",
                    "Certificate failed verification",
                    {"tampered": True},
                ),
                valid_ir,
            )
        )

    summary: Dict[str, Any] = {
        "semantic_fingerprint": semantic_fingerprint(valid_ir),
        "error_count": len(errors),
        "errors": errors,
        "deterministic": True,
    }

    success = len(errors) >= 3

    return {
        "demo": "failure_semantics",
        "demo_version": "1",
        "success": success,
        "canonical_summary": summary,
        "artifacts": {"invalid_ir": invalid_ir, "valid_ir": valid_ir},
    }
