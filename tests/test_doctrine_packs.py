import subprocess
import sys
import shutil
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_doctrine_pack_validation_contract_mode():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "validate_doctrine_packs.py")],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "DOCTRINE_PACK_VALIDATION_OK" in proc.stdout


def test_doctrine_pack_validation_require_exec_behavior():
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "validate_doctrine_packs.py"),
            "--require-exec",
        ],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    if shutil.which("catala") is None:
        assert proc.returncode != 0
        assert "CATALA_EXEC_MISSING" in (proc.stdout + proc.stderr)
    else:
        assert proc.returncode == 0, proc.stdout + proc.stderr
