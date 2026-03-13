# Remaining Implementation TODO (Tasks + Subtasks)

This list covers only `partial` and `pending` items from the hardening tracker.  
Source tracker: `docs/Release-Hardening-Tracker.md`.

## Priority Order

1. All tracked hardening tasks are complete; monitor via CI/demo gates.

## 0-kernel (Coq)

### [x] K3 — Implement full renderer/parser correctness path
- [x] K3.1 Replace `render_ir` with structured canonical renderer (atoms, defs, jurisdiction).
- [x] K3.2 Implement parser that reconstructs `normative_ir` from renderer output.
- [x] K3.3 Add negative parse cases (malformed payload, unsupported enum, missing fields).
- [x] K3.4 Prove roundtrip theorem (`parse(render(ir)) = Some ir`) for supported IR subset.
- [x] K3.5 Add compile target in CI for parser/renderer proof file.
- Done when: theorem compiles in CI and generated cert proofs no longer depend on simplified singleton assumptions. (complete)

### [x] K4 — Proof modernization across theorem path
- [x] K4.1 Replace remaining singleton-only invariance usage in generated cert flow.
- [x] K4.2 Add theorem names/versioning policy for stable proof imports.
- [x] K4.3 Add proof regression test for at least 3 representative IR fixtures.
- [x] K4.4 Remove stale theorem signatures in legacy proof artifacts.
- Done when: `coqc` succeeds for core/evaluation/proofs plus generated cert files under strict mode.

## 4-catala (Doctrine packs)

### [x] C1 — Real Catala execution contract (strict path)
- [x] C1.1 Enable `CATALA_ENABLE_EXEC=1` in CI merge/nightly lane and execute real `catala` commands.
- [x] C1.2 Verify `_to_catala_payload` fields against each doctrine program inputs.
- [x] C1.3 Add deterministic mapping tests for valid/invalid IR payloads.
- [x] C1.4 Document conversion schema in RFC + README.
- Done when: strict CI validates typed input conversion with real Catala execution for supported packs.

### [x] C4 — Doctrine pack validation tests
- [x] C4.1 Add per-pack compile/interpret smoke checks (`general`, `gdpr_eu`, `contract_ny`).
- [x] C4.2 Add invalid-pack and missing-pack deterministic error assertions.
- [x] C4.3 Wire checks into PR/merge/nightly job matrix with explicit gate labels.
- Done when: Catala Gate has executable checks linked in CI logs for all active doctrine packs.

## 6-processing/neural

### [x] N3 — Certificate schema migration + compatibility
- [x] N3.1 Migrate legacy fixture certs (`cert_data.json`, `cert_multi_version.json`, etc.) to schema v2.
- [x] N3.2 Add explicit verifier compatibility policy for schema versions.
- [x] N3.3 Add tests for version mismatch rejection and upgrade guidance.
- [x] N3.4 Remove legacy fixture fields not allowed by v2 contract.
- Done.

### [x] N4 — Secrets baseline completion
- [x] N4.1 Centralize required secrets list for API, auth, cert encryption, JWT.
- [x] N4.2 Add startup checks for all services (API + UI + inference process).
- [x] N4.3 Add `.env.example` updates for mandatory secrets.
- [x] N4.4 Add CI secret presence check with fail-fast job.
- Done when: service startup/deploy hard-fails on missing required secrets outside `TEST_MODE`.

### [x] N7 — Remove dummy neural inference logic in prod path
- [x] N7.1 Replace heuristic fallback generation in `neural_ir_synthesizer.py` with model-only path for production mode.
- [x] N7.2 Replace heuristic entity extraction fallback in `legal_bert_extraction.py` production path.
- [x] N7.3 Enforce deterministic decode params for production inference (`temperature=0`, stable beams, fixed seed).
- [x] N7.4 Add integration test proving production mode fails if model assets missing.
- [x] N7.5 Wire production service config to pinned trained checkpoint paths (replace remote defaults).
- Done when: production path uses trained checkpoints only and no heuristic synthesis is reachable.

### [x] N8 — Checkpoint integrity enforcement
- [x] N8.1 Define checkpoint manifest format (`checkpoint_manifest.json`) with file hashes.
- [x] N8.2 Validate model/tokenizer hashes at startup and before inference.
- [x] N8.3 Add deterministic error code for checksum mismatch.
- [x] N8.4 Add CI test that tampered checkpoint is rejected.
- Done when: inference start fails on any checkpoint/tokenizer hash mismatch.

