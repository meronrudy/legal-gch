"""Catala wrapper with deterministic contracts and error taxonomy."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

logger = logging.getLogger(__name__)

CATALA_ERRORS = {
    "exec_missing": "CATALA_EXEC_MISSING",
    "validate_fail": "CATALA_VALIDATE_FAIL",
    "interpret_fail": "CATALA_INTERPRET_FAIL",
    "input_schema_fail": "CATALA_INPUT_SCHEMA_FAIL",
}

DOCTRINE_PACKS = {
    "GENERAL": {"program": "general.catala_en", "version": "general_v1"},
    "GDPR_EU": {"program": "gdpr_eu.catala_en", "version": "gdpr_eu_v1"},
    "CONTRACT_NY": {"program": "contract_ny.catala_en", "version": "contract_ny_v1"},
}


def _strict_mode() -> bool:
    return os.getenv("DEMO_STRICT", "").lower() in {"1", "true", "yes"}


def _test_mode() -> bool:
    return os.getenv("TEST_MODE", "").lower() in {"1", "true", "yes"}


def _catala_exec_enabled() -> bool:
    return os.getenv("CATALA_ENABLE_EXEC", "").lower() in {"1", "true", "yes"}


@dataclass
class CatalaError(RuntimeError):
    error_code: str
    error_class: str
    message: str
    details: Dict[str, Any]

    def __str__(self) -> str:
        return f"{self.error_code}: {self.message} ({self.details})"


class CatalaWrapper:
    def __init__(self, catala_executable: str | None = None, catala_dir: str | None = None):
        if catala_executable is None:
            catala_executable = os.getenv("CATALA_EXECUTABLE", "catala")
        if catala_dir is None:
            repo_root = Path(__file__).resolve().parents[2]
            catala_dir = os.getenv("CATALA_DIR", str(repo_root / "4-catala"))

        self.catala_executable = catala_executable
        self.catala_dir = Path(catala_dir).resolve()
        self.strict = _strict_mode()

    async def validate_ir(self, ir_json: Dict[str, Any]) -> bool:
        valid, error = self._validate_ir_schema(ir_json)
        if not valid:
            raise CatalaError(
                CATALA_ERRORS["input_schema_fail"],
                "validation",
                "IR does not match Catala input schema",
                error,
            )

        doctrine_meta, program_path = self._resolve_doctrine_pack(ir_json.get("jurisdiction", "GENERAL"))
        payload = self._to_catala_payload(ir_json, scenario={})
        if not self._catala_available():
            if self.strict:
                raise CatalaError(
                    CATALA_ERRORS["exec_missing"],
                    "environment",
                    "Catala executable not found",
                    {"executable": self.catala_executable},
                )
            # Non-strict mode validates schema + doctrine availability only.
            return True

        if not _catala_exec_enabled():
            return True

        try:
            await self._invoke_catala("check", payload, program_path)
            return True
        except CatalaError:
            raise
        except Exception as exc:
            raise CatalaError(
                CATALA_ERRORS["validate_fail"],
                "execution",
                "Catala validation failed",
                {"error": str(exc), "doctrine_pack_version": doctrine_meta["version"]},
            ) from exc

    async def compute_outcome(self, ir_json: Dict[str, Any], scenario: Dict[str, Any]) -> Dict[str, Any]:
        valid, error = self._validate_ir_schema(ir_json)
        if not valid:
            raise CatalaError(
                CATALA_ERRORS["input_schema_fail"],
                "validation",
                "IR does not match Catala input schema",
                error,
            )

        doctrine_meta, program_path = self._resolve_doctrine_pack(ir_json.get("jurisdiction", "GENERAL"))
        payload = self._to_catala_payload(ir_json, scenario)
        if not self._catala_available():
            if self.strict:
                raise CatalaError(
                    CATALA_ERRORS["exec_missing"],
                    "environment",
                    "Catala executable not found",
                    {"executable": self.catala_executable},
                )
            outcome = self._compute_outcome_deterministic(ir_json, scenario)
            outcome["provider"] = "deterministic_contract_v1"
            outcome["doctrine_pack_version"] = doctrine_meta["version"]
            return outcome

        if _catala_exec_enabled():
            try:
                raw = await self._invoke_catala("interpret", payload, program_path)
                parsed = json.loads(raw)
                if not isinstance(parsed, dict):
                    raise ValueError("Catala output must be an object")
                parsed.setdefault("provider", "catala")
                parsed.setdefault("doctrine_pack_version", doctrine_meta["version"])
                return parsed
            except CatalaError:
                raise
            except Exception as exc:
                raise CatalaError(
                    CATALA_ERRORS["interpret_fail"],
                    "execution",
                    "Catala outcome interpretation failed",
                    {"error": str(exc), "doctrine_pack_version": doctrine_meta["version"]},
                ) from exc

        outcome = self._compute_outcome_deterministic(ir_json, scenario)
        outcome["provider"] = "deterministic_contract_v1"
        outcome["doctrine_pack_version"] = doctrine_meta["version"]
        return outcome

    def _resolve_doctrine_pack(self, jurisdiction: str) -> Tuple[Dict[str, str], Path]:
        pack = DOCTRINE_PACKS.get(jurisdiction)
        if not pack:
            raise CatalaError(
                CATALA_ERRORS["input_schema_fail"],
                "validation",
                "Unsupported jurisdiction",
                {"jurisdiction": jurisdiction, "supported": sorted(DOCTRINE_PACKS)},
            )
        program_path = self.catala_dir / pack["program"]
        if not program_path.exists():
            raise CatalaError(
                CATALA_ERRORS["input_schema_fail"],
                "validation",
                "Doctrine pack file missing",
                {"jurisdiction": jurisdiction, "program_path": str(program_path)},
            )
        return pack, program_path

    async def _invoke_catala(self, subcommand: str, payload: Dict[str, Any], program_path: Path) -> str:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmpf:
            json.dump(payload, tmpf, sort_keys=True, separators=(",", ":"))
            input_path = tmpf.name

        try:
            cmd = [self.catala_executable, subcommand, str(program_path), "-i", input_path]
            process = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=str(self.catala_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()
            if process.returncode != 0:
                code = CATALA_ERRORS["validate_fail"] if subcommand == "check" else CATALA_ERRORS["interpret_fail"]
                raise CatalaError(
                    code,
                    "execution",
                    "Catala command returned non-zero exit",
                    {
                        "command": cmd,
                        "returncode": process.returncode,
                        "stderr": stderr.decode("utf-8").strip(),
                    },
                )
            return stdout.decode("utf-8")
        finally:
            try:
                os.unlink(input_path)
            except OSError:
                pass

    def _catala_available(self) -> bool:
        return shutil.which(self.catala_executable) is not None

    def _validate_ir_schema(self, ir_json: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        if not isinstance(ir_json, dict):
            return False, {"expected": "object", "actual": type(ir_json).__name__}

        required = {"atoms", "defs", "jurisdiction"}
        missing = required - set(ir_json.keys())
        if missing:
            return False, {"missing_fields": sorted(missing)}

        atoms = ir_json.get("atoms")
        if not isinstance(atoms, list) or not atoms:
            return False, {"atoms": "must be a non-empty list"}

        for idx, atom in enumerate(atoms):
            if not isinstance(atom, dict):
                return False, {"atom_index": idx, "error": "atom must be object"}
            if atom.get("modality") not in {"MUST", "MUST_NOT", "MAY", "SHOULD"}:
                return False, {"atom_index": idx, "error": "invalid modality", "value": atom.get("modality")}
            if atom.get("trigger") not in {"AWARENESS", "DISCOVERY", "OCCURRENCE"}:
                return False, {"atom_index": idx, "error": "invalid trigger", "value": atom.get("trigger")}
            if not isinstance(atom.get("deadline"), dict):
                return False, {"atom_index": idx, "error": "deadline must be object"}

        if ir_json.get("jurisdiction") not in set(DOCTRINE_PACKS):
            return False, {"error": "invalid jurisdiction", "value": ir_json.get("jurisdiction")}
        return True, {}

    def _to_catala_payload(self, ir_json: Dict[str, Any], scenario: Dict[str, Any]) -> Dict[str, Any]:
        # Typed payload, deterministic key/value mapping.
        atoms: List[Dict[str, Any]] = []
        for atom in ir_json.get("atoms", []):
            conf = atom.get("conf_info") or {}
            atoms.append(
                {
                    "id": atom.get("id"),
                    "actor": atom.get("actor"),
                    "modality": atom.get("modality"),
                    "action": atom.get("action"),
                    "object": atom.get("object"),
                    "recipient": atom.get("recipient"),
                    "trigger": atom.get("trigger"),
                    "deadline": atom.get("deadline"),
                    "exceptions": atom.get("exceptions", []),
                    "confidentiality": {
                        "object": conf.get("confidentiality_object", ""),
                        "disclosure_triggers": conf.get("disclosure_triggers", []),
                    },
                    "clauses": atom.get("clauses", []),
                }
            )

        return {
            "schema_version": "1",
            "jurisdiction": ir_json.get("jurisdiction"),
            "defs": ir_json.get("defs", []),
            "atoms": atoms,
            "scenario": {
                "incident_time": int(scenario.get("incident_time", 0)),
                "awareness_time": scenario.get("awareness_time"),
                "notification_time": scenario.get("notification_time"),
                "disclosure_time": scenario.get("disclosure_time"),
                "breach_by_other_time": scenario.get("breach_by_other_time"),
                "claimed_damages": int(scenario.get("claimed_damages", 0)),
            },
        }

    def _compute_outcome_deterministic(self, ir_json: Dict[str, Any], scenario: Dict[str, Any]) -> Dict[str, Any]:
        atom = ir_json["atoms"][0]
        deadline = atom.get("deadline", {})
        if "DURATION" in deadline:
            deadline_hours = int(deadline.get("DURATION", 0))
        else:
            deadline_hours = 0

        awareness = scenario.get("awareness_time")
        notification = scenario.get("notification_time")
        disclosure = scenario.get("disclosure_time")
        breach_by_other = scenario.get("breach_by_other_time")
        claimed = int(scenario.get("claimed_damages", 0))

        obligation_exists = atom.get("modality") == "MUST" and awareness is not None
        breach = False
        if obligation_exists:
            if notification is None:
                breach = True
            else:
                breach = int(notification) > int(awareness) + deadline_hours

        conf = atom.get("conf_info") or {}
        if conf and disclosure is not None:
            allowed = set(conf.get("disclosure_triggers", []))
            breach = breach or (atom.get("trigger") not in allowed)

        indemnity_obligation = breach_by_other is not None
        liability = breach or indemnity_obligation

        if liability:
            remedy = "INJUNCTIVE_RELIEF" if conf and disclosure is not None else "DAMAGES"
            remedy_amount = claimed
        else:
            remedy = "NONE"
            remedy_amount = 0

        return {
            "obligation_exists": bool(obligation_exists),
            "breach": bool(breach),
            "liability": bool(liability),
            "remedy": remedy,
            "remedy_amount": int(remedy_amount),
            "defense": "DEFENSE_WAIVED" if breach else "DEFENSE_PRESERVED",
        }
