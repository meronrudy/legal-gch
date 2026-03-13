# Release Hardening Tracker (Mega-Cutover)

Status fields: `owner`, `status`, `ETA`, `blocking dependencies`, `evidence artifact`, `gate linkage`.
Execution checklist with subtasks: `docs/Remaining-Implementation-TODO.md`.

## 0-kernel (Coq)

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| K1 | platform | done | complete | none | `0-kernel/_CoqProject`, `6-processing/neural/cert_gen.py` (`_q_args`) | Kernel Gate |
| K2 | platform | done | complete | none | `0-kernel/2-evaluation/Evaluator.v`, `0-kernel/2-evaluation/Invariance.v` | Kernel Gate |
| K3 | platform | done | complete | none | `0-kernel/2-evaluation/Invariance.v` (`render_ir`, `parser`, `supported_ir_registry`, `parse_render_roundtrip_supported`), `scripts/validate_coq_kernel.py`, `.github/workflows/ci-cd.yml` | Kernel Gate |
| K4 | platform | done | complete | none | `0-kernel/2-evaluation/Invariance.v` (`outcome_invariance_head_registry_v2`, version constants), `0-kernel/3-proofs/InvarianceRegression.v`, `6-processing/neural/cert_gen.py`, cleanup of stale generated `0-kernel/3-proofs/CertIR_*.v` | Kernel Gate |
| K5 | platform | done | complete | none | `.gitignore` (generated Coq artifact policy) | Kernel Gate / Docs Gate |

## 4-catala (Doctrine Packs)

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| C1 | rules | done | complete | none | `6-processing/neural/catala_wrapper.py` (`_to_catala_payload`), `tests/test_catala_payload_mapping.py`, `4-catala/README.md` | Catala Gate |
| C2 | rules | done | complete | none | `6-processing/neural/catala_wrapper.py` (`CatalaError`, stable codes) | Catala Gate |
| C3 | rules | done | complete | none | `6-processing/neural/catala_wrapper.py` (`DOCTRINE_PACKS`) + `4-catala/*.catala_en` | Catala Gate / Docs Gate |
| C4 | rules | done | complete | none | `scripts/validate_doctrine_packs.py` (`--enable-exec --require-exec`), `tests/test_doctrine_packs.py`, `.github/workflows/ci-cd.yml` | Catala Gate |

## 6-processing/neural

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| N1 | ml-platform | done | complete | none | `6-processing/neural/coq_codec.py`, `6-processing/neural/cert_gen.py` | Certificate Gate |
| N2 | ml-platform | done | complete | none | `6-processing/neural/cert_verify.py` (no assume-pass path) | Certificate Gate |
| N3 | ml-platform | done | complete | none | `6-processing/neural/cert_gen.py`, `6-processing/neural/cert_verify.py`, `6-processing/neural/cert_*.json`, `6-processing/neural/certificate_compatibility_matrix.json`, `scripts/verify_certificate_compatibility.py`, `6-processing/neural/test_cert_reusability.py`, `tests/test_certificate_compatibility.py` | Certificate Gate |
| N4 | security | done | complete | none | `7-services/runtime_secrets.py`, `7-services/api.py`, `7-services/app.py`, `6-processing/neural/inference.py`, `scripts/check_required_secrets.py`, `7-services/.env.example` | Security Gate |
| N5 | ml-platform | done | complete | none | `6-processing/neural/catala_wrapper.py` | Catala Gate |
| N6 | ml-platform | done | complete | none | `6-processing/neural/coq_interface.py` | Certificate Gate |
| N7 | ml | done | complete | none | `6-processing/neural/legal_bert_extraction.py`, `6-processing/neural/neural_ir_synthesizer.py`, `6-processing/neural/neural_realizer.py`, `6-processing/neural/inference.py`, `6-processing/pipeline/steps/*` model path wiring | Model Gate |
| N8 | ml | done | complete | none | `6-processing/neural/checkpoint_integrity.py`, `6-processing/neural/checkpoint_manifest.json`, `scripts/generate_checkpoint_manifest.py`, `scripts/verify_checkpoint_manifest.py`, `tests/test_checkpoint_integrity.py` | Model Gate |

