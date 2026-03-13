#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def _fetch(url: str, timeout: float) -> tuple[int, str]:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        return int(resp.status), body


def _run_backend_demo(repo_root: Path) -> dict[str, object]:
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from demos.demo_api_ui_smoke import run_demo  # pylint: disable=import-outside-toplevel

    result = run_demo()
    summary = result.get("canonical_summary", {})
    return {
        "success": bool(result.get("success")),
        "semantic_fingerprint": summary.get("semantic_fingerprint"),
        "certificate_status": summary.get("certificate_status"),
    }


def _write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def _write_json(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")


def _ui_source_markers(repo_root: Path) -> dict[str, bool]:
    source = (repo_root / "7-services" / "app.py").read_text(encoding="utf-8")
    markers = [
        "Coq-Certified Legal AI Web App",
        "Input Legal Text",
        "Certification Status",
    ]
    return {marker: (marker in source) for marker in markers}


def main() -> int:
    parser = argparse.ArgumentParser(description="Headless Streamlit UI smoke runner")
    parser.add_argument("--port", type=int, default=18601)
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(".benchmarks") / "ui-smoke",
        help="Directory for summary/log/html artifacts.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    output_dir = (repo_root / args.output_dir).resolve() if not args.output_dir.is_absolute() else args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    app_path = repo_root / "7-services" / "app.py"
    url = f"http://127.0.0.1:{args.port}"

    env = os.environ.copy()
    env.setdefault("TEST_MODE", "1")
    env.setdefault("SECRET_KEY", "test-only-secret")
    env.setdefault("CERTIFICATE_ENCRYPTION_KEY", "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=")

    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(app_path),
        "--server.headless",
        "true",
        "--server.port",
        str(args.port),
        "--server.fileWatcherType",
        "none",
        "--browser.gatherUsageStats",
        "false",
    ]

    try:
        process = subprocess.Popen(
            cmd,
            cwd=str(repo_root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except FileNotFoundError:
        print("UI_SMOKE_FAILED: streamlit not installed")
        return 1

    started = time.time()
    status_code = None
    health_status = None
    body = ""
    error = ""
    streamlit_stdout = ""
    streamlit_stderr = ""

    try:
        while time.time() - started < args.timeout:
            if process.poll() is not None:
                out, err = process.communicate(timeout=1)
                streamlit_stdout = out
                streamlit_stderr = err
                error = f"streamlit exited early: rc={process.returncode}"
                break
            try:
                status_code, body = _fetch(url, timeout=3.0)
                health_status, _ = _fetch(f"{url}/_stcore/health", timeout=3.0)
                break
            except urllib.error.URLError:
                time.sleep(1.0)

        if status_code != 200:
            summary = {
                "status_code": status_code,
                "url": url,
                "error": error or "ui_not_reachable",
                "success": False,
            }
            _write_json(output_dir / "ui_smoke_summary.json", summary)
            print(f"UI_SMOKE_FAILED: status={status_code} error={summary['error']}")
            return 1

        present = _ui_source_markers(repo_root)
        _write_text(output_dir / "ui_page.html", body)

        backend = _run_backend_demo(repo_root)
        backend_success = bool(backend.get("success"))
        fingerprint = backend.get("semantic_fingerprint")
        cert_status = backend.get("certificate_status")
        success = (
            status_code == 200
            and health_status == 200
            and all(present.values())
            and backend_success
            and bool(fingerprint)
            and cert_status is True
        )

        summary = {
            "status_code": status_code,
            "health_status": health_status,
            "url": url,
            "markers": present,
            "backend_demo_success": backend_success,
            "backend_semantic_fingerprint": fingerprint,
            "backend_certificate_status": cert_status,
            "success": success,
        }
        _write_json(output_dir / "ui_smoke_summary.json", summary)
        print(json.dumps(summary, sort_keys=True))
        return 0 if success else 1
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        try:
            out, err = process.communicate(timeout=1)
            streamlit_stdout = streamlit_stdout or out
            streamlit_stderr = streamlit_stderr or err
        except Exception:
            pass
        _write_text(output_dir / "streamlit.stdout.log", streamlit_stdout)
        _write_text(output_dir / "streamlit.stderr.log", streamlit_stderr)


if __name__ == "__main__":
    raise SystemExit(main())
