#!/usr/bin/env python3
from __future__ import annotations

import base64
import sys
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    errors: list[str] = []
    path = REPO_ROOT / "9-infrastructure" / "kubernetes" / "secrets.yaml"
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    data = payload.get("data", {})
    for key in ["api-key", "secret-token"]:
        value = data.get(key)
        if not value:
            errors.append(f"SECRET_KEY_MISSING:{key}")
            continue
        if "<base64" in str(value):
            errors.append(f"SECRET_PLACEHOLDER_PRESENT:{key}")
            continue
        try:
            base64.b64decode(str(value), validate=True)
        except Exception:
            errors.append(f"SECRET_NOT_BASE64:{key}")

    if errors:
        for err in errors:
            print(err)
        return 1
    print("SECRETS_CONFIG_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
