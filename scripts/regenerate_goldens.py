import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demos.canonical import hash_payload
from demos.harness import (
    get_demo_entry,
    iter_demos_by_gate,
    iter_demos_by_lane,
    load_manifest,
    missing_required_tools,
    run_demo_by_name,
    write_golden,
)
from demos.utils import attach_fingerprint, error_payload, strict_mode


def _missing_tools_result(entry: Dict[str, Any], missing: list[str]) -> Dict[str, Any]:
    summary = error_payload(
        "MISSING_TOOL",
        "environment",
        "Required tool(s) missing",
        {"missing_tools": missing},
    )
    summary = attach_fingerprint(summary, {"demo": entry.get("name"), "missing_tools": missing})
    return {
        "demo": entry.get("name"),
        "demo_version": entry.get("demo_version", "1"),
        "success": False,
        "canonical_summary": summary,
        "artifacts": {"missing_tools": missing},
    }


def _compute_manifest_lock(manifest: Dict[str, Any], allow_missing: bool = False) -> Dict[str, Any]:
    repo_root = Path(__file__).resolve().parents[1]
    demo_hashes: Dict[str, str] = {}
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
    suite_hash = hash_payload(lock_payload)
    lock_payload["suite_hash"] = suite_hash
    return lock_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate demo goldens")
    parser.add_argument("--gate", choices=["pr", "merge", "nightly"], default=None)
    parser.add_argument("--lane", choices=["A", "B", "C", "D"], default=None)
    parser.add_argument("--include-nondeterministic", action="store_true")
    parser.add_argument("--allow-missing", action="store_true")
    args = parser.parse_args()

    manifest = load_manifest()
    entries: List[Dict[str, Any]]
    if args.lane:
        entries = list(iter_demos_by_lane(args.lane, manifest))
    elif args.gate:
        entries = list(iter_demos_by_gate(args.gate, manifest))
    else:
        entries = list(manifest.get("demos", []))

    if not args.include_nondeterministic:
        entries = [entry for entry in entries if entry.get("deterministic", True)]

    for entry in entries:
        missing = missing_required_tools(entry)
        if missing and strict_mode():
            raise RuntimeError(f"Missing tools for {entry['name']}: {missing}")
        result = run_demo_by_name(entry["name"])
        write_golden(entry["name"], result, manifest)
        print(f"[GOLDEN] {entry['name']}")

    lock_payload = _compute_manifest_lock(manifest, allow_missing=args.allow_missing)
    lock_path = Path(__file__).resolve().parents[1] / "demos" / "goldens" / "manifest_lock.json"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("w", encoding="utf-8") as f:
        json.dump(lock_payload, f, indent=2, sort_keys=True)

    print(f"[LOCK] {lock_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
