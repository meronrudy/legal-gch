import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_script(script: str):
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / script)],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )


def test_validate_infra_manifests_script():
    proc = _run_script("validate_infra_manifests.py")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "INFRA_MANIFESTS_OK" in proc.stdout


def test_validate_secrets_config_script():
    proc = _run_script("validate_secrets_config.py")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "SECRETS_CONFIG_OK" in proc.stdout


def test_validate_alert_rules_script():
    proc = _run_script("validate_alert_rules.py")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ALERT_RULES_OK" in proc.stdout
