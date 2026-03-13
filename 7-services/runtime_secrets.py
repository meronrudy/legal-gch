"""Centralized runtime secrets contract for API/UI services."""

from __future__ import annotations

import os
from typing import Iterable


REQUIRED_RUNTIME_SECRETS = (
    "SECRET_KEY",
    "CERTIFICATE_ENCRYPTION_KEY",
)


def in_test_mode() -> bool:
    return os.getenv("TEST_MODE", "").lower() in {"1", "true", "yes"}


def missing_required_secrets(required: Iterable[str] = REQUIRED_RUNTIME_SECRETS) -> list[str]:
    return [name for name in required if not os.getenv(name)]


def require_runtime_secrets(required: Iterable[str] = REQUIRED_RUNTIME_SECRETS) -> None:
    if in_test_mode():
        return
    missing = missing_required_secrets(required)
    if missing:
        raise RuntimeError(f"MISSING_REQUIRED_SECRETS:{','.join(sorted(missing))}")
