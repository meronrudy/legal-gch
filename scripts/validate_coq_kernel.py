#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
KERNEL_ROOT = REPO_ROOT / "0-kernel"


def _q_args() -> list[str]:
    core = KERNEL_ROOT / "1-core"
    eval_dir = KERNEL_ROOT / "2-evaluation"
    proofs = KERNEL_ROOT / "3-proofs"
    return [
        "-Q",
        str(core),
        "kernel.core",
        "-Q",
        str(eval_dir),
        "kernel.evaluation",
        "-Q",
        str(proofs),
        "kernel.proofs",
    ]


def _compile_sequence() -> list[Path]:
    return [
        KERNEL_ROOT / "1-core" / "basic" / "CourtOutcome.v",
        KERNEL_ROOT / "1-core" / "basic" / "Scenario.v",
        KERNEL_ROOT / "1-core" / "definitions" / "GenericClauses.v",
        KERNEL_ROOT / "1-core" / "definitions" / "NormativeIR.v",
        KERNEL_ROOT / "2-evaluation" / "Evaluator.v",
        KERNEL_ROOT / "2-evaluation" / "Invariance.v",
        KERNEL_ROOT / "3-proofs" / "InvarianceRegression.v",
    ]


def _compile_file(path: Path) -> tuple[bool, str]:
    cmd = ["coqc", *_q_args(), str(path)]
    proc = subprocess.run(
        cmd,
        cwd=str(KERNEL_ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout).strip()
    return True, ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile kernel/evaluation/proof invariance targets")
    parser.add_argument("--strict", action="store_true", help="Fail if coqc is unavailable")
    args = parser.parse_args()

    if shutil.which("coqc") is None:
        if args.strict:
            print("COQ_EXEC_MISSING")
            return 1
        print("COQ_EXEC_MISSING_SKIP")
        return 0

    for source in _compile_sequence():
        ok, error = _compile_file(source)
        if not ok:
            print(f"COQ_COMPILE_FAIL:{source}:{error}")
            return 1
        print(f"COQ_COMPILE_OK:{source}")

    print("COQ_KERNEL_VALIDATION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
