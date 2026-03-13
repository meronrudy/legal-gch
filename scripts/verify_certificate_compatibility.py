#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List


REPO_ROOT = Path(__file__).resolve().parents[1]
NEURAL_DIR = REPO_ROOT / "6-processing" / "neural"
if str(NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(NEURAL_DIR))

from cert_gen import CERT_SCHEMA_VERSION
from cert_verify import CertificateVerifier

DEFAULT_MATRIX = REPO_ROOT / "6-processing" / "neural" / "certificate_compatibility_matrix.json"
TEST_KEY = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _unwrap_certificate(payload: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(payload, dict) and isinstance(payload.get("certificate"), dict):
        return payload["certificate"]
    return payload


def _schema_supported(version: str, supported: List[str]) -> bool:
    return str(version) in {str(item) for item in supported}


def main() -> int:
    parser = argparse.ArgumentParser(description="Backward compatibility sweep for certificate fixtures.")
    parser.add_argument("--matrix", default=str(DEFAULT_MATRIX), help="Path to certificate compatibility matrix JSON.")
    parser.add_argument("--strict", action="store_true", help="Reserved for CI parity; validation always fail-fast.")
    args = parser.parse_args()

    matrix_path = Path(args.matrix).resolve()
    if not matrix_path.exists():
        print(f"CERT_COMPAT_MATRIX_MISSING:{matrix_path}")
        return 1

    if not os.getenv("CERTIFICATE_ENCRYPTION_KEY"):
        os.environ["CERTIFICATE_ENCRYPTION_KEY"] = TEST_KEY
    if not os.getenv("TEST_MODE"):
        os.environ["TEST_MODE"] = "true"

    matrix = _load_json(matrix_path)
    if str(matrix.get("schema_version")) != "1":
        print(f"CERT_COMPAT_MATRIX_SCHEMA_INVALID:{matrix.get('schema_version')}")
        return 1

    supported_versions = [str(item) for item in matrix.get("supported_schema_versions", [])]
    if str(CERT_SCHEMA_VERSION) not in supported_versions:
        print(f"CERT_COMPAT_CURRENT_SCHEMA_UNDECLARED:{CERT_SCHEMA_VERSION}")
        return 1

    verifier = CertificateVerifier()
    errors: List[str] = []
    fixtures = matrix.get("fixtures", [])
    if not isinstance(fixtures, list) or not fixtures:
        print("CERT_COMPAT_FIXTURES_EMPTY")
        return 1

    for entry in fixtures:
        name = str(entry.get("name", "unknown"))
        rel_path = str(entry.get("path", ""))
        if not rel_path:
            errors.append(f"CERT_COMPAT_ENTRY_PATH_MISSING:{name}")
            continue
        fixture_path = (REPO_ROOT / rel_path).resolve()
        if not fixture_path.exists():
            errors.append(f"CERT_COMPAT_FIXTURE_MISSING:{name}:{fixture_path}")
            continue

        payload = _load_json(fixture_path)
        cert = _unwrap_certificate(payload)
        actual_schema = str(cert.get("schema_version"))
        actual_supported = _schema_supported(actual_schema, supported_versions)
        expected_supported = bool(entry.get("expected_schema_supported", False))
        if actual_supported != expected_supported:
            errors.append(
                f"CERT_COMPAT_SCHEMA_EXPECTATION_MISMATCH:{name}:actual={actual_supported}:expected={expected_supported}:schema={actual_schema}"
            )

        verified = verifier.verify_certificate(payload)
        expected_verified = bool(entry.get("expected_verified", False))
        if verified != expected_verified:
            errors.append(
                f"CERT_COMPAT_VERIFY_MISMATCH:{name}:actual={verified}:expected={expected_verified}"
            )

        status = "PASS" if verified == expected_verified and actual_supported == expected_supported else "FAIL"
        print(
            f"CERT_COMPAT_{status}:{name}:schema={actual_schema}:supported={actual_supported}:verified={verified}"
        )

    if errors:
        for error in errors:
            print(error)
        return 1

    print(f"CERT_COMPAT_OK:fixtures={len(fixtures)}:current_schema={CERT_SCHEMA_VERSION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
