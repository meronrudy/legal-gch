#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
NEURAL_DIR = REPO_ROOT / "6-processing" / "neural"
if str(NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(NEURAL_DIR))

from dataset_lock import compute_lock_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate dataset lockfile")
    parser.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data")
    parser.add_argument("--fixtures-dir", type=Path, default=REPO_ROOT / "demos" / "fixtures")
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "data" / "dataset_lock.json")
    args = parser.parse_args()

    payload = compute_lock_payload(data_dir=args.data_dir, fixtures_dir=args.fixtures_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"dataset_lock written: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
