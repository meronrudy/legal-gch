"""
Deterministic canonicalization utilities for demo outputs.
"""

from __future__ import annotations

import json
import re
from hashlib import sha256
from typing import Any, Dict, Iterable


ENUM_ALIASES = {
    "must": "MUST",
    "must_not": "MUST_NOT",
    "may": "MAY",
    "should": "SHOULD",
    "awareness": "AWARENESS",
    "discovery": "DISCOVERY",
    "occurrence": "OCCURRENCE",
    "general": "GENERAL",
    "gdpr_eu": "GDPR_EU",
    "contract_ny": "CONTRACT_NY",
    "damages": "DAMAGES",
    "injunctive_relief": "INJUNCTIVE_RELIEF",
    "specific_performance": "SPECIFIC_PERFORMANCE",
    "none": "NONE",
    "exception_applies": "EXCEPTION_APPLIES",
    "defense_preserved": "DEFENSE_PRESERVED",
    "defense_waived": "DEFENSE_WAIVED",
}

ENUM_FIELDS = {
    "modality",
    "trigger",
    "jurisdiction",
    "remedy",
    "defense",
    "remedies",
    "defenses",
}

DROP_IF_EMPTY_FIELDS = {
    "evidence_list",
    "scope_defined_terms",
    "exceptions",
    "witnesses",
    "assumptions",
    "clauses",
}

SORT_LIST_FIELDS = {
    "exceptions",
    "scope_defined_terms",
    "evidence_list",
    "assumptions",
    "witnesses",
    "feature_tags",
}


def normalize_whitespace(value: str) -> str:
    stripped = value.strip()
    return re.sub(r"\s+", " ", stripped)


def normalize_enum(value: str) -> str:
    key = value.strip().lower()
    return ENUM_ALIASES.get(key, value)


def _should_sort_list(path: Iterable[str]) -> bool:
    if not path:
        return False
    return path[-1] in SORT_LIST_FIELDS


def normalize_semantics(obj: Any, path: Iterable[str] | None = None) -> Any:
    if path is None:
        path = []

    if isinstance(obj, dict):
        normalized: Dict[str, Any] = {}
        for key in sorted(obj.keys()):
            value = normalize_semantics(obj[key], list(path) + [key])

            if key in DROP_IF_EMPTY_FIELDS and value in (None, "", [], {}):
                continue
            normalized[key] = value
        return normalized

    if isinstance(obj, list):
        items = [normalize_semantics(item, list(path)) for item in obj]
        if _should_sort_list(path):
            return sorted(items, key=lambda v: canonical_json_bytes(v))
        return items

    if isinstance(obj, str):
        normalized = normalize_whitespace(obj)
        if path and path[-1] in ENUM_FIELDS:
            return normalize_enum(normalized)
        return normalized

    return obj


def canonical_json_bytes(obj: Any) -> bytes:
    normalized = normalize_semantics(obj)
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return payload.encode("utf-8")


def hash_payload(obj: Any) -> str:
    return "sha256:" + sha256(canonical_json_bytes(obj)).hexdigest()


def normalize_ir_for_semantics(ir: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(ir, dict):
        return normalize_semantics(ir)

    normalized = json.loads(json.dumps(ir))  # deep copy via JSON
    atoms = normalized.get("atoms", [])
    if isinstance(atoms, list):
        for atom in atoms:
            if isinstance(atom, dict):
                atom.pop("evidence_list", None)
                atom.pop("id", None)
                atom.pop("clauses", None)
    return normalize_semantics(normalized)


def semantic_fingerprint(ir: Dict[str, Any]) -> str:
    normalized = normalize_ir_for_semantics(ir)
    return "sha256:" + sha256(canonical_json_bytes(normalized)).hexdigest()
