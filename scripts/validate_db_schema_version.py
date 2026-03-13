#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SERVICES_DIR = REPO_ROOT / "7-services"
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

from database import SCHEMA_COMPONENT_API, SCHEMA_VERSION_API, ensure_schema_version


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate API DB schema version contract.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Kept for CI parity; validation is always strict and fail-fast.",
    )
    parser.parse_args()

    try:
        ensure_schema_version()
    except RuntimeError as exc:
        print(str(exc))
        return 1

    print(f"DB_SCHEMA_VERSION_OK:{SCHEMA_COMPONENT_API}:{SCHEMA_VERSION_API}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
