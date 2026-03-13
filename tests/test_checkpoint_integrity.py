from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
NEURAL_DIR = REPO_ROOT / "6-processing" / "neural"
if str(NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(NEURAL_DIR))

from checkpoint_integrity import (  # noqa: E402
    CheckpointIntegrityError,
    generate_manifest,
    reset_checkpoint_integrity_cache,
    verify_model_checkpoint,
)


def _write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _build_test_model(root: Path, rel: str = "demo/model_a") -> Path:
    model_dir = root / rel
    _write_file(model_dir / "config.json", '{"arch":"test"}\n')
    _write_file(model_dir / "tokenizer.json", '{"tokenizer":"test"}\n')
    _write_file(model_dir / "tokenizer_config.json", '{"cfg":"test"}\n')
    _write_file(model_dir / "special_tokens_map.json", '{"unk":"[UNK]"}\n')
    _write_file(model_dir / "vocab.txt", "a\nb\nc\n")
    return model_dir


def test_generate_manifest_explicit_model_dirs(tmp_path: Path):
    models_root = tmp_path / "models"
    model_dir = _build_test_model(models_root)
    payload = generate_manifest(
        models_root=models_root,
        model_dirs=[model_dir],
        include_weight_files=False,
    )
    assert payload["schema_version"] == "1"
    assert payload["includes_weight_hashes"] is False
    assert payload["models"]["demo/model_a"]["config.json"].startswith("sha256:")


def test_verify_model_checkpoint_rejects_non_local_path(monkeypatch):
    monkeypatch.setenv("VERIFY_CHECKPOINT_HASH", "1")
    monkeypatch.delenv("TEST_MODE", raising=False)
    reset_checkpoint_integrity_cache()
    with pytest.raises(CheckpointIntegrityError) as exc:
        verify_model_checkpoint("not_a_real_model_path")
    assert exc.value.error_code == "MODEL_CHECKPOINT_NOT_LOCAL"


def test_verify_model_checkpoint_tamper_rejected(tmp_path: Path, monkeypatch):
    models_root = tmp_path / "models"
    model_dir = _build_test_model(models_root)
    manifest = generate_manifest(
        models_root=models_root,
        model_dirs=[model_dir],
        include_weight_files=False,
    )
    manifest_path = tmp_path / "checkpoint_manifest.json"
    manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")

    monkeypatch.setenv("VERIFY_CHECKPOINT_HASH", "1")
    monkeypatch.delenv("TEST_MODE", raising=False)
    monkeypatch.setenv("CHECKPOINT_MANIFEST_PATH", str(manifest_path))

    reset_checkpoint_integrity_cache()
    verify_model_checkpoint(str(model_dir))

    # Re-verify from clean cache after tampering.
    _write_file(model_dir / "config.json", '{"arch":"tampered"}\n')
    reset_checkpoint_integrity_cache()
    with pytest.raises(CheckpointIntegrityError) as exc:
        verify_model_checkpoint(str(model_dir))
    assert exc.value.error_code == "MODEL_CHECKPOINT_HASH_MISMATCH"


def test_verify_model_checkpoint_rejects_unpinned_model(tmp_path: Path, monkeypatch):
    models_root = tmp_path / "models"
    model_dir = _build_test_model(models_root)

    manifest_path = tmp_path / "checkpoint_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": "1",
                "models_root": str(models_root.resolve()),
                "include_lexglue": False,
                "includes_weight_hashes": False,
                "models": {},
            },
            sort_keys=True,
            indent=2,
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("VERIFY_CHECKPOINT_HASH", "1")
    monkeypatch.delenv("TEST_MODE", raising=False)
    monkeypatch.setenv("CHECKPOINT_MANIFEST_PATH", str(manifest_path))
    reset_checkpoint_integrity_cache()

    with pytest.raises(CheckpointIntegrityError) as exc:
        verify_model_checkpoint(str(model_dir))
    assert exc.value.error_code == "MODEL_CHECKPOINT_UNPINNED"
