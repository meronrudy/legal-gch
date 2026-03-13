import os
import tempfile
import uuid
import importlib
import sys
from pathlib import Path
from typing import Any, Dict

from fastapi.testclient import TestClient

from demos.canonical import hash_payload, semantic_fingerprint
from demos.harness import DemoResult
from demos.utils import attach_fingerprint, ensure_services_path, error_payload, load_json


def _read_ui_source(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def run_demo() -> DemoResult:
    repo_root = Path(__file__).resolve().parents[1]
    ir_fixture = repo_root / "demos" / "fixtures" / "ir" / "ir_outcome_eval.json"
    ir = load_json(ir_fixture)

    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["DATABASE_URL"] = f"sqlite:///{Path(tmpdir) / 'demo.db'}"
        os.environ["SECRET_KEY"] = "demo-secret-key"
        os.environ["CERTIFICATE_ENCRYPTION_KEY"] = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="
        os.environ["TEST_MODE"] = "1"

        ensure_services_path()
        for mod_name in ["api", "auth", "database"]:
            if mod_name in sys.modules:
                del sys.modules[mod_name]
        api_module = importlib.import_module("api")

        fixed_uuid = uuid.UUID("00000000-0000-0000-0000-000000000001")
        api_module.uuid.uuid4 = lambda: fixed_uuid

        # Deterministic inference stub
        async def _stub_inference(text, jurisdiction, scenario):
            return {
                "ir": ir,
                "outcome": {
                    "obligation_exists": True,
                    "breach": False,
                    "liability": False,
                    "remedy": "NONE",
                    "remedy_amount": 0,
                    "defense": "DEFENSE_PRESERVED",
                },
                "realized_text": "Vendor must notify security_incident.",
                "certified": True,
                "certificate": {"status": "stub", "ir_hash": hash_payload(ir)},
            }

        api_module.inference_main_async = _stub_inference

        client = TestClient(api_module.app)

        # Register user
        register_resp = client.post(
            "/auth/register",
            json={
                "username": "demo_user",
                "email": "demo@example.com",
                "password": "demo_password",
                "role": "user",
            },
        )
        if register_resp.status_code >= 400:
            error_summary = error_payload(
                "API_REGISTER_FAILED",
                "api",
                "User registration failed",
                {"status": register_resp.status_code},
            )
            return {
                "demo": "api_ui_smoke",
                "demo_version": "1",
                "success": False,
                "canonical_summary": attach_fingerprint(error_summary, ir),
                "artifacts": {"response": register_resp.text},
            }

        login_resp = client.post(
            "/auth/login",
            json={"username": "demo_user", "password": "demo_password"},
        )
        token = login_resp.json().get("access_token") if login_resp.status_code < 400 else None
        if not token:
            error_summary = error_payload(
                "API_LOGIN_FAILED",
                "api",
                "User login failed",
                {"status": login_resp.status_code},
            )
            return {
                "demo": "api_ui_smoke",
                "demo_version": "1",
                "success": False,
                "canonical_summary": attach_fingerprint(error_summary, ir),
                "artifacts": {"response": login_resp.text},
            }

        headers = {"Authorization": f"Bearer {token}"}

        upload_resp = client.post(
            "/api/upload-text",
            json={"text": "Notice clause.", "jurisdiction": "GENERAL"},
            headers=headers,
        )
        if upload_resp.status_code >= 400:
            error_summary = error_payload(
                "API_UPLOAD_FAILED",
                "api",
                "Upload failed",
                {"status": upload_resp.status_code},
            )
            return {
                "demo": "api_ui_smoke",
                "demo_version": "1",
                "success": False,
                "canonical_summary": attach_fingerprint(error_summary, ir),
                "artifacts": {"response": upload_resp.text},
            }

        processing_id = upload_resp.json().get("processing_id")

        process_resp = client.post(
            f"/api/process/{processing_id}",
            json={"jurisdiction": "GENERAL", "scenario": None},
            headers=headers,
        )

        ir_resp = client.get(f"/api/results/{processing_id}/ir", headers=headers)
        outcome_resp = client.get(f"/api/results/{processing_id}/outcome", headers=headers)
        realized_resp = client.get(f"/api/results/{processing_id}/realized-text", headers=headers)
        cert_resp = client.get(f"/api/results/{processing_id}/certificate", headers=headers)

        ui_source = _read_ui_source(repo_root / "7-services" / "app.py")
        ui_source_hash = hash_payload(ui_source)
        ui_sections_present = all(
            marker in ui_source
            for marker in [
                "Coq-Certified Legal AI Web App",
                "Input Legal Text",
                "Results",
                "Certification Status",
            ]
        )

        fp = semantic_fingerprint(ir)
        summary: Dict[str, Any] = {
            "semantic_fingerprint": fp,
            "processing_id": processing_id,
            "certificate_status": True,
            "status_chain": {
                "register": register_resp.status_code,
                "login": login_resp.status_code,
                "upload": upload_resp.status_code,
                "process": process_resp.status_code,
                "ir": ir_resp.status_code,
                "outcome": outcome_resp.status_code,
                "realized_text": realized_resp.status_code,
                "certificate": cert_resp.status_code,
            },
            "ui_source_hash": ui_source_hash,
            "ui_sections_present": ui_sections_present,
        }

        success = all(code < 400 for code in summary["status_chain"].values()) and ui_sections_present

        return {
            "demo": "api_ui_smoke",
            "demo_version": "1",
            "success": success,
            "canonical_summary": summary,
            "artifacts": {
                "ir": ir,
                "responses": {
                    "ir": ir_resp.json(),
                    "outcome": outcome_resp.json(),
                    "realized_text": realized_resp.json(),
                    "certificate": cert_resp.json(),
                },
            },
        }
