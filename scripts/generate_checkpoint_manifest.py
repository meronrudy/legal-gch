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

from checkpoint_integrity import generate_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate checkpoint manifest")
    parser.add_argument("--models-root", type=Path, default=REPO_ROOT / "6-processing" / "neural" / "models")
    parser.add_argument(
        "--model-dir",
        action="append",
        default=[],
        help="Model directory relative to --models-root. Can be provided multiple times.",
    )
    parser.add_argument(
        "--include-lexglue",
        action="store_true",
        help="Include LexGLUE checkpoint directories in default discovery.",
    )
    parser.add_argument(
        "--skip-weight-files",
        action="store_true",
        help="Skip hashing model weight blobs (faster, weaker integrity coverage).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "6-processing" / "neural" / "checkpoint_manifest.json",
    )
    args = parser.parse_args()

    model_dirs = [args.models_root / rel for rel in args.model_dir] if args.model_dir else None
    payload = generate_manifest(
        models_root=args.models_root,
        model_dirs=model_dirs,
        include_lexglue=args.include_lexglue,
        include_weight_files=not args.skip_weight_files,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"checkpoint_manifest written: {args.output} models={len(payload.get('models', {}))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
