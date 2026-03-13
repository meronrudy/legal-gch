"""
Shared IR -> Coq encoding helpers used by certification components.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple


def _coq_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def coq_string(value: Any) -> str:
    return f'"{_coq_escape(str(value))}"'


def _list(term_items: Iterable[str]) -> str:
    items = list(term_items)
    if not items:
        return "nil"
    return "(" + " :: ".join(items) + " :: nil)"


def encode_modality(value: str) -> str:
    mapping = {
        "MUST": "MUST",
        "MUST_NOT": "MUST_NOT",
        "MAY": "MAY",
        "SHOULD": "SHOULD",
    }
    return mapping.get(str(value).upper(), "MUST")


def encode_trigger(value: str) -> str:
    mapping = {
        "AWARENESS": "AWARENESS",
        "DISCOVERY": "DISCOVERY",
        "OCCURRENCE": "OCCURRENCE",
    }
    return mapping.get(str(value).upper(), "AWARENESS")


def encode_jurisdiction(value: str) -> str:
    mapping = {
        "GENERAL": "GENERAL",
        "GDPR_EU": "GDPR_EU",
        "CONTRACT_NY": "CONTRACT_NY",
    }
    return mapping.get(str(value).upper(), "GENERAL")


def encode_deadline(deadline: Dict[str, Any]) -> str:
    if not isinstance(deadline, dict):
        return "(DURATION 0)"
    if "DURATION" in deadline:
        return f"(DURATION {int(deadline.get('DURATION', 0))})"
    if "hours" in deadline:
        return f"(DURATION {int(deadline.get('hours', 0))})"
    if "FIXED" in deadline:
        return f"(FIXED {coq_string(deadline.get('FIXED', '') )})"
    if "date" in deadline:
        return f"(FIXED {coq_string(deadline.get('date', ''))})"
    return "(DURATION 0)"


def encode_exceptions(exceptions: Any) -> str:
    if not isinstance(exceptions, list):
        return "nil"
    coq_exceptions: List[str] = []
    for item in exceptions:
        if str(item).upper() == "UNLESS_PROHIBITED_BY_LAW":
            coq_exceptions.append("UNLESS_PROHIBITED_BY_LAW")
    return _list(coq_exceptions)


def encode_string_list(values: Any) -> str:
    if not isinstance(values, list):
        return "nil"
    return _list(coq_string(v) for v in values)


def encode_evidence_list(values: Any) -> str:
    if not isinstance(values, list):
        return "nil"

    encoded: List[str] = []
    for item in values:
        doc = ""
        start = 0
        end = 0
        if isinstance(item, dict):
            doc = str(item.get("doc", item.get("document", "")))
            start = int(item.get("start", 0))
            end = int(item.get("end", 0))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            doc = str(item[0])
            span = item[1]
            if isinstance(span, (list, tuple)) and len(span) >= 2:
                start = int(span[0])
                end = int(span[1])
        elif isinstance(item, str):
            doc = item
        encoded.append(f"({coq_string(doc)}, ({start}, {end}))")

    return _list(encoded)


def encode_conf_info(conf_info: Any) -> str:
    if not isinstance(conf_info, dict):
        return "None"
    obj = coq_string(conf_info.get("confidentiality_object", conf_info.get("confidential_object", "")))
    triggers = conf_info.get("disclosure_triggers", [])
    trig_list = _list(encode_trigger(t) for t in triggers if t is not None)
    return f"(Some (mk_conf_info {obj} {trig_list}))"


def _encode_indemnity_clause(ind_info: Dict[str, Any]) -> str:
    trigger = coq_string(ind_info.get("indemnity_trigger", ind_info.get("trigger_event", "breach")))
    amount = int(ind_info.get("payment_obligation", ind_info.get("payment_amount", 0)))
    return f"Indemnity (mk_ind_info {trigger} {amount})"


def _encode_limitation_clause(lim_info: Dict[str, Any]) -> str:
    cap = int(lim_info.get("limitation_cap", lim_info.get("cap", 0)))
    return f"Limitation (mk_lim_info {cap})"


def encode_clause_list(atom: Dict[str, Any]) -> str:
    clauses: List[str] = []

    conf = atom.get("conf_info")
    if isinstance(conf, dict):
        clauses.append(
            f"Confidentiality {encode_trigger(atom.get('trigger', 'AWARENESS'))} "
            f"(mk_conf_info {coq_string(conf.get('confidentiality_object', conf.get('confidential_object', '')))} "
            f"{_list(encode_trigger(t) for t in conf.get('disclosure_triggers', []) if t is not None)})"
        )

    ind = atom.get("ind_info")
    if isinstance(ind, dict):
        clauses.append(_encode_indemnity_clause(ind))

    lim = atom.get("lim_info")
    if isinstance(lim, dict):
        clauses.append(_encode_limitation_clause(lim))

    raw_clauses = atom.get("clauses", [])
    if isinstance(raw_clauses, list):
        for _ in raw_clauses:
            clauses.append("Future tt")

    return _list(clauses)


def encode_defs(defs: Any) -> str:
    if not isinstance(defs, list):
        return "nil"

    encoded: List[str] = []
    for item in defs:
        if isinstance(item, dict):
            term = coq_string(item.get("term", ""))
            definition = coq_string(item.get("definition", ""))
            encoded.append(f"({term}, {definition})")
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            encoded.append(f"({coq_string(item[0])}, {coq_string(item[1])})")
    return _list(encoded)


def encode_atom(atom: Dict[str, Any], index: int = 0) -> str:
    atom_id = atom.get("id", f"atom_{index}")
    actor = atom.get("actor", "")
    modality = encode_modality(atom.get("modality", "MUST"))
    action = atom.get("action", "")
    obj = atom.get("object", "")
    recipient = atom.get("recipient", "")
    trigger = encode_trigger(atom.get("trigger", "AWARENESS"))
    deadline = encode_deadline(atom.get("deadline", {"DURATION": 0}))
    exceptions = encode_exceptions(atom.get("exceptions", []))
    scope_terms = encode_string_list(atom.get("scope_defined_terms", []))
    evidence = encode_evidence_list(atom.get("evidence_list", []))
    conf = encode_conf_info(atom.get("conf_info"))
    clauses = encode_clause_list(atom)

    return (
        "mk_atom "
        f"{coq_string(atom_id)} "
        f"{coq_string(actor)} "
        f"{modality} "
        f"{coq_string(action)} "
        f"{coq_string(obj)} "
        f"{coq_string(recipient)} "
        f"{trigger} "
        f"{deadline} "
        f"{exceptions} "
        f"{scope_terms} "
        f"{evidence} "
        f"{conf} "
        f"{clauses}"
    )


def encode_atoms(atoms: Any) -> str:
    if not isinstance(atoms, list):
        return "nil"
    return _list(encode_atom(atom, idx) for idx, atom in enumerate(atoms) if isinstance(atom, dict))


def encode_ir_definitions(ir_json: Dict[str, Any], ir_name: str = "specific_ir") -> str:
    atoms = encode_atoms(ir_json.get("atoms", []))
    defs = encode_defs(ir_json.get("defs", []))
    jurisdiction = encode_jurisdiction(ir_json.get("jurisdiction", "GENERAL"))

    return (
        f"Definition {ir_name}_atoms : list atom := {atoms}.\n\n"
        f"Definition {ir_name}_defs : definitions := {defs}.\n\n"
        f"Definition {ir_name} : normative_ir := mk_normative_ir {ir_name}_atoms {ir_name}_defs {jurisdiction}."
    )
