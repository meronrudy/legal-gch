import subprocess
import sys
import shutil
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_validate_coq_kernel_script_non_strict():
    if shutil.which("coqc") is not None:
        pytest.skip("coqc available; validated by strict CI workflow step")
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "validate_coq_kernel.py")],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    combined = proc.stdout + proc.stderr
    assert "COQ_KERNEL_VALIDATION_OK" in combined or "COQ_EXEC_MISSING_SKIP" in combined