## 6-processing/pipeline

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| P1 | platform | done | complete | none | step modules under `6-processing/pipeline/steps/` (mock fallbacks removed) | Pipeline Gate |
| P2 | platform | done | complete | none | `6-processing/pipeline/steps/base.py` input checks | Pipeline Gate |
| P3 | platform | done | complete | none | `6-processing/pipeline/steps/base.py` deterministic error metadata | Pipeline Gate |
| P4 | platform | done | complete | none | `6-processing/pipeline/orchestrator.py` startup validation | Pipeline Gate |

## 7-services (API + UI)

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| S1 | backend | done | complete | none | `7-services/database.py`, `7-services/api.py`, `scripts/validate_db_schema_version.py`, `tests/test_db_schema_version.py` | API Gate |
| S2 | backend | done | complete | none | `7-services/api.py` (`AuditEvent`, `_log_audit`) | API Gate / Security Gate |
| S3 | backend | done | complete | none | `7-services/api.py` (`_require_request_for_tenant`) | API Gate / Security Gate |
| S4 | backend | done | complete | none | `7-services/api.py`, `7-services/app.py` (`TEST_MODE` only fallback) | API Gate |
| S5 | frontend | done | complete | none | `scripts/run_ui_smoke.py`, `.github/workflows/ci-cd.yml` (merge/nightly), `.benchmarks/ui-smoke-*` artifacts | UI Gate |

## 9-infrastructure

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| I1 | infra | done | complete | none | `scripts/validate_infra_manifests.py`, `tests/test_infra_validation.py`, `.github/workflows/ci-cd.yml` | Ops Gate |
| I2 | infra | done | complete | none | `docs/Deployment-Secrets-Map.md`, `scripts/check_required_secrets.py`, `scripts/validate_secrets_config.py`, `.github/workflows/ci-cd.yml` | Security Gate / Ops Gate |
| I3 | infra | done | complete | none | `9-infrastructure/monitoring/alert_rules.yml`, `docs/Alert-Runbook.md`, `scripts/validate_alert_rules.py`, `tests/test_infra_validation.py` | Ops Gate |
| I4 | infra | done | complete | none | `.github/workflows/ci-cd.yml` pip/opam caches | Ops Gate |

## demos/tests/scripts

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| D1 | qa-ml | done | complete | none | `demos/demo_neural_shadow.py`, `demos/demo_perf_smoke.py`, `.benchmarks/*`, `demos/goldens/demo_neural_shadow.json` | Demo Gate |
| D2 | qa | done | complete | none | `scripts/verify_determinism.py` multi-run perturbation | Demo Gate |
| D3 | qa | done | complete | none | `docs/Golden-Governance.md`, `.github/CODEOWNERS`, `.github/workflows/ci-cd.yml` | Docs Gate |
| D4 | qa | done | complete | none | `demos/endpoint_matrix.json`, `tests/test_api_contracts.py` | Demo Gate / API Gate |

## data/training

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| T1 | mlops | done | complete | none | `data/dataset_lock.json`, `6-processing/neural/dataset_lock.py`, `scripts/generate_dataset_lock.py`, `scripts/verify_dataset_lock.py` | Training Gate |
| T2 | mlops | done | complete | none | `train_lexglue.py` uncapped defaults (`0`) + fixed seed | Training Gate |
| T3 | mlops | done | complete | none | `data/model_gate_thresholds.json`, `6-processing/neural/train_lexglue.py`, `scripts/evaluate_training_manifest.py` | Training Gate |

## docs governance

| ID | owner | status | ETA | blocking dependencies | evidence artifact | gate linkage |
|---|---|---|---|---|---|---|
| G1 | eng-prod | done | complete | none | `demos/endpoint_matrix.json`, `tests/test_api_contracts.py`, `docs/RFC-0001-Coq-Certified-Legal-AI-Master-Spec.md` | Docs Gate |
| G2 | eng-prod | done | complete | none | `docs/Contract-Change-Checklist.md`, `scripts/check_contract_sync.py`, `.github/CODEOWNERS`, `.github/workflows/ci-cd.yml` | Docs Gate |
| G3 | eng-prod | done | complete | none | `docs/RFC-0001-Coq-Certified-Legal-AI-Master-Spec.md` (Appendix G) | Docs Gate |
