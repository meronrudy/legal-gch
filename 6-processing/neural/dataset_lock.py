"""Dataset lockfile utilities for reproducible training inputs."""

from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Dict


def _hash_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def _hash_tree(path: Path) -> str:
    hasher = hashlib.sha256()
    for file_path in sorted(p for p in path.rglob("*") if p.is_file()):
        rel = file_path.relative_to(path).as_posix()
        hasher.update(rel.encode("utf-8"))
        hasher.update(_hash_file(file_path).encode("utf-8"))
    return hasher.hexdigest()


def _split_row_count(split_dir: Path) -> int | None:
    info_path = split_dir / "dataset_info.json"
    if not info_path.exists():
        return None
    try:
        payload = json.loads(info_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    # HF datasets usually store either num_examples or splits metadata.
    if isinstance(payload.get("num_examples"), int):
        return int(payload["num_examples"])
    split_meta = payload.get("splits")
    if isinstance(split_meta, dict):
        split_name = split_dir.name
        if isinstance(split_meta.get(split_name), dict):
            maybe_rows = split_meta[split_name].get("num_examples")
            if isinstance(maybe_rows, int):
                return int(maybe_rows)
    return None


def compute_lock_payload(data_dir: Path, fixtures_dir: Path | None = None) -> Dict[str, Any]:
    datasets: Dict[str, Any] = {}
    for task_dir in sorted(p for p in data_dir.iterdir() if p.is_dir()):
        if not (task_dir / "dataset_dict.json").exists():
            continue
        splits: Dict[str, Any] = {}
        for split_dir in sorted(p for p in task_dir.iterdir() if p.is_dir()):
            split_hash = "sha256:" + _hash_tree(split_dir)
            splits[split_dir.name] = {
                "hash": split_hash,
                "rows": _split_row_count(split_dir),
            }
        datasets[task_dir.name] = {
            "task_hash": "sha256:" + _hash_tree(task_dir),
            "splits": splits,
        }

    payload: Dict[str, Any] = {
        "schema_version": "1",
        "generated_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "data_root": str(data_dir.resolve()),
        "datasets": datasets,
    }

    if fixtures_dir is not None and fixtures_dir.exists():
        payload["fixtures"] = {
            "path": str(fixtures_dir.resolve()),
            "hash": "sha256:" + _hash_tree(fixtures_dir),
        }

    # Exclude generated_at from lock hash.
    lock_hash_input = {
        "schema_version": payload["schema_version"],
        "data_root": payload["data_root"],
        "datasets": payload["datasets"],
        "fixtures": payload.get("fixtures"),
    }
    payload["lock_hash"] = "sha256:" + hashlib.sha256(
        json.dumps(lock_hash_input, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return payload


def verify_lock_file(lock_path: Path, data_dir: Path, fixtures_dir: Path | None = None) -> tuple[bool, str]:
    if not lock_path.exists():
        return False, f"DATASET_LOCK_MISSING: {lock_path}"
    expected = json.loads(lock_path.read_text(encoding="utf-8"))
    actual = compute_lock_payload(data_dir=data_dir, fixtures_dir=fixtures_dir)

    # Ignore generation timestamp difference.
    expected_cmp = {k: v for k, v in expected.items() if k != "generated_at"}
    actual_cmp = {k: v for k, v in actual.items() if k != "generated_at"}
    if expected_cmp != actual_cmp:
        return False, "DATASET_CHECKSUM_DRIFT"
    return True, "OK"
