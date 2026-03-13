import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_contract_sync_script():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "check_contract_sync.py")],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "CONTRACT_SYNC_OK" in proc.stdout


def test_dataset_lock_verification_script():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "verify_dataset_lock.py")],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "DATASET_LOCK_OK" in proc.stdout


def test_model_gate_thresholds_schema():
    payload = json.loads((REPO_ROOT / "data" / "model_gate_thresholds.json").read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1"
    tasks = payload.get("tasks", {})
    for name in ["ledgar", "ecthr_a", "case_hold"]:
        assert name in tasks
        assert "metric" in tasks[name]
        assert "min" in tasks[name]


def test_checkpoint_manifest_verification_script():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "verify_checkpoint_manifest.py")],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "CHECKPOINT_MANIFEST_OK" in proc.stdout


def test_release_gate_runner_dry_run():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "run_release_gate.py"), "--gate", "pr", "--dry-run"],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "RELEASE_GATE_OK:pr" in proc.stdout
