#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate run_manifest.json against gate thresholds")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--fail-on-gate", action="store_true")
    args = parser.parse_args()

    payload = json.loads(args.manifest.read_text(encoding="utf-8"))
    gate = payload.get("gate_results", {})
    overall = bool(gate.get("overall_pass", False))
    tasks = gate.get("tasks", {})

    print(f"overall_pass={overall}")
    for task, result in sorted(tasks.items()):
        print(f"{task}: {json.dumps(result, sort_keys=True)}")

    if args.fail_on_gate and not overall:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
