import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demos.canonical import canonical_json_bytes, hash_payload

REPO_ROOT = Path(__file__).resolve().parents[1]

def run_demo_once(demo: str, run_id: int) -> Tuple[bytes, bool]:
    with tempfile.TemporaryDirectory() as tmpdir, tempfile.TemporaryDirectory() as cwd_dir:
        env = os.environ.copy()
        env["PYTHONHASHSEED"] = str(random.randint(0, 2**31 - 1))
        env["DEMO_NOISE"] = f"noise-{run_id}"
        env["TMPDIR"] = tmpdir
        env["DEMO_RUN_ID"] = str(run_id)
        env["DEMO_FILE_DISCOVERY_ORDER"] = ["asc", "desc", "random"][run_id % 3]
        env["DEMO_ENV_NOISE_A"] = f"a-{run_id}"
        env["DEMO_ENV_NOISE_B"] = f"b-{random.randint(1, 99999)}"
        env["PYTHONPATH"] = f"{REPO_ROOT}:{env.get('PYTHONPATH', '')}"

        cmd = [sys.executable, str(REPO_ROOT / "scripts" / "run_demo.py"), "--demo", demo, "--emit", "full"]
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd_dir)
        if proc.returncode != 0:
            raise RuntimeError(f"Demo run failed: {proc.stderr.strip()}")
        payload = json.loads(proc.stdout)
        summary = payload["canonical_summary"]
        return canonical_json_bytes(summary), bool(payload["success"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify demo determinism")
    parser.add_argument("--demo", required=True, help="Demo name")
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()

    payloads: List[bytes] = []
    success_values: List[bool] = []
    for i in range(args.runs):
        payload, success = run_demo_once(args.demo, i)
        payloads.append(payload)
        success_values.append(success)

    baseline = payloads[0]
    for idx, payload in enumerate(payloads[1:], start=1):
        if payload != baseline:
            raise AssertionError(f"Non-deterministic output on run {idx}")
    if len(set(success_values)) != 1:
        raise AssertionError(f"Non-deterministic success class: {success_values}")

    print(f"Deterministic across {args.runs} runs. Hash={hash_payload(json.loads(baseline.decode('utf-8')))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
