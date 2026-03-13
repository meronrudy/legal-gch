#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SERVICES_DIR = REPO_ROOT / "7-services"
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

from runtime_secrets import REQUIRED_RUNTIME_SECRETS, missing_required_secrets


def main() -> int:
    missing = missing_required_secrets(REQUIRED_RUNTIME_SECRETS)
    if missing:
        print(f"MISSING_REQUIRED_SECRETS:{','.join(sorted(missing))}")
        return 1
    print("REQUIRED_SECRETS_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
