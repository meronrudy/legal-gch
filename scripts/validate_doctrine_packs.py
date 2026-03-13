#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
NEURAL_DIR = REPO_ROOT / "6-processing" / "neural"
if str(NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(NEURAL_DIR))

from catala_wrapper import CATALA_ERRORS, DOCTRINE_PACKS, CatalaError, CatalaWrapper


IR_FIXTURES = {
    "GENERAL": REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_outcome_eval.json",
    "GDPR_EU": REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_gdpr_confidentiality.json",
    "CONTRACT_NY": REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_limitation.json",
}
SCENARIO_FIXTURE = REPO_ROOT / "demos" / "fixtures" / "scenarios" / "scenario_disclosure.json"


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


async def _run(wrapper: CatalaWrapper, *, require_exec: bool) -> tuple[bool, list[str]]:
    errors: list[str] = []
    scenario = _load_json(SCENARIO_FIXTURE)

    if require_exec and shutil.which(wrapper.catala_executable) is None:
        errors.append(f"CATALA_EXEC_MISSING:{wrapper.catala_executable}")
        return False, errors

    for jurisdiction, fixture in IR_FIXTURES.items():
        if not fixture.exists():
            errors.append(f"MISSING_FIXTURE:{fixture}")
            continue
        ir = _load_json(fixture)
        ir["jurisdiction"] = jurisdiction
        try:
            valid = await wrapper.validate_ir(ir)
            if not valid:
                errors.append(f"VALIDATION_FALSE:{jurisdiction}")
            outcome = await wrapper.compute_outcome(ir, scenario)
            if not isinstance(outcome, dict):
                errors.append(f"OUTCOME_NOT_OBJECT:{jurisdiction}")
            if outcome.get("doctrine_pack_version") != DOCTRINE_PACKS[jurisdiction]["version"]:
                errors.append(f"VERSION_MISMATCH:{jurisdiction}")
            print(f"PACK_OK:{jurisdiction}:validate+interpret")
        except Exception as exc:
            errors.append(f"EXEC_ERROR:{jurisdiction}:{exc}")

    # Deterministic missing-pack assertion
    invalid_ir = _load_json(IR_FIXTURES["GENERAL"])
    invalid_ir["jurisdiction"] = "UNKNOWN_PACK"
    try:
        await wrapper.validate_ir(invalid_ir)
        errors.append("INVALID_PACK_ACCEPTED")
    except CatalaError as exc:
        if exc.error_code != CATALA_ERRORS["input_schema_fail"]:
            errors.append(f"INVALID_PACK_WRONG_ERROR:{exc.error_code}")

    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate doctrine pack contract behavior")
    parser.add_argument("--strict", action="store_true", help="Enable DEMO_STRICT during validation")
    parser.add_argument("--enable-exec", action="store_true", help="Enable Catala executable path")
    parser.add_argument(
        "--require-exec",
        action="store_true",
        help="Require Catala executable availability (recommended for merge/nightly)",
    )
    args = parser.parse_args()

    if args.strict:
        os.environ["DEMO_STRICT"] = "1"
    if args.enable_exec:
        os.environ["CATALA_ENABLE_EXEC"] = "1"

    wrapper = CatalaWrapper()
    ok, errors = asyncio.run(_run(wrapper, require_exec=args.require_exec))
    if not ok:
        for err in errors:
            print(err)
        return 1
    print("DOCTRINE_PACK_VALIDATION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
