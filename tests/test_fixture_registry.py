import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY = REPO_ROOT / "demos" / "fixtures" / "fixture_registry.json"
SCRIPT = REPO_ROOT / "scripts" / "validate_fixture_registry.py"


def test_fixture_registry_schema_and_paths():
    payload = json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1"
    assert payload["minimum_per_jurisdiction"] >= 1
    jurisdictions = payload.get("jurisdictions", {})
    assert set(jurisdictions) == {"GENERAL", "GDPR_EU", "CONTRACT_NY"}

    for _, fixtures in jurisdictions.items():
        assert len(fixtures) >= payload["minimum_per_jurisdiction"]
        for rel in fixtures:
            path = REPO_ROOT / rel
            assert path.exists()


def test_fixture_registry_validator_script():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--strict"],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "FIXTURE_REGISTRY_OK" in proc.stdout
