# Release Candidate Runbook

This runbook defines the local execution path for release-gate checks with CI-equivalent ordering.

## Scope

- PR gate (`pr`)
- Merge gate (`merge`)
- Nightly gate (`nightly`)

All gates use strict mode:

- `DEMO_STRICT=1`
- `DEMO_CI_GATE=<gate>`
- `DEMO_GOLDEN_GATE=<gate>`

`CATALA_ENABLE_EXEC` is set automatically by gate:

- `pr`: `0`
- `merge`: `1`
- `nightly`: `1`

## Canonical Command

```bash
python3 scripts/run_release_gate.py --gate pr
python3 scripts/run_release_gate.py --gate merge --include-ui
python3 scripts/run_release_gate.py --gate nightly --include-ui
```

Dry-run mode:

```bash
python3 scripts/run_release_gate.py --gate merge --include-ui --dry-run
```

## Gate Contents

Each gate executes:

1. `scripts/check_required_secrets.py`
2. `scripts/check_contract_sync.py`
3. `scripts/verify_checkpoint_manifest.py`
4. `scripts/validate_db_schema_version.py --strict`
5. `scripts/validate_coq_kernel.py --strict`
6. `scripts/verify_certificate_compatibility.py --strict`
7. `scripts/validate_fixture_registry.py --strict`
8. `scripts/validate_doctrine_packs.py --strict` (+ `--enable-exec --require-exec` for merge/nightly)
9. `scripts/validate_infra_manifests.py`
10. `scripts/validate_secrets_config.py`
11. `scripts/validate_alert_rules.py`
12. `scripts/run_all_demos.py --gate <gate>` (nightly includes non-deterministic demos)
13. `pytest` contract suite (`tests/test_demos.py`, `tests/test_goldens.py`, `tests/test_api_contracts.py`, `tests/test_governance.py`, `tests/test_doctrine_packs.py`, `tests/test_infra_validation.py`, `tests/test_checkpoint_integrity.py`, `tests/test_catala_payload_mapping.py`, `tests/test_coq_validation.py`, `tests/test_db_schema_version.py`, `tests/test_certificate_compatibility.py`, `tests/test_fixture_registry.py`)
14. Determinism checks by gate (`scripts/verify_determinism.py`):
    - PR: `ir_roundtrip`, `coq_certification`
    - Merge: `api_ui_smoke`
    - Nightly: `paraphrase_invariance`, `failure_semantics`
15. UI smoke (`scripts/run_ui_smoke.py --timeout 120`) for merge/nightly when `--include-ui` is set.

## Required Environment

- Coq toolchain (`coqc`) installed and on `PATH`.
- Catala installed and on `PATH` for strict doctrine checks in all gates.
- Runtime secrets provided (`SECRET_KEY`, `CERTIFICATE_ENCRYPTION_KEY`) unless `TEST_MODE=true`.

## Evidence Collection

- Deterministic demos: `demos/goldens/*.json` and `demos/goldens/manifest_lock.json`.
- UI smoke artifacts: `.benchmarks/ui-smoke-*`.
- Nightly performance artifacts: `.benchmarks/perf_smoke_metrics.json`.
