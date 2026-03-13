#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass
class GateCommand:
    label: str
    argv: List[str]
    env: Dict[str, str]


def _base_env(gate: str) -> Dict[str, str]:
    tmp_root = REPO_ROOT / ".benchmarks" / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "DEMO_STRICT": "1",
            "DEMO_CI_GATE": gate,
            "DEMO_GOLDEN_GATE": gate,
            "CATALA_ENABLE_EXEC": "1" if gate in {"merge", "nightly"} else "0",
        }
    )
    env.setdefault("TMPDIR", str(tmp_root))
    return env


def _commands_for_gate(gate: str, include_ui: bool) -> List[GateCommand]:
    env = _base_env(gate)
    commands: List[GateCommand] = [
        GateCommand("Required secrets", ["python3", "scripts/check_required_secrets.py"], env),
        GateCommand("Contract sync", ["python3", "scripts/check_contract_sync.py"], env),
        GateCommand("Checkpoint manifest", ["python3", "scripts/verify_checkpoint_manifest.py"], env),
        GateCommand("DB schema version", ["python3", "scripts/validate_db_schema_version.py", "--strict"], env),
        GateCommand("Coq kernel strict compile", ["python3", "scripts/validate_coq_kernel.py", "--strict"], env),
        GateCommand("Certificate compatibility sweep", ["python3", "scripts/verify_certificate_compatibility.py", "--strict"], env),
        GateCommand("Fixture registry", ["python3", "scripts/validate_fixture_registry.py", "--strict"], env),
    ]

    doctrine_cmd = ["python3", "scripts/validate_doctrine_packs.py", "--strict"]
    if gate in {"merge", "nightly"}:
        doctrine_cmd.extend(["--enable-exec", "--require-exec"])
    commands.append(GateCommand("Doctrine packs", doctrine_cmd, env))

    commands.extend(
        [
            GateCommand("Infrastructure manifests", ["python3", "scripts/validate_infra_manifests.py"], env),
            GateCommand("Secrets configuration", ["python3", "scripts/validate_secrets_config.py"], env),
            GateCommand("Alert rules", ["python3", "scripts/validate_alert_rules.py"], env),
        ]
    )

    demo_cmd = ["python3", "scripts/run_all_demos.py", "--gate", gate]
    if gate == "nightly":
        demo_cmd.append("--include-nondeterministic")
    commands.append(GateCommand("Demo suite", demo_cmd, env))

    commands.append(
        GateCommand(
            "Pytest contract suites",
            [
                "python3",
                "-m",
                "pytest",
                "-q",
                "tests/test_demos.py",
                "tests/test_goldens.py",
                "tests/test_api_contracts.py",
                "tests/test_governance.py",
                "tests/test_doctrine_packs.py",
                "tests/test_infra_validation.py",
                "tests/test_checkpoint_integrity.py",
                "tests/test_catala_payload_mapping.py",
                "tests/test_coq_validation.py",
                "tests/test_db_schema_version.py",
                "tests/test_certificate_compatibility.py",
                "tests/test_fixture_registry.py",
            ],
            env,
        )
    )

    if gate == "pr":
        commands.extend(
            [
                GateCommand(
                    "Determinism ir_roundtrip",
                    ["python3", "scripts/verify_determinism.py", "--demo", "ir_roundtrip", "--runs", "5"],
                    env,
                ),
                GateCommand(
                    "Determinism coq_certification",
                    ["python3", "scripts/verify_determinism.py", "--demo", "coq_certification", "--runs", "5"],
                    env,
                ),
            ]
        )
    elif gate == "merge":
        commands.append(
            GateCommand(
                "Determinism api_ui_smoke",
                ["python3", "scripts/verify_determinism.py", "--demo", "api_ui_smoke", "--runs", "5"],
                env,
            )
        )
    elif gate == "nightly":
        commands.extend(
            [
                GateCommand(
                    "Determinism paraphrase_invariance",
                    ["python3", "scripts/verify_determinism.py", "--demo", "paraphrase_invariance", "--runs", "5"],
                    env,
                ),
                GateCommand(
                    "Determinism failure_semantics",
                    ["python3", "scripts/verify_determinism.py", "--demo", "failure_semantics", "--runs", "5"],
                    env,
                ),
            ]
        )

    if include_ui and gate in {"merge", "nightly"}:
        commands.append(
            GateCommand(
                "Headless UI smoke",
                ["python3", "scripts/run_ui_smoke.py", "--timeout", "120"],
                env,
            )
        )

    return commands


def _run_command(cmd: GateCommand, dry_run: bool) -> int:
    rendered = " ".join(shlex.quote(part) for part in cmd.argv)
    print(f"[RUN] {cmd.label}: {rendered}")
    if dry_run:
        return 0
    proc = subprocess.run(cmd.argv, cwd=str(REPO_ROOT), env=cmd.env)
    if proc.returncode != 0:
        print(f"[FAIL] {cmd.label}")
        return proc.returncode
    print(f"[PASS] {cmd.label}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run release gate checks locally with CI-equivalent ordering.")
    parser.add_argument("--gate", choices=["pr", "merge", "nightly"], default="pr")
    parser.add_argument("--include-ui", action="store_true", help="Run headless UI smoke for merge/nightly.")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing.")
    args = parser.parse_args()

    commands = _commands_for_gate(args.gate, args.include_ui)
    for command in commands:
        code = _run_command(command, args.dry_run)
        if code != 0:
            return code

    print(f"RELEASE_GATE_OK:{args.gate}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
