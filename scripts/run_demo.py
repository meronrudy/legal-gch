import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demos.harness import get_demo_entry, load_manifest, missing_required_tools, run_demo_by_name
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
    parser = argparse.ArgumentParser(description="Run a deterministic demo")
    parser.add_argument("--demo", required=True, help="Demo name from manifest")
    parser.add_argument(
        "--emit",
        choices=["full", "summary"],
        default="full",
        help="Emit full result or canonical summary only",
    )
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args()

    manifest = load_manifest()
    entry = get_demo_entry(args.demo, manifest)
    missing = missing_required_tools(entry)

    if missing and strict_mode():
        result = _missing_tools_result(entry, missing)
    else:
        result = run_demo_by_name(args.demo)
        if missing:
            result["artifacts"]["missing_tools"] = missing

    payload: Any = result if args.emit == "full" else result["canonical_summary"]
    if args.pretty:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(json.dumps(payload, sort_keys=True))

    return 0 if result["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
