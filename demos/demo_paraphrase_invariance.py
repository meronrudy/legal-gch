from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List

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


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_outcome_eval.json"
SCENARIO_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "scenarios" / "scenario_breach.json"
PARAPHRASE_FIXTURES = [
    "notice_a.txt",
    "notice_b.txt",
    "notice_c.txt",
]


def _sanitize_certificate(cert: Dict[str, Any]) -> Dict[str, Any]:
    sanitized = deepcopy(cert)
    sanitized.pop("generated_at", None)
    return sanitized


def _variant_ir(base_ir: Dict[str, Any], label: str) -> Dict[str, Any]:
    variant = deepcopy(base_ir)
    atoms = variant.get("atoms", [])
    if atoms and isinstance(atoms[0], dict):
        atoms[0]["evidence_list"] = [f"fixture:{label}"]
    return variant


def run_demo() -> DemoResult:
    base_ir = load_json(IR_FIXTURE)
    scenario = load_json(SCENARIO_FIXTURE)

    valid, error = validate_ir_schema(base_ir)
    if not valid:
        return {
            "demo": "paraphrase_invariance",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, base_ir),
            "artifacts": {"ir": base_ir},
        }

    wrapper = CatalaWrapper()

    fingerprints: List[str] = []
    outcomes: List[Dict[str, Any]] = []
    outcome_hashes: List[str] = []
    certificate_hashes: List[str] = []
    proofs_verified = True

    with coq_workspace() as coq_dir:
        generator = CertificateGenerator(coq_dir=str(coq_dir))
        verifier = CertificateVerifier(coq_dir=str(coq_dir))

        for label in PARAPHRASE_FIXTURES:
            variant = _variant_ir(base_ir, label)
            fp = semantic_fingerprint(variant)
            fingerprints.append(fp)

            try:
                outcome = run_catala_outcome(wrapper, variant, scenario)
            except Exception as exc:
                error_summary = error_payload(
                    "OUTCOME_EVAL_FAILED",
                    "execution",
                    "Outcome evaluation failed",
                    {"error": str(exc)},
                )
                return {
                    "demo": "paraphrase_invariance",
                    "demo_version": "1",
                    "success": False,
                    "canonical_summary": attach_fingerprint(error_summary, variant),
                    "artifacts": {"ir": variant, "scenario": scenario},
                }

            outcomes.append(outcome)
            outcome_hashes.append(hash_payload(outcome))

            cert = generator.generate_certificate(variant)
            verified = verifier.verify_certificate(cert)
            proofs_verified = proofs_verified and verified
            certificate_hashes.append(hash_payload(_sanitize_certificate(cert)))

    fingerprints_equal = len(set(fingerprints)) == 1
    outcomes_equal = len({hash_payload(o) for o in outcomes}) == 1

    summary: Dict[str, Any] = {
        "semantic_fingerprints": fingerprints,
        "semantic_fingerprints_equal": fingerprints_equal,
        "outcomes": outcomes,
        "outcome_hashes": outcome_hashes,
        "outcomes_equal": outcomes_equal,
        "proofs_verified": proofs_verified,
        "certificate_hashes": certificate_hashes,
        "scenario_pack": "notice_scenarios_v1",
        "jurisdiction": base_ir.get("jurisdiction"),
    }

    success = fingerprints_equal and outcomes_equal and proofs_verified

    return {
        "demo": "paraphrase_invariance",
        "demo_version": "1",
        "success": success,
        "canonical_summary": summary,
        "artifacts": {"ir": base_ir, "scenario": scenario},
    }