## 7-services (API + UI)

### [x] S5 — Headless UI smoke with real event flow
- [x] S5.1 Implement Streamlit headless runner script for deterministic smoke path.
- [x] S5.2 Assert UI status/certificate rendering against backend semantic fingerprint.
- [x] S5.3 Add merge/nightly CI lane for headless UI run (not PR).
- [x] S5.4 Persist UI smoke artifacts (logs/screenshots/json summary).
- Done when: merge gate includes passing headless UI smoke with deterministic summary output.

## 9-infrastructure

### [x] I1 — Deployment manifest validation
- [x] I1.1 Audit `9-infrastructure` manifests for ports, probes, startup commands.
- [x] I1.2 Add automated schema/lint checks for deployment manifests.
- [x] I1.3 Add readiness/liveness integration test in CI.
- Done when: Ops Gate has automated manifest validation and failing configs block merge.

### [x] I2 — Secret management baseline completion
- [x] I2.1 Add environment/secret map for each service and runtime.
- [x] I2.2 Ensure CI injects required secrets for strict lanes.
- [x] I2.3 Add deploy-time secret existence validator script.
- Done when: deployments fail before rollout on missing secret bindings.

### [x] I3 — Alerting aligned to gates/SLOs
- [x] I3.1 Define alerts for demo gate failures, cert verification error rate, latency thresholds.
- [x] I3.2 Wire alert rule files into infrastructure manifests.
- [x] I3.3 Add runbook links for each alert class.
- Done when: alert rules are deployed and linked to release gates with owner + runbook.

## demos/tests/scripts

### [x] D1 — Replace Lane C/D placeholder demos
- [x] D1.1 Implement real shadow neural metrics in `demo_neural_shadow.py` (frozen fixtures, pinned checkpoint hash).
- [x] D1.2 Implement reproducible perf metrics in `demo_perf_smoke.py` with threshold policy.
- [x] D1.3 Add nightly assertions and trend artifact output.
- [x] D1.4 Add goldens/manifest lock behavior for deterministic subset of metrics.
- Done when: Lane C/D are no longer placeholder and produce policy-checked outputs in nightly.

### [x] D3 — Golden governance process
- [x] D3.1 Document approval workflow for golden regeneration.
- [x] D3.2 Require owner approval for `manifest_lock.json` updates.
- [x] D3.3 Add CI check that blocks unauthorized golden drift.
- Done.

## data/training

### [x] T1 — Dataset pinning and checksum lockfiles
- [x] T1.1 Create dataset lockfile with per-split hashes for LexGLUE + doctrine fixtures.
- [x] T1.2 Add training preflight check that compares current data to lockfile.
- [x] T1.3 Add deterministic error on checksum drift.
- Done.

### [x] T3 — Gate-aware training run manifest
- [x] T3.1 Extend `run_manifest.json` to include gate metrics and pass/fail evaluation.
- [x] T3.2 Add threshold config source (`model_gate_thresholds.json`).
- [x] T3.3 Add script to evaluate manifest against release gate criteria.
- Done.

## docs governance

### [x] G1 — Publish route-to-demo and route-to-golden docs
- [x] G1.1 Add API route/demo/golden matrix to canonical RFC docs.
- [x] G1.2 Add links to executable checks (`tests/test_api_contracts.py`).
- [x] G1.3 Verify docs stay in sync with `demos/endpoint_matrix.json`.
- Done.

### [x] G2 — RFC/manifest/CI sync policy
- [x] G2.1 Add contract-change checklist requiring RFC + manifest + workflow updates.
- [x] G2.2 Add CI check that detects contract drift across docs/manifest/routes.
- [x] G2.3 Add CODEOWNERS requirement for contract-impacting files.
- Done.

### [x] G3 — Doctrine compatibility docs
- [x] G3.1 Publish compatibility matrix for `general_v1`, `gdpr_eu_v1`, `contract_ny_v1`.
- [x] G3.2 Document semantic deltas and migration expectations.
- [x] G3.3 Add backward-compatibility policy section with version bump rules.
- Done.
