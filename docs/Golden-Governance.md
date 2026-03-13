# Golden Artifact Governance

This policy governs updates under `demos/goldens/` and `demos/goldens/manifest_lock.json`.

## Regeneration Workflow

1. Run deterministic suite for the target gate.
2. Regenerate goldens with `python3 scripts/regenerate_goldens.py --gate <pr|merge|nightly>`.
3. Review JSON diffs as product/contract changes, not formatting noise.
4. Ensure `tests/test_goldens.py` and `scripts/check_contract_sync.py` pass.
5. Include rationale in PR for every changed golden.

## Approval Rules

1. Changes to `manifest_lock.json` MUST be reviewed by contract/code owners.
2. Changes to deterministic demo goldens MUST include matching demo/test evidence.
3. Golden changes without corresponding contract rationale MUST be rejected.

## CI Enforcement

1. `tests/test_goldens.py` verifies golden payload matches executable demo output.
2. `tests/test_goldens.py` verifies `manifest_lock.json` matches computed lock.
3. `scripts/check_contract_sync.py` verifies manifest/golden/docs consistency.
