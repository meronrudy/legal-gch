"""Checkpoint manifest generation and verification helpers."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Dict, Iterable


MANIFEST_SCHEMA_VERSION = "1"
CANONICAL_MODEL_FILES = {
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.txt",
    "merges.txt",
    "model.safetensors",
    "pytorch_model.bin",
}
WEIGHT_MODEL_FILES = {"model.safetensors", "pytorch_model.bin"}

_CACHE: Dict[str, bool] = {}
_MANIFEST_CACHE: Dict[str, Dict[str, object]] = {}


class CheckpointIntegrityError(RuntimeError):
    """Deterministic checkpoint integrity error payload."""

    def __init__(self, error_code: str, details: dict[str, object] | None = None):
        self.error_code = error_code
        self.details = details or {}
        message = error_code
        if self.details:
            message = f"{error_code}: {json.dumps(self.details, sort_keys=True)}"
        super().__init__(message)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _models_root() -> Path:
    return _repo_root() / "6-processing" / "neural" / "models"


def _manifest_path() -> Path:
    return Path(
        os.getenv(
            "CHECKPOINT_MANIFEST_PATH",
            str(Path(__file__).resolve().parent / "checkpoint_manifest.json"),
        )
    )


def _test_mode() -> bool:
    return os.getenv("TEST_MODE", "").lower() in {"1", "true", "yes"}


def verification_enabled() -> bool:
    return os.getenv("VERIFY_CHECKPOINT_HASH", "").lower() in {"1", "true", "yes"} or os.getenv(
        "DEMO_STRICT", ""
    ).lower() in {"1", "true", "yes"}


def reset_checkpoint_integrity_cache() -> None:
    _CACHE.clear()
    _MANIFEST_CACHE.clear()


def _hash_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
    return "sha256:" + hasher.hexdigest()


def _hash_model_dir(model_dir: Path, *, include_weight_files: bool = True) -> Dict[str, str]:
    allowed_files = CANONICAL_MODEL_FILES if include_weight_files else (CANONICAL_MODEL_FILES - WEIGHT_MODEL_FILES)
    entries: Dict[str, str] = {}
    for file_path in sorted(p for p in model_dir.iterdir() if p.is_file()):
        if file_path.name not in allowed_files:
            continue
        entries[file_path.name] = _hash_file(file_path)
    return entries


def _default_model_dirs(models_root: Path, *, include_lexglue: bool = False) -> Iterable[Path]:
    candidates = [
        models_root / "legal_bert_finetuned_extended",
        models_root / "ir_synthesizer_finetuned_extended",
        models_root / "realizer_finetuned_extended",
    ]
    if include_lexglue:
        candidates.extend(
            [
                models_root / "lexglue" / "ledgar",
                models_root / "lexglue" / "ecthr_a",
                models_root / "lexglue" / "case_hold",
            ]
        )
    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            yield candidate


def generate_manifest(
    models_root: Path | None = None,
    model_dirs: Iterable[Path] | None = None,
    *,
    include_lexglue: bool = False,
    include_weight_files: bool = True,
) -> Dict[str, object]:
    root = models_root or _models_root()
    models: Dict[str, Dict[str, str]] = {}
    if root.exists():
        directories = (
            list(model_dirs)
            if model_dirs is not None
            else list(_default_model_dirs(root, include_lexglue=include_lexglue))
        )
        for model_dir in directories:
            if not model_dir.exists() or not model_dir.is_dir():
                continue
            files = _hash_model_dir(model_dir, include_weight_files=include_weight_files)
            if not files:
                continue
            key = model_dir.relative_to(root).as_posix()
            models[key] = files
    payload: Dict[str, object] = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "models_root": str(root.resolve()),
        "include_lexglue": bool(include_lexglue),
        "includes_weight_hashes": bool(include_weight_files),
        "models": models,
    }
    return payload


def _load_manifest() -> dict[str, object]:
    manifest_file = _manifest_path()
    cache_key = str(manifest_file.resolve())
    if cache_key in _MANIFEST_CACHE:
        return _MANIFEST_CACHE[cache_key]
    if not manifest_file.exists():
        raise CheckpointIntegrityError(
            "CHECKPOINT_MANIFEST_MISSING",
            {"manifest_path": str(manifest_file)},
        )

    payload = json.loads(manifest_file.read_text(encoding="utf-8"))
    if str(payload.get("schema_version")) != MANIFEST_SCHEMA_VERSION:
        raise CheckpointIntegrityError(
            "CHECKPOINT_MANIFEST_SCHEMA_MISMATCH",
            {"expected": MANIFEST_SCHEMA_VERSION, "actual": payload.get("schema_version")},
        )
    models = payload.get("models")
    if not isinstance(models, dict):
        raise CheckpointIntegrityError("CHECKPOINT_MANIFEST_INVALID", {"reason": "models_not_object"})
    _MANIFEST_CACHE[cache_key] = payload
    return payload


def _resolve_model_path(model_ref: str) -> Path:
    model_path = Path(model_ref)
    if not model_path.is_absolute():
        cwd_resolved = (Path.cwd() / model_path).resolve()
        repo_resolved = (_repo_root() / model_path).resolve()
        if cwd_resolved.exists():
            return cwd_resolved
        if repo_resolved.exists():
            return repo_resolved
        raise CheckpointIntegrityError("MODEL_CHECKPOINT_NOT_LOCAL", {"model_ref": model_ref})
    if not model_path.exists():
        raise CheckpointIntegrityError("MODEL_CHECKPOINT_NOT_FOUND", {"model_ref": str(model_path)})
    return model_path.resolve()


def verify_model_checkpoint(model_ref: str) -> None:
    if not verification_enabled() or _test_mode():
        return

    model_path = _resolve_model_path(model_ref)
    cache_key = str(model_path)
    if _CACHE.get(cache_key):
        return

    models_root = _models_root().resolve()
    try:
        model_key = model_path.relative_to(models_root).as_posix()
    except Exception:
        model_key = model_path.name

    manifest_payload = _load_manifest()
    manifest_models = manifest_payload.get("models")
    if not isinstance(manifest_models, dict):
        raise CheckpointIntegrityError("CHECKPOINT_MANIFEST_INVALID", {"reason": "models_not_object"})

    expected_files = manifest_models.get(model_key)
    if expected_files is None:
        for key in manifest_models:
            if key.split("/")[-1] == model_path.name:
                expected_files = manifest_models[key]
                break
    if expected_files is None:
        raise CheckpointIntegrityError("MODEL_CHECKPOINT_UNPINNED", {"model_key": model_key})
    if not isinstance(expected_files, dict):
        raise CheckpointIntegrityError(
            "CHECKPOINT_MANIFEST_INVALID",
            {"reason": "model_entry_not_object", "model_key": model_key},
        )

    for rel_path, expected_hash in expected_files.items():
        file_path = model_path / str(rel_path)
        if not file_path.exists():
            raise CheckpointIntegrityError(
                "MODEL_CHECKPOINT_FILE_MISSING",
                {"model_key": model_key, "file_path": str(file_path)},
            )
        actual_hash = _hash_file(file_path)
        if actual_hash != expected_hash:
            raise CheckpointIntegrityError(
                "MODEL_CHECKPOINT_HASH_MISMATCH",
                {
                    "model_key": model_key,
                    "file_path": str(file_path),
                    "expected_hash": expected_hash,
                    "actual_hash": actual_hash,
                },
            )

    _CACHE[cache_key] = True
