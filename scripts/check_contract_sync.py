#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _check_docs_references(errors: list[str]) -> None:
    rfc = REPO_ROOT / "docs" / "RFC-0001-Coq-Certified-Legal-AI-Master-Spec.md"
    todo = REPO_ROOT / "docs" / "Remaining-Implementation-TODO.md"
    governance = REPO_ROOT / "docs" / "Golden-Governance.md"
    release_runbook = REPO_ROOT / "docs" / "Release-Candidate-Runbook.md"
    for path in [rfc, todo, governance, release_runbook]:
        if not path.exists():
            errors.append(f"DOC_MISSING: {path}")
            return

    rfc_text = rfc.read_text(encoding="utf-8")
    required_refs = [
        "demos/endpoint_matrix.json",
        "demos/manifest.json",
        ".github/workflows/ci-cd.yml",
    ]
    for ref in required_refs:
        if ref not in rfc_text:
            errors.append(f"RFC_MISSING_REFERENCE: {ref}")

    runbook_text = release_runbook.read_text(encoding="utf-8")
    required_runbook_refs = [
        "scripts/run_release_gate.py",
        "scripts/run_all_demos.py",
        "scripts/validate_db_schema_version.py",
        "scripts/verify_certificate_compatibility.py",
        "scripts/validate_fixture_registry.py",
        "scripts/verify_determinism.py",
    ]
    for ref in required_runbook_refs:
        if ref not in runbook_text:
            errors.append(f"RUNBOOK_MISSING_REFERENCE: {ref}")


def _check_manifest_vs_endpoint_matrix(errors: list[str]) -> None:
    manifest = _load_json(REPO_ROOT / "demos" / "manifest.json")
    endpoint_matrix = _load_json(REPO_ROOT / "demos" / "endpoint_matrix.json")
    manifest_demos = {entry["name"] for entry in manifest.get("demos", [])}

    for route, demos in endpoint_matrix.get("routes", {}).items():
        if not isinstance(demos, list) or not demos:
            errors.append(f"ENDPOINT_MATRIX_EMPTY: {route}")
            continue
        for demo in demos:
            if demo not in manifest_demos:
                errors.append(f"ENDPOINT_MATRIX_UNKNOWN_DEMO: {route} -> {demo}")


def _check_manifest_goldens(errors: list[str]) -> None:
    manifest = _load_json(REPO_ROOT / "demos" / "manifest.json")
    for entry in manifest.get("demos", []):
        if not entry.get("deterministic", True):
            continue
        golden = REPO_ROOT / entry["golden"]
        if not golden.exists():
            errors.append(f"GOLDEN_MISSING: {entry['name']} -> {golden}")
    lock_path = REPO_ROOT / "demos" / "goldens" / "manifest_lock.json"
    if not lock_path.exists():
        errors.append(f"MANIFEST_LOCK_MISSING: {lock_path}")


def main() -> int:
    errors: list[str] = []
    _check_docs_references(errors)
    _check_manifest_vs_endpoint_matrix(errors)
    _check_manifest_goldens(errors)

    if errors:
        for item in errors:
            print(item)
        return 1
    print("CONTRACT_SYNC_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
