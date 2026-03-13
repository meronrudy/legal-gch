import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demos.harness import (
    iter_demos_by_gate,
    iter_demos_by_lane,
    load_manifest,
    missing_required_tools,
    run_demo_by_name,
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Run demo suite")
    parser.add_argument("--gate", choices=["pr", "merge", "nightly"], default=None)
    parser.add_argument("--lane", choices=["A", "B", "C", "D"], default=None)
    parser.add_argument("--include-nondeterministic", action="store_true")
    args = parser.parse_args()

    manifest = load_manifest()
    entries: List[Dict[str, Any]]
    if args.lane:
        entries = list(iter_demos_by_lane(args.lane, manifest))
    else:
        gate = args.gate or "pr"
        entries = list(iter_demos_by_gate(gate, manifest))

    if not args.include_nondeterministic:
        entries = [entry for entry in entries if entry.get("deterministic", True)]

    failures = 0
    for entry in entries:
        missing = missing_required_tools(entry)
        if missing and strict_mode():
            result = _missing_tools_result(entry, missing)
        else:
            result = run_demo_by_name(entry["name"])
        if not result["success"]:
            failures += 1
            print(f"[FAIL] {entry['name']}")
        else:
            print(f"[PASS] {entry['name']}")

    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
