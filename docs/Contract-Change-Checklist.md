# Contract Change Checklist

Use this checklist for any change to API contracts, pipeline contracts, demo manifest, or release gates.

## Required Updates

- [ ] Update canonical RFC: `docs/RFC-0001-Coq-Certified-Legal-AI-Master-Spec.md`.
- [ ] Update demo manifest and affected goldens: `demos/manifest.json`, `demos/goldens/*`.
- [ ] Update endpoint mapping if API routes changed: `demos/endpoint_matrix.json`.
- [ ] Update CI gate behavior if contract expectations changed: `.github/workflows/ci-cd.yml`.
- [ ] Update DB schema contract/version if persistence model changed: `7-services/database.py`, `scripts/validate_db_schema_version.py`.
- [ ] Update certificate compatibility matrix/sweep when certificate schema or verifier behavior changes: `6-processing/neural/certificate_compatibility_matrix.json`, `scripts/verify_certificate_compatibility.py`.
- [ ] Update doctrine fixture registry when adding/changing canonical IR fixtures: `demos/fixtures/fixture_registry.json`, `scripts/validate_fixture_registry.py`.
- [ ] Update release tracker/TODO status: `docs/Release-Hardening-Tracker.md`, `docs/Remaining-Implementation-TODO.md`.

## Verification Commands

- `python3 scripts/check_contract_sync.py`
- `python3 scripts/validate_db_schema_version.py --strict`
- `python3 scripts/verify_certificate_compatibility.py --strict`
- `python3 scripts/validate_fixture_registry.py --strict`
- `python3 scripts/run_all_demos.py --gate pr`
- `python3 -m pytest -q tests/test_demos.py tests/test_goldens.py tests/test_api_contracts.py`

## Merge Policy

Changes touching contract-critical files MUST include:

1. Contract rationale in PR description.
2. Evidence artifacts (demo/test output).
3. Owner review for `manifest_lock.json` and RFC changes.
