import os
import sqlite3
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "validate_db_schema_version.py"


def _run_validator(database_url: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--strict"],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        env=env,
    )


def test_db_schema_version_validator_ok(tmp_path: Path):
    db_path = tmp_path / "schema_ok.db"
    proc = _run_validator(f"sqlite:///{db_path}")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "DB_SCHEMA_VERSION_OK:api_persistence:1" in proc.stdout


def test_db_schema_version_validator_detects_mismatch(tmp_path: Path):
    db_path = tmp_path / "schema_mismatch.db"
    db_url = f"sqlite:///{db_path}"

    init_proc = _run_validator(db_url)
    assert init_proc.returncode == 0, init_proc.stdout + init_proc.stderr

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "UPDATE schema_versions SET version = ? WHERE component = ?",
            ("0", "api_persistence"),
        )
        conn.commit()
    finally:
        conn.close()

    mismatch_proc = _run_validator(db_url)
    assert mismatch_proc.returncode != 0
    assert "DB_SCHEMA_VERSION_MISMATCH:api_persistence:0!=1" in mismatch_proc.stdout
