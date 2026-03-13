"""
Demo harness for deterministic executable specs.
"""

from __future__ import annotations

import importlib
import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, TypedDict

from .canonical import canonical_json_bytes, hash_payload


class DemoResult(TypedDict):
    demo: str
    demo_version: str
    success: bool
    canonical_summary: Dict[str, Any]
    artifacts: Dict[str, Any]


NON_DETERMINISTIC_KEYS = {"timestamp", "generated_at", "uuid", "pid", "hostname"}
REQUIRED_FIELDS = {
    "name",
    "module",
    "lane",
    "demo_version",
    "golden",
    "required_tools",
    "deterministic",
    "ci_gate",
    "feature_tags",
}
VALID_GATES = {"pr", "merge", "nightly", "disabled"}
VALID_LANES = {"A", "B", "C", "D"}
TOOL_COMMAND_MAP = {"coq": "coqc", "catala": "catala", "streamlit": "streamlit"}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_manifest(path: Path | None = None) -> Dict[str, Any]:
    if path is None:
        path = Path(__file__).resolve().parent / "manifest.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_demo_entry(name: str, manifest: Dict[str, Any] | None = None) -> Dict[str, Any]:
    manifest = manifest or load_manifest()
    for entry in manifest.get("demos", []):
        if entry.get("name") == name:
            return entry
    raise KeyError(f"Demo '{name}' not found in manifest")


def _validate_demo_result(result: DemoResult) -> None:
    required_keys = {"demo", "demo_version", "success", "canonical_summary", "artifacts"}
    missing = required_keys - set(result.keys())
    if missing:
        raise AssertionError(f"DemoResult missing keys: {sorted(missing)}")

    canonical_summary = result["canonical_summary"]
    if not isinstance(canonical_summary, dict):
        raise AssertionError("canonical_summary must be a dict")

    for key in NON_DETERMINISTIC_KEYS:
        if key in canonical_summary:
            raise AssertionError(f"Non-deterministic key found in canonical_summary: {key}")

    if "semantic_fingerprint" not in canonical_summary and "semantic_fingerprints" not in canonical_summary:
        raise AssertionError("canonical_summary must include semantic_fingerprint(s)")

    if not result["success"] and "error_code" not in canonical_summary:
        raise AssertionError("Failure canonical_summary must include error_code")


def validate_manifest(manifest: Dict[str, Any]) -> None:
    if "version" not in manifest:
        raise AssertionError("Manifest missing version")
    demos = manifest.get("demos", [])
    if not isinstance(demos, list):
        raise AssertionError("Manifest demos must be a list")
    for entry in demos:
        missing = REQUIRED_FIELDS - set(entry.keys())
        if missing:
            raise AssertionError(f"Manifest entry missing fields: {sorted(missing)}")
        if entry["ci_gate"] not in VALID_GATES:
            raise AssertionError(f"Invalid ci_gate for {entry['name']}: {entry['ci_gate']}")
        if entry["lane"] not in VALID_LANES:
            raise AssertionError(f"Invalid lane for {entry['name']}: {entry['lane']}")


def missing_required_tools(entry: Dict[str, Any]) -> list[str]:
    missing = []
    for tool in entry.get("required_tools", []):
        command = TOOL_COMMAND_MAP.get(tool, tool)
        if shutil.which(command) is None:
            missing.append(tool)
    return missing


def run_demo_module(module_path: str) -> DemoResult:
    module = importlib.import_module(module_path)
    if not hasattr(module, "run_demo"):
        raise AttributeError(f"Module {module_path} lacks run_demo()")
    result = module.run_demo()
    _validate_demo_result(result)
    return result


def run_demo_by_name(name: str) -> DemoResult:
    entry = get_demo_entry(name)
    return run_demo_module(entry["module"])


def iter_demos_by_gate(ci_gate: str, manifest: Dict[str, Any] | None = None) -> Iterable[Dict[str, Any]]:
    manifest = manifest or load_manifest()
    gate_order = {"pr": 1, "merge": 2, "nightly": 3, "disabled": 0}
    target = gate_order.get(ci_gate, 1)
    for entry in manifest.get("demos", []):
        entry_gate = gate_order.get(entry.get("ci_gate", "disabled"), 0)
        if entry_gate <= target and entry_gate > 0:
            yield entry


def iter_demos_by_lane(lane: str, manifest: Dict[str, Any] | None = None) -> Iterable[Dict[str, Any]]:
    manifest = manifest or load_manifest()
    for entry in manifest.get("demos", []):
        if entry.get("lane") == lane:
            yield entry


def assert_demo_matches_golden(demo_name: str, result: DemoResult, manifest: Dict[str, Any] | None = None) -> None:
    entry = get_demo_entry(demo_name, manifest)
    golden_path = Path(_repo_root() / entry["golden"])
    if not golden_path.exists():
        raise AssertionError(f"Golden not found for {demo_name}: {golden_path}")

    with golden_path.open("r", encoding="utf-8") as f:
        golden = json.load(f)

    expected = canonical_json_bytes(golden)
    actual = canonical_json_bytes(result["canonical_summary"])

    if expected != actual:
        raise AssertionError(f"Golden mismatch for {demo_name}")


def demo_hash(result: DemoResult) -> str:
    return hash_payload(result["canonical_summary"])


def write_golden(demo_name: str, result: DemoResult, manifest: Dict[str, Any] | None = None) -> str:
    entry = get_demo_entry(demo_name, manifest)
    golden_path = Path(_repo_root() / entry["golden"])
    golden_path.parent.mkdir(parents=True, exist_ok=True)
    with golden_path.open("w", encoding="utf-8") as f:
        json.dump(result["canonical_summary"], f, indent=2, sort_keys=True)
    return str(golden_path)
