import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = REPO_ROOT / "6-processing" / "neural" / "certificate_compatibility_matrix.json"
SCRIPT = REPO_ROOT / "scripts" / "verify_certificate_compatibility.py"


def test_certificate_compat_matrix_schema_and_paths():
    payload = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1"
    fixtures = payload.get("fixtures", [])
    assert fixtures
    for entry in fixtures:
        assert "name" in entry
        assert "path" in entry
        assert "expected_schema_supported" in entry
        assert "expected_verified" in entry
        assert (REPO_ROOT / entry["path"]).exists()


def test_certificate_compatibility_script():
    if shutil.which("coqc") is None:
        pytest.skip("coqc not installed; compatibility sweep requires Coq verification")

    env = os.environ.copy()
    env.setdefault("TEST_MODE", "true")
    env.setdefault("CERTIFICATE_ENCRYPTION_KEY", "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--strict"],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        env=env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "CERT_COMPAT_OK" in proc.stdout
