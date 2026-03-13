import json
import os
from pathlib import Path

from demos.canonical import hash_payload
from demos.harness import assert_demo_matches_golden, iter_demos_by_gate, load_manifest, run_demo_by_name


def _compute_manifest_lock(manifest, allow_missing=False):
    repo_root = Path(__file__).resolve().parents[1]
    demo_hashes = {}
    for entry in manifest.get("demos", []):
        if not entry.get("deterministic", True):
            continue
        golden_path = repo_root / entry["golden"]
        if not golden_path.exists():
            if allow_missing:
                continue
            raise FileNotFoundError(f"Missing golden for {entry['name']}: {golden_path}")
        with golden_path.open("r", encoding="utf-8") as f:
            summary = json.load(f)
        demo_hashes[entry["name"]] = hash_payload(summary)
    lock_payload = {
        "manifest_version": str(manifest.get("version")),
        "demo_hashes": demo_hashes,
    }
    lock_payload["suite_hash"] = hash_payload(lock_payload)
    return lock_payload


def test_goldens_match():
    manifest = load_manifest()
    gate = os.getenv("DEMO_GOLDEN_GATE", "pr")
    entries = [entry for entry in iter_demos_by_gate(gate, manifest) if entry.get("deterministic", True)]
    assert entries, f"No demos selected for gate {gate}"
    for entry in entries:
        result = run_demo_by_name(entry["name"])
        assert_demo_matches_golden(entry["name"], result, manifest)


def test_manifest_lock():
    manifest = load_manifest()
    lock_path = Path(__file__).resolve().parents[1] / "demos" / "goldens" / "manifest_lock.json"
    assert lock_path.exists(), "manifest_lock.json missing"
    expected = _compute_manifest_lock(manifest, allow_missing=False)
    actual = json.loads(lock_path.read_text(encoding="utf-8"))
    assert expected == actual, "manifest_lock.json does not match goldens"
