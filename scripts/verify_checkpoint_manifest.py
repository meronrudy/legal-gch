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

from checkpoint_integrity import CheckpointIntegrityError, generate_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify checkpoint manifest against model files")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=REPO_ROOT / "6-processing" / "neural" / "checkpoint_manifest.json",
    )
    parser.add_argument(
        "--models-root",
        type=Path,
        default=REPO_ROOT / "6-processing" / "neural" / "models",
    )
    parser.add_argument(
        "--require-non-empty",
        action="store_true",
        help="Fail if the manifest contains zero pinned models.",
    )
    args = parser.parse_args()

    if not args.manifest.exists():
        print(f"CHECKPOINT_MANIFEST_MISSING:{args.manifest}")
        return 1

    payload = json.loads(args.manifest.read_text(encoding="utf-8"))
    models = payload.get("models")
    if not isinstance(models, dict):
        print("CHECKPOINT_MANIFEST_INVALID:models_not_object")
        return 1
    if args.require_non_empty and not models:
        print("CHECKPOINT_MANIFEST_EMPTY")
        return 1

    entries = sorted(models.keys())
    manifest_root = args.models_root.resolve()
    discovered_dirs = [manifest_root / rel for rel in entries]
    try:
        regenerated = generate_manifest(
            models_root=manifest_root,
            model_dirs=discovered_dirs,
            include_lexglue=bool(payload.get("include_lexglue", False)),
            include_weight_files=bool(payload.get("includes_weight_hashes", True)),
        )
    except CheckpointIntegrityError as exc:
        print(str(exc))
        return 1

    regenerated_models = regenerated.get("models", {})
    if regenerated_models != models:
        print("CHECKPOINT_MANIFEST_MISMATCH")
        return 1

    print("CHECKPOINT_MANIFEST_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
