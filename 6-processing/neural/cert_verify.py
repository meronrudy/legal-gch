"""Certificate verification script."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

from cryptography.fernet import Fernet

from cert_gen import CERT_SCHEMA_VERSION
from coq_codec import encode_ir_definitions

logger = logging.getLogger(__name__)

REQUIRED_CERT_FIELDS = {
    "schema_version",
    "ir",
    "ir_hash",
    "semantic_fingerprint",
    "proof_artifact_hash",
    "coq_version",
    "toolchain_manifest",
    "verified",
    "verification_trace_id",
}


def _strict_mode() -> bool:
    return os.getenv("DEMO_STRICT", "").lower() in {"1", "true", "yes"}


def _test_mode() -> bool:
    return os.getenv("TEST_MODE", "").lower() in {"1", "true", "yes"}


def _cipher() -> Fernet:
    env_key = os.getenv("CERTIFICATE_ENCRYPTION_KEY", "")
    if not env_key:
        if _test_mode():
            env_key = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="
        else:
            raise RuntimeError("CERTIFICATE_ENCRYPTION_KEY_MISSING")

    try:
        raw = base64.urlsafe_b64decode(env_key.encode("utf-8"))
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError("CERTIFICATE_ENCRYPTION_KEY_INVALID_BASE64") from exc

    if len(raw) != 32:
        raise RuntimeError("CERTIFICATE_ENCRYPTION_KEY_INVALID_LENGTH")
    return Fernet(base64.urlsafe_b64encode(raw))


def encrypt_certificate(certificate: Dict[str, Any]) -> str:
    """Encrypt a certificate for secure storage."""
    return _cipher().encrypt(json.dumps(certificate, sort_keys=True).encode("utf-8")).decode("utf-8")


def decrypt_certificate(encrypted: str) -> Dict[str, Any]:
    """Decrypt a certificate."""
    payload = _cipher().decrypt(encrypted.encode("utf-8")).decode("utf-8")
    return json.loads(payload)


class CertificateVerifier:
    def __init__(self, coq_dir: str | None = None):
        if coq_dir is None:
            repo_root = Path(__file__).resolve().parents[2]
            coq_dir = str(repo_root / "0-kernel" / "3-proofs")
        self.coq_dir = Path(coq_dir).resolve()

    def verify_certificate(self, certificate: Dict[str, Any] | str) -> bool:
        logger.info("Starting certificate verification")
        if isinstance(certificate, str):
            certificate = decrypt_certificate(certificate)

        cert_data = certificate.get("certificate") if isinstance(certificate, dict) and "certificate" in certificate else certificate
        if not isinstance(cert_data, dict):
            logger.warning("Certificate payload is invalid")
            return False
        if not self._validate_schema(cert_data):
            return False

        ir = cert_data["ir"]
        if self._hash_ir(ir) != cert_data["ir_hash"]:
            logger.warning("IR hash mismatch in certificate")
            return False
        if self._semantic_fingerprint(ir) != cert_data["semantic_fingerprint"]:
            logger.warning("IR semantic fingerprint mismatch")
            return False

        coq_code = self._reconstruct_coq_code(cert_data)
        computed_artifact_hash = "sha256:" + hashlib.sha256(coq_code.encode("utf-8")).hexdigest()
        if computed_artifact_hash != cert_data["proof_artifact_hash"]:
            logger.warning("Proof artifact hash mismatch")
            return False

        with tempfile.NamedTemporaryFile(mode="w", suffix=".v", delete=False, dir=str(self.coq_dir)) as tmpf:
            tmpf.write(coq_code)
            temp_filename = Path(tmpf.name).name

        try:
            q_args = self._q_args()
            result = subprocess.run(
                ["coqc", *q_args, temp_filename],
                capture_output=True,
                text=True,
                cwd=str(self.coq_dir),
            )
            if result.returncode != 0:
                logger.warning("Coq verification failed for certificate: %s", (result.stderr or result.stdout).strip())
                return False
            return True
        except FileNotFoundError:
            if _strict_mode():
                logger.warning("coqc executable missing in strict mode")
            return False
        finally:
            try:
                stem = Path(temp_filename).stem
                for ext in [".v", ".vo", ".vos", ".vok", ".glob", ".aux"]:
                    (self.coq_dir / f"{stem}{ext}").unlink(missing_ok=True)
            except Exception:
                pass

    def _validate_schema(self, cert_data: Dict[str, Any]) -> bool:
        missing = REQUIRED_CERT_FIELDS - set(cert_data.keys())
        if missing:
            logger.warning("Certificate missing required fields: %s", sorted(missing))
            return False
        if str(cert_data.get("schema_version")) != CERT_SCHEMA_VERSION:
            logger.warning(
                "Certificate schema mismatch. expected=%s actual=%s",
                CERT_SCHEMA_VERSION,
                cert_data.get("schema_version"),
            )
            return False
        if not isinstance(cert_data.get("toolchain_manifest"), dict):
            logger.warning("toolchain_manifest must be an object")
            return False
        return True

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

    @staticmethod
    def _hash_ir(ir_json: Dict[str, Any]) -> str:
        ir_str = json.dumps(ir_json, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(ir_str.encode("utf-8")).hexdigest()

    @staticmethod
    def _semantic_fingerprint(ir_json: Dict[str, Any]) -> str:
        ir_str = json.dumps(ir_json, sort_keys=True, separators=(",", ":"))
        return "sha256:" + hashlib.sha256(ir_str.encode("utf-8")).hexdigest()

    def _reconstruct_coq_code(self, cert_data: Dict[str, Any]) -> str:
        theorem_name = cert_data.get("theorem_name", "outcome_invariance_for_ir")
        theorem_code = cert_data.get("coq_theorem")
        proof_script = cert_data.get("proof_script", "")
        ir_definition = cert_data.get("coq_ir_definition") or encode_ir_definitions(cert_data["ir"], ir_name="specific_ir")
        if not theorem_code:
            theorem_code = f"""
Theorem {theorem_name} :
  forall s t1 t2,
    In t1 (renderer specific_ir) ->
    In t2 (renderer specific_ir) ->
    evaluate_opt (parser_with_registry (specific_ir :: nil) t1) s =
    evaluate_opt (parser_with_registry (specific_ir :: nil) t2) s.
"""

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

{theorem_code}

Proof.
{proof_script}
Qed.
"""


def verify_certificate(certificate: Dict[str, Any]) -> bool:
    verifier = CertificateVerifier()
    return verifier.verify_certificate(certificate)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python cert_verify.py <certificate_json_file>")
        sys.exit(1)

    with open(sys.argv[1], encoding="utf-8") as f:
        cert = json.load(f)

    verifier = CertificateVerifier()
    valid = verifier.verify_certificate(cert)
    print("Certificate valid:", valid)
