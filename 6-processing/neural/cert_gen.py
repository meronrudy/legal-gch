"""Certificate generation for IR invariance with Coq verification."""

from __future__ import annotations

import datetime
import hashlib
import json
import logging
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, Tuple

from coq_codec import encode_ir_definitions

logger = logging.getLogger(__name__)

CERT_SCHEMA_VERSION = "2.0"


class CertificateGenerator:
    def __init__(self, coq_dir: str | None = None):
        if coq_dir is None:
            repo_root = Path(__file__).resolve().parents[2]
            coq_dir = str(repo_root / "0-kernel" / "3-proofs")
        self.coq_dir = Path(coq_dir).resolve()

    @staticmethod
    def _strict_mode() -> bool:
        return os.getenv("DEMO_STRICT", "").lower() in {"1", "true", "yes"}

    def generate_certificate(self, ir_json: Dict[str, Any]) -> Dict[str, Any]:
        ir_hash = self._hash_ir(ir_json)
        theorem_name = f"outcome_invariance_for_ir_{ir_hash[:8]}"
        ir_definition = encode_ir_definitions(ir_json, ir_name="specific_ir")
        coq_theorem = self._coq_theorem_code(theorem_name)
        proof_script = self._proof_script()

        coq_code = self._generate_coq_code(ir_definition, theorem_name, proof_script)
        coq_file = f"CertIR_{ir_hash[:8]}.v"
        coq_path = self.coq_dir / coq_file
        coq_path.write_text(coq_code, encoding="utf-8")

        verified, coq_stderr, coq_version = self._run_coqc(coq_file)
        if self._strict_mode() and not verified:
            raise RuntimeError(f"COQ_CERT_FAILED: {coq_stderr.strip()}")

        proof_artifact_hash = "sha256:" + hashlib.sha256(coq_code.encode("utf-8")).hexdigest()
        semantic_fingerprint = self._semantic_fingerprint(ir_json)
        trace_payload = f"{ir_hash}:{proof_artifact_hash}:{verified}"
        verification_trace_id = "trace-" + hashlib.sha256(trace_payload.encode("utf-8")).hexdigest()[:16]

        return {
            "schema_version": CERT_SCHEMA_VERSION,
            "ir": ir_json,
            "ir_hash": ir_hash,
            "semantic_fingerprint": semantic_fingerprint,
            "proof_artifact_hash": proof_artifact_hash,
            "coq_version": coq_version,
            "toolchain_manifest": {
                "coq_dir": str(self.coq_dir),
                "coqc_executable": "coqc",
                "q_args": self._q_args(),
                "strict_mode": self._strict_mode(),
            },
            "verified": verified,
            "verification_trace_id": verification_trace_id,
            "theorem_name": theorem_name,
            "theorem_statement": (
                "For any scenario s and renderer outputs t1,t2 of specific_ir, "
                "evaluation through parser_with_registry [specific_ir] is invariant."
            ),
            "coq_theorem": coq_theorem,
            "proof_script": proof_script,
            "coq_ir_definition": ir_definition,
            "assumptions": [],
            "witnesses": [coq_file],
            "generated_at": datetime.datetime.now(datetime.UTC).isoformat(),
        }

    def _q_args(self) -> list[str]:
        coq_root = self.coq_dir.parents[0]
        core = coq_root / "1-core"
        eval_dir = coq_root / "2-evaluation"
        proofs = coq_root / "3-proofs"
        for required in (core, eval_dir, proofs):
            if not required.exists():
                raise RuntimeError(f"COQ_LOADPATH_MISSING: {required}")
        return [
            "-Q", str(core), "kernel.core",
            "-Q", str(eval_dir), "kernel.evaluation",
            "-Q", str(proofs), "kernel.proofs",
        ]

    def _run_coqc(self, coq_file: str) -> Tuple[bool, str, str]:
        strict = self._strict_mode()
        try:
            q_args = self._q_args()
            result = subprocess.run(
                ["coqc", *q_args, coq_file],
                capture_output=True,
                text=True,
                cwd=str(self.coq_dir),
            )
            version_proc = subprocess.run(
                ["coqc", "-v"],
                capture_output=True,
                text=True,
                cwd=str(self.coq_dir),
            )
            coq_version = version_proc.stdout.strip().splitlines()[0] if version_proc.returncode == 0 else "unknown"
            stderr = result.stderr or result.stdout
            return (result.returncode == 0, stderr, coq_version)
        except FileNotFoundError as exc:
            if strict:
                raise RuntimeError("COQ_EXEC_MISSING") from exc
            logger.warning("coqc missing in non-strict mode")
            return (False, "COQ_EXEC_MISSING", "missing")

    @staticmethod
    def _hash_ir(ir_json: Dict[str, Any]) -> str:
        ir_str = json.dumps(ir_json, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(ir_str.encode("utf-8")).hexdigest()

    @staticmethod
    def _semantic_fingerprint(ir_json: Dict[str, Any]) -> str:
        normalized = json.dumps(ir_json, sort_keys=True, separators=(",", ":"))
        return "sha256:" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def _generate_coq_code(self, ir_definition: str, theorem_name: str, proof_script: str) -> str:
        return f"""
Require Import kernel.core.definitions.NormativeIR.
Require Import kernel.core.definitions.GenericClauses.
Require Import kernel.core.basic.CourtOutcome.
Require Import kernel.core.basic.Scenario.
Require Import kernel.evaluation.Evaluator.
Require Import kernel.evaluation.Invariance.
Require Import Coq.Strings.String.
Require Import Coq.Lists.List.
Import ListNotations.
Open Scope string_scope.

{ir_definition}

{self._coq_theorem_code(theorem_name)}

Proof.
{proof_script}
Qed.
"""

    @staticmethod
    def _coq_theorem_code(theorem_name: str) -> str:
        return f"""
Theorem {theorem_name} :
  forall s t1 t2,
    In t1 (renderer specific_ir) ->
    In t2 (renderer specific_ir) ->
    evaluate_opt (parser_with_registry (specific_ir :: nil) t1) s =
    evaluate_opt (parser_with_registry (specific_ir :: nil) t2) s.
"""

    @staticmethod
    def _proof_script() -> str:
        return """
  intros s t1 t2 H1 H2.
  apply outcome_invariance_head_registry_v2; assumption.
"""


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python cert_gen.py <ir_json_file>")
        raise SystemExit(1)

    with open(sys.argv[1], encoding="utf-8") as f:
        ir = json.load(f)

    generator = CertificateGenerator()
    cert = generator.generate_certificate(ir)
    print(json.dumps(cert, indent=2, sort_keys=True))
