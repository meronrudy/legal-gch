#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from demos.utils import ENUMS, validate_ir_schema

DEFAULT_REGISTRY = REPO_ROOT / "demos" / "fixtures" / "fixture_registry.json"


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate doctrine fixture registry coverage and schema.")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY), help="Path to fixture registry json.")
    parser.add_argument("--strict", action="store_true", help="Reserved for CI parity; validation is fail-fast.")
    args = parser.parse_args()

    registry_path = Path(args.registry).resolve()
    if not registry_path.exists():
        print(f"FIXTURE_REGISTRY_MISSING:{registry_path}")
        return 1

    payload = _load_json(registry_path)
    if str(payload.get("schema_version")) != "1":
        print(f"FIXTURE_REGISTRY_SCHEMA_INVALID:{payload.get('schema_version')}")
        return 1

    min_per_jurisdiction = int(payload.get("minimum_per_jurisdiction", 1))
    jurisdictions = payload.get("jurisdictions", {})
    expected = set(ENUMS["jurisdiction"])
    actual = set(jurisdictions.keys()) if isinstance(jurisdictions, dict) else set()
    if actual != expected:
        print(f"FIXTURE_REGISTRY_JURISDICTION_SET_INVALID:expected={sorted(expected)}:actual={sorted(actual)}")
        return 1

    errors: List[str] = []
    seen_paths: set[Path] = set()
    validated_count = 0

    for jurisdiction in sorted(expected):
        entries = jurisdictions.get(jurisdiction, [])
        if not isinstance(entries, list):
            errors.append(f"FIXTURE_REGISTRY_TYPE_INVALID:{jurisdiction}:expected_list")
            continue
        if len(entries) < min_per_jurisdiction:
            errors.append(
                f"FIXTURE_REGISTRY_MIN_COVERAGE_FAIL:{jurisdiction}:count={len(entries)}:min={min_per_jurisdiction}"
            )
        for rel_path in entries:
            fixture_path = (REPO_ROOT / rel_path).resolve()
            if fixture_path in seen_paths:
                errors.append(f"FIXTURE_REGISTRY_DUPLICATE_PATH:{jurisdiction}:{rel_path}")
                continue
            seen_paths.add(fixture_path)
            if not fixture_path.exists():
                errors.append(f"FIXTURE_REGISTRY_PATH_MISSING:{jurisdiction}:{fixture_path}")
                continue

            ir = _load_json(fixture_path)
            valid, detail = validate_ir_schema(ir)
            if not valid:
                errors.append(f"FIXTURE_REGISTRY_SCHEMA_FAIL:{jurisdiction}:{rel_path}:{detail}")
                continue
            if ir.get("jurisdiction") != jurisdiction:
                errors.append(
                    f"FIXTURE_REGISTRY_JURISDICTION_MISMATCH:{rel_path}:expected={jurisdiction}:actual={ir.get('jurisdiction')}"
                )
                continue
            validated_count += 1

    if errors:
        for error in errors:
            print(error)
        return 1

    print(f"FIXTURE_REGISTRY_OK:jurisdictions={len(expected)}:fixtures={validated_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
