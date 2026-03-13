from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
NEURAL_DIR = REPO_ROOT / "6-processing" / "neural"
if str(NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(NEURAL_DIR))

from catala_wrapper import CATALA_ERRORS, CatalaError, CatalaWrapper  # noqa: E402


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_to_catala_payload_shape_general():
    wrapper = CatalaWrapper()
    ir = _load_json(REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_outcome_eval.json")
    scenario = _load_json(REPO_ROOT / "demos" / "fixtures" / "scenarios" / "scenario_disclosure.json")
    payload = wrapper._to_catala_payload(ir, scenario)  # pylint: disable=protected-access

    assert payload["schema_version"] == "1"
    assert payload["jurisdiction"] == "GENERAL"
    assert isinstance(payload["defs"], list)
    assert isinstance(payload["atoms"], list)
    assert payload["scenario"]["incident_time"] == 0
    assert payload["scenario"]["claimed_damages"] == 10000

    atom = payload["atoms"][0]
    expected_atom_keys = {
        "id",
        "actor",
        "modality",
        "action",
        "object",
        "recipient",
        "trigger",
        "deadline",
        "exceptions",
        "confidentiality",
        "clauses",
    }
    assert set(atom.keys()) == expected_atom_keys
    assert atom["confidentiality"]["object"] == ""
    assert atom["confidentiality"]["disclosure_triggers"] == []


def test_to_catala_payload_deterministic_mapping():
    wrapper = CatalaWrapper()
    ir = _load_json(REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_gdpr_confidentiality.json")
    scenario = _load_json(REPO_ROOT / "demos" / "fixtures" / "scenarios" / "scenario_disclosure.json")
    p1 = wrapper._to_catala_payload(ir, scenario)  # pylint: disable=protected-access
    p2 = wrapper._to_catala_payload(ir, scenario)  # pylint: disable=protected-access
    assert json.dumps(p1, sort_keys=True, separators=(",", ":")) == json.dumps(
        p2, sort_keys=True, separators=(",", ":")
    )
    assert p1["atoms"][0]["confidentiality"]["object"] == "personal_data"
    assert p1["atoms"][0]["confidentiality"]["disclosure_triggers"] == ["DISCOVERY"]


def test_validate_ir_rejects_missing_fields():
    wrapper = CatalaWrapper()
    bad_ir = {"jurisdiction": "GENERAL", "atoms": []}
    with pytest.raises(CatalaError) as exc:
        asyncio.run(wrapper.validate_ir(bad_ir))
    assert exc.value.error_code == CATALA_ERRORS["input_schema_fail"]


def test_validate_ir_rejects_unsupported_jurisdiction():
    wrapper = CatalaWrapper()
    ir = _load_json(REPO_ROOT / "demos" / "fixtures" / "ir" / "ir_outcome_eval.json")
    ir["jurisdiction"] = "UNKNOWN_PACK"
    with pytest.raises(CatalaError) as exc:
        asyncio.run(wrapper.validate_ir(ir))
    assert exc.value.error_code == CATALA_ERRORS["input_schema_fail"]
