import json
from pathlib import Path
from typing import Any, Dict

from demos.canonical import canonical_json_bytes, hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, load_json, validate_ir_schema


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ir" / "ir_base_confidentiality.json"


def run_demo() -> DemoResult:
    ir = load_json(FIXTURE)

    valid, error = validate_ir_schema(ir)
    if not valid:
        return {
            "demo": "ir_roundtrip",
            "demo_version": "1",
            "success": False,
            "canonical_summary": attach_fingerprint(error, ir),
            "artifacts": {"ir": ir},
        }

    canonical_bytes = canonical_json_bytes(ir)
    ir_roundtrip = json.loads(canonical_bytes.decode("utf-8"))
    roundtrip_equal = canonical_json_bytes(ir_roundtrip) == canonical_bytes

    summary: Dict[str, Any] = {
        "semantic_fingerprint": semantic_fingerprint(ir),
        "canonical_hash": hash_payload(ir),
        "jurisdiction": ir.get("jurisdiction"),
        "schema_valid": True,
        "roundtrip_equal": roundtrip_equal,
    }

    return {
        "demo": "ir_roundtrip",
        "demo_version": "1",
        "success": roundtrip_equal,
        "canonical_summary": summary,
        "artifacts": {
            "ir": ir,
            "canonical_ir": ir_roundtrip,
        },
    }
