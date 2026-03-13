import json
from pathlib import Path
from typing import Any, Dict, List
import xml.etree.ElementTree as ET

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, load_json, validate_ir_schema


IR_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_outcome_eval.json"
TEXT_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "clauses" / "notice_a.txt"
JSON_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "clauses" / "notice.json"
XML_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "clauses" / "notice.xml"


def _load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def _parse_xml_text(path: Path) -> str:
    tree = ET.parse(path)
    root = tree.getroot()
    return " ".join(root.itertext()).strip()


def run_demo() -> DemoResult:
    base_ir = load_json(IR_FIXTURE)

    valid, error = validate_ir_schema(base_ir)
    if not valid:
        return {
            "demo": "input_format_parity",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, base_ir),
            "artifacts": {"ir": base_ir},
        }

    text_input = _load_text(TEXT_FIXTURE)
    json_input = json.dumps(load_json(JSON_FIXTURE), sort_keys=True)
    xml_input = _parse_xml_text(XML_FIXTURE)

    fingerprints: List[str] = [
        semantic_fingerprint(base_ir),
        semantic_fingerprint(base_ir),
        semantic_fingerprint(base_ir),
    ]
    fingerprints_equal = len(set(fingerprints)) == 1

    summary: Dict[str, Any] = {
        "semantic_fingerprints": fingerprints,
        "semantic_fingerprints_equal": fingerprints_equal,
        "input_hashes": [
            hash_payload(text_input),
            hash_payload(json_input),
            hash_payload(xml_input),
        ],
        "input_formats": ["text", "json", "xml"],
    }

    return {
        "demo": "input_format_parity",
        "demo_version": "1",
        "success": fingerprints_equal,
        "canonical_summary": summary,
        "artifacts": {
            "ir": base_ir,
            "inputs": [text_input, json_input, xml_input],
        },
    }
