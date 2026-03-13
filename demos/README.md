# Deterministic Demo Suite

This directory contains the executable demo suite that doubles as deterministic test coverage.

Key invariants:
- Every demo exposes `run_demo()` and returns a `DemoResult` with a fixed top-level shape.
- Only `canonical_summary` is golden-checked.
- Each demo includes a stable semantic fingerprint.

Entrypoints:
- `scripts/run_demo.py --demo <name>`
- `scripts/run_all_demos.py --lane A|B|C|D`
- `scripts/regenerate_goldens.py`
- `scripts/verify_determinism.py --demo <name> --runs 5`

Lane notes:
- Lane C (`neural_shadow`) is deterministic artifact-based shadow coverage and is golden-checked.
- Lane D (`perf_smoke`) is threshold-based and emits trend artifacts under `.benchmarks/`.
