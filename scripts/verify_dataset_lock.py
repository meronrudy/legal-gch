#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
NEURAL_DIR = REPO_ROOT / "6-processing" / "neural"
if str(NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(NEURAL_DIR))

from dataset_lock import verify_lock_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify dataset lockfile")
    parser.add_argument("--lock-file", type=Path, default=REPO_ROOT / "data" / "dataset_lock.json")
    parser.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data")
    parser.add_argument("--fixtures-dir", type=Path, default=REPO_ROOT / "demos" / "fixtures")
    args = parser.parse_args()

    ok, code = verify_lock_file(lock_path=args.lock_file, data_dir=args.data_dir, fixtures_dir=args.fixtures_dir)
    if not ok:
        print(code)
        return 1
    print("DATASET_LOCK_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
