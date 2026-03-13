"""
Shared utilities for demo suite.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, Tuple

from demos.canonical import hash_payload, semantic_fingerprint

REQUIRED_TOP_LEVEL = {"atoms", "defs", "jurisdiction"}
REQUIRED_ATOM_FIELDS = {
    "id",
    "actor",
    "modality",
    "action",
    "object",
    "recipient",
    "trigger",
    "deadline",
    "exceptions",
    "scope_defined_terms",
    "evidence_list",
    "conf_info",
    "clauses",
}

ENUMS = {
    "modality": {"MUST", "MUST_NOT", "MAY", "SHOULD"},
    "trigger": {"AWARENESS", "DISCOVERY", "OCCURRENCE"},
    "jurisdiction": {"GENERAL", "GDPR_EU", "CONTRACT_NY"},
    "remedy": {"DAMAGES", "INJUNCTIVE_RELIEF", "SPECIFIC_PERFORMANCE", "NONE"},
    "defense": {"EXCEPTION_APPLIES", "DEFENSE_PRESERVED", "DEFENSE_WAIVED"},
}


def load_json(path: str | Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as f:
        return json.load(f)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def ensure_sys_path(path: Path) -> None:
    path_str = str(path)
    if path_str not in sys.path:
        sys.path.insert(0, path_str)


def ensure_neural_path() -> Path:
    path = repo_root() / "6-processing" / "neural"
    ensure_sys_path(path)
    return path


def ensure_services_path() -> Path:
    path = repo_root() / "7-services"
    ensure_sys_path(path)
    return path


def tool_available(tool: str) -> bool:
    return shutil.which(tool) is not None


def strict_mode() -> bool:
    return os.getenv("DEMO_STRICT", "").lower() in {"1", "true", "yes"}


def attach_fingerprint(summary: Dict[str, Any], ir: Any) -> Dict[str, Any]:
    if "semantic_fingerprint" in summary or "semantic_fingerprints" in summary:
        return summary
    enriched = dict(summary)
    try:
        if isinstance(ir, dict):
            enriched["semantic_fingerprint"] = semantic_fingerprint(ir)
        else:
            enriched["semantic_fingerprint"] = hash_payload(ir)
    except Exception:
        enriched["semantic_fingerprint"] = hash_payload(summary)
    return enriched


def run_catala_outcome(wrapper: Any, ir: Dict[str, Any], scenario: Dict[str, Any]) -> Dict[str, Any]:
    return asyncio.run(wrapper.compute_outcome(ir, scenario))


def run_catala_validation(wrapper: Any, ir: Dict[str, Any]) -> bool:
    return asyncio.run(wrapper.validate_ir(ir))


@contextmanager
def coq_workspace():
    # Coq loadpaths depend on the fixed 0-kernel layout.
    yield repo_root() / "0-kernel" / "3-proofs"


def error_payload(code: str, error_class: str, message: str, details: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "error_code": code,
        "error_class": error_class,
        "message": message,
        "details": details,
        "deterministic": True,
    }


def validate_ir_schema(ir: Dict[str, Any]) -> Tuple[bool, Dict[str, Any] | None]:
    if not isinstance(ir, dict):
        return False, error_payload(
            "IR_NOT_OBJECT",
            "validation",
            "IR must be a JSON object",
            {"type": type(ir).__name__},
        )

    missing_top = REQUIRED_TOP_LEVEL - set(ir.keys())
    if missing_top:
        return False, error_payload(
            "IR_MISSING_FIELDS",
            "validation",
            "IR missing required fields",
            {"missing": sorted(missing_top)},
        )

    if ir.get("jurisdiction") not in ENUMS["jurisdiction"]:
        return False, error_payload(
            "INVALID_JURISDICTION",
            "validation",
            "Jurisdiction tag invalid",
            {"jurisdiction": ir.get("jurisdiction")},
        )

    atoms = ir.get("atoms")
    if not isinstance(atoms, list):
        return False, error_payload(
            "IR_ATOMS_NOT_LIST",
            "validation",
            "IR atoms must be a list",
            {"type": type(atoms).__name__},
        )

    for idx, atom in enumerate(atoms):
        if not isinstance(atom, dict):
            return False, error_payload(
                "IR_ATOM_NOT_OBJECT",
                "validation",
                "Atom must be an object",
                {"index": idx, "type": type(atom).__name__},
            )
        missing_fields = REQUIRED_ATOM_FIELDS - set(atom.keys())
        if missing_fields:
            return False, error_payload(
                "IR_ATOM_MISSING_FIELDS",
                "validation",
                "Atom missing required fields",
                {"index": idx, "missing": sorted(missing_fields)},
            )
        if atom.get("modality") not in ENUMS["modality"]:
            return False, error_payload(
                "INVALID_MODALITY",
                "validation",
                "Atom modality invalid",
                {"index": idx, "modality": atom.get("modality")},
            )
        if atom.get("trigger") not in ENUMS["trigger"]:
            return False, error_payload(
                "INVALID_TRIGGER",
                "validation",
                "Atom trigger invalid",
                {"index": idx, "trigger": atom.get("trigger")},
            )
        if not isinstance(atom.get("deadline"), dict):
            return False, error_payload(
                "INVALID_DEADLINE",
                "validation",
                "Atom deadline invalid",
                {"index": idx, "deadline": atom.get("deadline")},
            )

    return True, None
