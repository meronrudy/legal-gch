# RFC-0001: Coq-Certified Legal AI Master Specification (v1)

## 1. RFC Metadata

| Field | Value |
|---|---|
| RFC ID | RFC-0001 |
| Title | Coq-Certified Legal AI Master Specification |
| Status | Draft |
| Version | v1.0.0 |
| Audience | Engineering + ML |
| Scope Mode | Current State + Target State |
| Created | March 8, 2026 |
| Last Updated | March 8, 2026 |
| Canonical File | `docs/RFC-0001-Coq-Certified-Legal-AI-Master-Spec.md` |
| Supersedes | None |
| Source References | `docs/Coq-Certified-Legal-AI-Roadmap-and-Specifications.md`, `docs/Coq-Certified-Legal-AI-Product-Scope.md`, `docs/Normative-IR-Court-Outcome-Surface-Design.md`, `docs/README_API.md` |

### 1.1 Normative Language
This RFC uses RFC-style requirement levels:
- **MUST**: required for acceptance.
- **SHOULD**: strong recommendation; deviations require rationale.
- **MAY**: optional.

### 1.2 Compatibility Policy
This RFC defines **Contract Version v1** for the following public contracts:
- REST API contract.
- Pipeline step interface contract.
- Normative IR and outcome surface contract.
- Certificate artifact contract.
- Training CLI contract.

Backward compatibility rules:
- v1-compatible changes MAY add optional fields.
- v1-compatible changes MUST NOT remove/rename existing required fields.
- Breaking changes MUST increment contract major version and add migration notes.

---

## 2. Abstract
This RFC defines the single implementation-ready specification for the Coq-Certified Legal AI platform. It consolidates the as-built repository state and target-state roadmap across:
- Coq kernel and proofs.
- Catala validation/evaluation integration.
- Neural training and inference.
- Pipeline orchestration.
- Service API, authentication, and tenancy.
- Infrastructure, observability, security, and release governance.

This document is decision complete for implementers and introduces explicit release gates with measurable acceptance criteria.

---

## 3. Context and Problem Statement
The repository currently contains multiple design and scope documents, but contracts are distributed and partially divergent from code-level behavior. Engineering needs a single source of truth that:
- Anchors every external contract to concrete files.
- Distinguishes as-built behavior from target behavior.
- Defines measurable release gates.
- Specifies compatibility and change-control rules.

### 3.1 Problem Statement
Without a single canonical RFC, the system risks:
- Interface drift between API/docs/pipeline.
- Unclear acceptance criteria for production readiness.
- Inconsistent interpretation of determinism and certification guarantees.
- Incomplete traceability from legal-AI guarantees to executable checks.

---

## 4. Goals
This RFC MUST:
1. Define the canonical v1 contracts for API, pipeline, IR, outcomes, certificates, and training CLI.
2. Document as-built architecture from repository truth.
3. Define target-state deltas and migration phases.
4. Define hard go/no-go release gates with evidence requirements.
5. Define governance and change-control requirements.

---

## 5. Non-Goals
This RFC does not:
1. Provide legal advice or legal interpretation.
2. Define full contract drafting beyond clause-level determinacy pipeline behavior.
3. Commit to new model architectures beyond current repository boundary.
4. Replace operational runbooks for incident response tooling; it references required controls and evidence only.

---

## 6. Current State (As-Built) Architecture

### 6.1 Source-of-Truth Mapping
| Module | Repository Source |
|---|---|
| Coq kernel + proofs | `0-kernel` |
| Catala legal rules | `4-catala` |
| Neural train/infer/cert | `6-processing/neural` |
| Orchestration contracts | `6-processing/pipeline` |
| Service API + auth + DB | `7-services` |
| Deployment + monitoring | `9-infrastructure` |

### 6.2 As-Built Component Inventory
1. **Formal kernel**: Coq definitions and evaluation/invariance theorems in `0-kernel`.
2. **Neural layer**: extraction, IR synthesis, realization, training scripts, certificate generation/verification.
3. **Pipeline layer**: asynchronous step-based orchestrator (`PipelineOrchestrator`).
4. **API layer**: FastAPI service with JWT auth, tenant/user models, processing endpoints.
5. **Ops layer**: Docker, Kubernetes manifests, Prometheus/Logstash/ELK config.

### 6.3 As-Built Execution Flow
```mermaid
graph TD
    A[Input Text] --> B[Entity Extractor]
    B --> C[IR Synthesizer]
    C --> D[Catala Validator]
    D --> E[Outcome Computer]
    E --> F[Text Realizer]
    F --> G[Coq Certifier]
    G --> H[Certificate Generator]
    H --> I[API Result Endpoints]
```

### 6.4 As-Built Contract Closure Status
Hardening deltas tracked in this RFC are implemented and closed in the repository baseline:
1. Pipeline Catala validator contract is resolved and validated in CI (`6-processing/pipeline/steps/catala_validator.py`, `scripts/validate_doctrine_packs.py`).
2. API neural import path is repo-correct (`6-processing/neural`) with deterministic `TEST_MODE`-only stub behavior.
3. Processing lifecycle storage is durable via SQLAlchemy-backed tables (`processing_requests`, `processing_artifacts`, `audit_events`).
4. Certificate verification paths fail closed in strict mode and enforce schema/provenance checks.
5. Coq renderer/parser and invariance theorem path are compiled in strict CI (`scripts/validate_coq_kernel.py --strict`).

Residual risk is now operational drift (toolchain/version drift), controlled by Section 15 gates and CI checks.

---

## 7. Target State Architecture and Delta Plan

### 7.1 Target Architecture
The target architecture preserves the current layered model but hardens contracts and production-readiness controls:
1. Contract-stable API service.
2. Deterministic pipeline contracts and import paths.
3. Coq/Catala verification paths that fail closed.
4. Reproducible model training/evaluation with formal gate thresholds.
5. Observable and secure deployment baseline.

### 7.2 Delta Plan
| Delta ID | Current State | Target State | Phase | Owner |
|---|---|---|---|---|
| D1 | Closed in v1: pipeline Catala validator module present and contract-tested | Maintain compatibility and strict validator checks in PR/merge/nightly gates | Baseline | Pipeline |
| D2 | Closed in v1: API neural import path aligned to repository layout | Keep `TEST_MODE` stub explicitly isolated; no production fallback | Baseline | Services |
| D3 | Closed in v1: durable DB-backed processing state and artifacts | Schema version contract enforced via `schema_versions` + startup/CI validation | Baseline | Services |
| D4 | Closed in v1: strict certificate verification fail-closed | Certificate backward-compatibility sweep enforced via fixture matrix + CI script | Baseline | Neural/Kernel |
| D5 | Closed in v1: canonical IR mapping validated across Coq/Python adapters | Expanded cross-jurisdiction fixture corpus enforced via fixture registry + CI validation | Baseline | Kernel/Neural |
| D6 | Closed in v1: RFC-0001 used as canonical contract source | Enforce change-control linkage in every contract-affecting PR | Baseline | Eng Governance |

### 7.3 Phased Migration Table
- **Baseline (implemented)**: D1, D2, D3, D4, D5, D6.
- **Phase Next (near-term hardening)**: additional doctrine packs beyond `GENERAL`/`GDPR_EU`/`CONTRACT_NY` with fixture registry updates.
- **Phase Scale (future)**: deployment hardening, SLA evidence, policy automation.

---

## 8. Normative IR and Court Outcome Surface Specification

### 8.1 Canonical IR Contract (v1)
The IR contract MUST be a typed object with fields equivalent to Coq kernel semantics.

Required top-level fields:
- `atoms` (array)
- `defs` (array of term-definition pairs)
- `jurisdiction` (enum)

#### 8.1.1 Canonical Enums
- `modality`: `MUST`, `MUST_NOT`, `MAY`, `SHOULD`
- `trigger`: `AWARENESS`, `DISCOVERY`, `OCCURRENCE`
- `jurisdiction`: `GENERAL`, `GDPR_EU`, `CONTRACT_NY`
- `exception`: `UNLESS_PROHIBITED_BY_LAW`

#### 8.1.2 Atom Contract (v1)
Each atom MUST include:
- `id` (string)
- `actor` (string)
- `modality` (enum)
- `action` (string)
- `object` (string)
- `recipient` (string)
- `trigger` (enum)
- `deadline` (`{ "DURATION": <nat> }` or `{ "FIXED": "<date>" }`)
- `exceptions` (array of enum)
- `scope_defined_terms` (array of string)
- `evidence_list` (array of `(doc, span)`)
- `conf_info` (nullable)
- `clauses` (array of typed clause descriptors)

### 8.2 Court Outcome Surface Contract (v1)
Required outcome fields:
- `obligation_exists` (bool)
- `breach` (bool)
- `liability` (bool)
- `remedy` (`DAMAGES`, `INJUNCTIVE_RELIEF`, `SPECIFIC_PERFORMANCE`, `NONE`)
- `remedy_amount` (nat)
- `defense` (`EXCEPTION_APPLIES`, `DEFENSE_PRESERVED`, `DEFENSE_WAIVED`)

### 8.3 Determinism and Invariance Requirements
1. Equivalent IRs MUST produce identical outcomes under identical scenarios.
2. Renderer/parser invariance assumptions MUST be explicit in certificate payload.
3. Evaluation MUST be pure with respect to `(ir, scenario)` input.

### 8.4 Canonical Valid IR Example (v1)
```json
{
  "jurisdiction": "GENERAL",
  "atoms": [
    {
      "id": "conf1",
      "actor": "partyA",
      "modality": "MUST_NOT",
      "action": "disclose",
      "object": "trade_secrets",
      "recipient": "partyB",
      "trigger": "OCCURRENCE",
      "deadline": {"DURATION": 0},
      "exceptions": [],
      "scope_defined_terms": [],
      "evidence_list": [],
      "conf_info": {
        "confidentiality_object": "trade_secrets",
        "disclosure_triggers": ["OCCURRENCE"]
      },
      "clauses": []
    }
  ],
  "defs": []
}
```

### 8.5 Canonical Invalid IR Example
```json
{
  "jurisdiction": "GENERAL",
  "atoms": "invalid_string_instead_of_list"
}
```

### 8.6 IR Contract Compatibility Notes
Given current repository drift risk, implementations MUST publish adapter mapping when translating between:
- Python IR object forms used in neural/catala layers.
- Coq kernel `normative_ir` and `atom` records.

---

## 9. Neural Training and Evaluation Specification

### 9.1 Supported Datasets and Tasks
`6-processing/neural/train_lexglue.py` defines:
- `ledgar`
- `ecthr_a`
- `case_hold`

Expected local datasets:
- `data/ledgar`
- `data/ecthr_a`
- `data/case_hold`

### 9.2 Training CLI Contract (v1)
Required/important flags:
- `--data-dir`
- `--output-dir`
- `--tasks`
- `--encoder-model`
- `--mc-model`
- `--epochs`
- `--batch-size`
- `--gradient-accumulation-steps`
- `--learning-rate`
- `--weight-decay`
- `--max-length`
- `--logging-steps`
- `--seed`
- `--fp16`
- `--use-cpu`
- `--max-train-samples`
- `--max-eval-samples`
- `--dry-run`

### 9.3 Artifact Contract
Per task output directory MUST contain at minimum:
- `config.json`
- model weights (`model.safetensors`)
- tokenizer artifacts
- `training_args.bin`
- checkpoints with `trainer_state.json`

Default output root:
- `6-processing/neural/models/lexglue/{task}`

### 9.4 Baseline Results (as-built evidence)
From full run completed March 3, 2026:
- LEDGAR: `eval_accuracy=0.8522`, `eval_loss=0.6312`
- ECtHR_A: `eval_micro_f1=0.6425`, `eval_subset_accuracy=0.4970`, `eval_loss=0.1781`
- CaseHOLD: `eval_accuracy=0.7800`, `eval_loss=0.5849`

### 9.5 Model Gate Thresholds (v1)
For release gate pass:
- LEDGAR validation accuracy MUST be `>= 0.80`.
- ECtHR_A validation micro-F1 MUST be `>= 0.60`.
- CaseHOLD validation accuracy MUST be `>= 0.75`.

### 9.6 Reproducibility Requirements
1. Training commands MUST pin all CLI hyperparameters in run logs.
2. `trainer_state.json` MUST be retained for evidence.
3. Runs SHOULD include multi-seed report (`>=3` seeds) before production release.

---

## 10. Inference Pipeline Specification

### 10.1 Core Interfaces
Source: `6-processing/pipeline/steps/base.py`
- `PipelineContext`
- `PipelineStep`
- `StepResult`
- `StepStatus`

### 10.2 PipelineContext Contract
Fields:
- `input_text: str`
- `jurisdiction: str`
- `scenario: Optional[Dict[str, Any]]`
- `intermediate_results: Dict[str, Any]`
- `config: Dict[str, Any]`

### 10.3 Step Status Contract
Allowed values:
- `pending`
- `running`
- `completed`
- `failed`
- `skipped`

### 10.4 Default Step Order
The orchestrator defines this order:
1. `entity_extractor`
2. `ir_synthesizer`
3. `catala_validator`
4. `outcome_computer`
5. `text_realizer`
6. `coq_certifier`
7. `certificate_generator`

### 10.5 Step I/O Contract Matrix
| Step | Required Inputs | Output Key |
|---|---|---|
| `entity_extractor` | `input_text`, `jurisdiction` | `entities` |
| `ir_synthesizer` | `input_text`, `jurisdiction` | `ir` |
| `catala_validator` | `ir` | `ir_valid` |
| `outcome_computer` | `ir`, `ir_valid`, `scenario` | `outcome` |
| `text_realizer` | `ir` | `realized_text` |
| `coq_certifier` | `ir`, `ir_valid` | `certified` |
| `certificate_generator` | `ir`, `certified` | `certificate` |

### 10.6 Retry/Timeout/Failure Contract
- Orchestrator default `timeout` is 1800s.
- Step retries use exponential backoff with per-step retry limits.
- With `fail_fast=true`, first step failure MUST terminate pipeline execution.

### 10.7 Delta Requirement for Current Gap
Before release gate pass, the pipeline MUST resolve step-module placement mismatch for `catala_validator` (Section 6.4, D1).

---

## 11. API and Auth Specification

### 11.1 API Service Contract Version
API contract version is **v1** and anchored to `7-services/api.py`.

### 11.2 Authentication Contract
- JWT algorithm: `HS256`.
- Access token expiry: 30 minutes.
- Auth header format: `Authorization: Bearer <token>`.

### 11.3 Tenancy and Authorization
- Every processing record is tenant-scoped by `tenant_id`.
- Admin-only routes MUST enforce role check.
- Non-admin users MUST NOT create admins after initial bootstrap.

### 11.4 Endpoint Contract (Canonical)
| Method | Path | Auth | Request Model | Response Model |
|---|---|---|---|---|
| GET | `/` | No | none | health object |
| POST | `/tenants` | Yes (admin) | `TenantCreate` | `TenantResponse` |
| GET | `/tenants` | Yes | none | `list[TenantResponse]` |
| POST | `/auth/register` | No | `UserCreate` | `UserResponse` |
| POST | `/auth/login` | No | `UserLogin` | `Token` |
| POST | `/api/upload-text` | Yes | `UploadTextRequest` | `ProcessingResponse` |
| POST | `/api/process/{processing_id}` | Yes | `ProcessRequest` | `ProcessingResponse` |
| GET | `/api/results/{processing_id}/ir` | Yes | none | `ResultResponse` |
| GET | `/api/results/{processing_id}/outcome` | Yes | none | `ResultResponse` |
| GET | `/api/results/{processing_id}/realized-text` | Yes | none | `ResultResponse` |
| GET | `/api/results/{processing_id}/certificate` | Yes | none | `ResultResponse` |

### 11.5 Request/Response Schema Notes (v1)
`UploadTextRequest`:
- `text` (1..100000 chars)
- `jurisdiction` (default `GENERAL`)

`ProcessRequest`:
- `jurisdiction`
- `scenario` (optional object)

`ResultResponse`:
- `status` string
- `data` optional

### 11.6 API Compatibility and Versioning Rules
1. Existing response keys in v1 MUST remain stable.
2. New optional fields MAY be added.
3. Breaking changes MUST be versioned and documented in RFC changelog.

### 11.7 Persistence Schema Version Contract
1. API persistence schema uses component key `api_persistence` with schema version `1`.
2. `7-services/database.py` MUST maintain table `schema_versions(component, version, updated_at)` as source-of-truth.
3. Service startup MUST fail-fast on schema mismatch (`DB_SCHEMA_VERSION_MISMATCH`).
4. CI/Release gates MUST execute `scripts/validate_db_schema_version.py --strict`.

---

## 12. Infrastructure, Deployment, and Observability Specification

### 12.1 Deployment Artifacts
- Docker Compose: `9-infrastructure/deployment/docker-compose.yml`
- Dockerfiles: `Dockerfile.api`, `Dockerfile.neural`, `Dockerfile.streamlit`
- Kubernetes: `9-infrastructure/kubernetes/*.yaml`
- Monitoring: `9-infrastructure/monitoring/*.yml`, `*.conf`

### 12.2 Required Deploy-Time Controls
1. Secrets MUST be injected from environment or secret managers, not hardcoded.
2. Image references MUST be pinned by digest or immutable tag for release.
3. Readiness/liveness checks SHOULD be defined for deployed services.

### 12.3 Observability Contract
Metrics exposed/consumed:
- Request counters and latency histograms (`app_*`, `inference_*`).
- Alert rules for high error rate and high latency.
- Log forwarding through Logstash to Elasticsearch.

### 12.4 Deployment Validation Requirements
- Compose config MUST parse successfully.
- K8s manifests MUST pass dry-run validation in target cluster context.
- Monitoring rule files MUST be syntactically valid.

---

## 13. Security and Compliance Specification

### 13.1 Security Requirements
1. JWT secret MUST be non-default in non-dev environments.
2. Tenant data isolation MUST be enforced at all result-access endpoints.
3. Certificate artifacts MUST include integrity hash and verification metadata.
4. Demo “assume pass” behavior for missing verification tools MUST be disabled for production.

### 13.2 Compliance Baseline
- Data handling controls SHOULD align with GDPR/CCPA requirements documented in product docs.
- Auditability MUST include evidence pointers in IR where applicable.

### 13.3 Known Security Gaps (As-Built)
1. Default secret fallback exists.
2. Certificate verification path may return pass on tool unavailability.
3. In-memory result store has no durable audit trail by default.

---

## 14. Reliability and SLO/SLA Specification

### 14.1 Availability and Reliability Targets
- API availability target (post-hardening): `>= 99.9%` monthly.
- Processing success rate target: `>= 99%` for valid inputs.

### 14.2 Latency Targets
- API p95 request latency (non-training endpoints): `< 2s` under expected load.
- Inference p95 SHOULD be tracked separately by jurisdiction and payload class.

### 14.3 Error Budget and Escalation
- Error budget burn alerts SHOULD trigger when 5-minute error rate exceeds configured thresholds.
- Repeated gate failures MUST block release candidate promotion.

---

## 15. Release Gates and Acceptance Criteria

A release candidate MUST pass all gates.

### 15.1 Kernel Gate
**Criteria**
- Coq core files and invariance proofs compile in release environment.
- Certificate verification path enforces fail-closed in non-dev mode.

**Evidence Commands**
```bash
cd 0-kernel
make
```

### 15.2 IR Gate
**Criteria**
- Valid IR examples pass schema/semantic validation.
- Invalid IR examples fail validation.
- Deterministic outcome behavior under repeated evaluation.

**Evidence Commands**
```bash
python3 -m pytest 6-processing/neural/test_integration.py -q
```

### 15.3 Model Gate
**Criteria**
- LEDGAR `eval_accuracy >= 0.80`
- ECtHR_A `eval_micro_f1 >= 0.60`
- CaseHOLD `eval_accuracy >= 0.75`

**Evidence Commands**
```bash
jq '{best_metric, final: (.log_history[] | select(has("eval_accuracy") or has("eval_micro_f1")))}' \
  6-processing/neural/models/lexglue/ledgar/checkpoint-15000/trainer_state.json
jq '{best_metric, final: (.log_history[] | select(has("eval_micro_f1")))}' \
  6-processing/neural/models/lexglue/ecthr_a/checkpoint-2250/trainer_state.json
jq '{best_metric, final: (.log_history[] | select(has("eval_accuracy")))}' \
  6-processing/neural/models/lexglue/case_hold/checkpoint-11250/trainer_state.json
```

### 15.4 API Gate
**Criteria**
- All documented endpoints are reachable with contract-consistent response shapes.
- Unauthorized access and invalid processing IDs produce expected error codes.

**Evidence Commands**
```bash
python3 -m uvicorn 7-services.api:app --host 0.0.0.0 --port 8000
# Validate with /docs and endpoint smoke tests
```

### 15.5 Ops Gate
**Criteria**
- Compose and K8s manifests are syntactically valid and deployable.
- Monitoring configs and alert rules load successfully.

**Evidence Commands**
```bash
docker compose -f 9-infrastructure/deployment/docker-compose.yml config
kubectl apply --dry-run=client -f 9-infrastructure/kubernetes/
```

### 15.6 Security Gate
**Criteria**
- Non-default JWT secret in deployment config.
- Tenant isolation verification tests pass.
- Certificate tamper test fails as expected.

**Evidence Commands**
```bash
python3 -m pytest 6-processing/neural/test_cert_reusability.py -q
python3 scripts/verify_certificate_compatibility.py --strict
```

### 15.7 Documentation Gate
**Criteria**
- Every normative requirement in this RFC traces to code path(s) or test(s).
- Every public endpoint has an RFC contract entry.

**Evidence**
- Traceability matrix in Appendix E is complete and review-approved.

---

## 16. Risk Register and Failure Modes

| ID | Risk | Likelihood | Impact | Detection | Mitigation |
|---|---|---|---|---|---|
| R1 | Pipeline contract drift across step modules | Medium | High | Startup contract validation failures | Enforce `validate_pipeline()` + CI demo gates |
| R2 | Production fallback to test-mode inference behavior | Low | High | Unexpected uncertified outputs | Keep `TEST_MODE` isolation + startup checks |
| R3 | Coq/Catala unavailable but verification assumed pass | Medium | High | Certification false positives | Fail-closed production mode |
| R4 | IR schema drift between Coq and Python | Medium | High | Validation/compile mismatch | Canonical IR-v1 adapter and gate |
| R5 | DB schema version drift during deployment | Medium | High | `DB_SCHEMA_VERSION_MISMATCH` at startup/CI | `schema_versions` contract + `validate_db_schema_version.py` |
| R6 | Secret misconfiguration | Medium | High | Auth anomalies/security scans | Secret policy + preflight checks |
| R7 | Model regression after retraining | Medium | High | Gate threshold failure | Multi-seed eval + gated release |

### 16.1 Failure-Mode Scenarios (Required)
1. Invalid IR input.
2. Missing processing ID.
3. Unauthorized tenant access.
4. Certificate tampering.
5. Pipeline step failure with fail-fast enabled.

---

## 17. Rollout and Governance

### 17.1 RFC Lifecycle
`Draft -> Review -> Accepted -> Superseded`

### 17.2 Change Control Policy
1. Any code change that alters contracts in Sections 8-12 MUST reference the relevant RFC section ID in PR description.
2. Breaking contract changes MUST include migration notes and version change.
3. Gate thresholds MAY be raised after two successful release cycles with evidence.
4. Contract PRs MUST follow `docs/Contract-Change-Checklist.md`.

### 17.3 Review Cadence
- Quarterly RFC review is REQUIRED.
- Review SHOULD align with roadmap phases and retraining cycles.

### 17.4 Ownership
| Area | Primary Owner |
|---|---|
| Kernel + proof contracts | Formal Methods |
| Neural train/infer contracts | ML Engineering |
| API/auth contracts | Service Engineering |
| Deployment/observability | Platform Engineering |
| RFC governance | Tech Lead / Architecture Council |

---

## 18. Appendices

### Appendix A: Endpoint Matrix
Canonical source for executable mapping: `demos/endpoint_matrix.json` (validated by `tests/test_api_contracts.py`).

| Endpoint | Happy Path Output | Error Cases |
|---|---|---|
| `POST /auth/register` | User record | duplicate user, invalid tenant, admin-creation policy |
| `POST /auth/login` | JWT token | invalid credentials |
| `POST /api/upload-text` | `processing_id` | internal errors |
| `POST /api/process/{id}` | `processing_id` | missing ID, already processed, inference error |
| `GET /api/results/{id}/ir` | IR payload | missing ID, status not processed |
| `GET /api/results/{id}/outcome` | Outcome payload | missing ID, status not processed |
| `GET /api/results/{id}/realized-text` | Text payload | missing ID, status not processed |
| `GET /api/results/{id}/certificate` | Certificate payload | missing ID, status not processed |

### Appendix B: Canonical IR Example (Extended)
```json
{
  "jurisdiction": "GENERAL",
  "atoms": [
    {
      "id": "ind1",
      "actor": "partyA",
      "modality": "MUST",
      "action": "pay",
      "object": "damages",
      "recipient": "partyB",
      "trigger": "OCCURRENCE",
      "deadline": {"DURATION": 30},
      "exceptions": [],
      "scope_defined_terms": [],
      "evidence_list": [],
      "conf_info": null,
      "clauses": []
    }
  ],
  "defs": []
}
```

### Appendix C: Certificate Artifact Example (v2)
```json
{
  "schema_version": "2.0",
  "ir_hash": "<sha256>",
  "semantic_fingerprint": "sha256:<...>",
  "proof_artifact_hash": "sha256:<...>",
  "coq_version": "The Coq Proof Assistant, version 8.13.2",
  "toolchain_manifest": {
    "coqc_executable": "coqc",
    "strict_mode": true
  },
  "verified": true,
  "verification_trace_id": "trace-<id>",
  "theorem_name": "outcome_invariance_for_ir_<hash8>",
  "ir": {"...": "..."}
}
```

### Appendix D: Training CLI Runbook

#### D.1 Full 3-task run (uncapped)
```bash
python3 scripts/verify_dataset_lock.py
cd 6-processing/neural
python3 train_lexglue.py \
  --tasks ledgar ecthr_a case_hold \
  --data-dir /Volumes/128/legal-gch/data \
  --epochs 1 --batch-size 4 --max-length 256 \
  --max-train-samples 0 --max-eval-samples 0 --use-cpu \
  --gate-thresholds-file /Volumes/128/legal-gch/data/model_gate_thresholds.json \
  --fail-on-gate
python3 scripts/evaluate_training_manifest.py \
  --manifest /Volumes/128/legal-gch/6-processing/neural/models/lexglue/run_manifest.json \
  --fail-on-gate
```

#### D.2 Per-task run
```bash
python3 train_lexglue.py --tasks ledgar --data-dir /Volumes/128/legal-gch/data --use-cpu
python3 train_lexglue.py --tasks ecthr_a --data-dir /Volumes/128/legal-gch/data --use-cpu
python3 train_lexglue.py --tasks case_hold --data-dir /Volumes/128/legal-gch/data --use-cpu
```

#### D.3 Output Paths
- `6-processing/neural/models/lexglue/ledgar`
- `6-processing/neural/models/lexglue/ecthr_a`
- `6-processing/neural/models/lexglue/case_hold`

### Appendix E: Deployment and Monitoring Mapping
| Concern | Artifact |
|---|---|
| Compose topology | `9-infrastructure/deployment/docker-compose.yml` |
| K8s workloads | `9-infrastructure/kubernetes/*-deployment.yaml` |
| K8s services/ingress/HPA | `9-infrastructure/kubernetes/services.yaml`, `ingress.yaml`, `hpa.yaml` |
| Secret/config injection | `9-infrastructure/kubernetes/secrets.yaml`, `configmap.yaml` |
| Prometheus scrape/rules | `9-infrastructure/monitoring/prometheus.yml`, `alert_rules.yml` |
| Log ingestion | `9-infrastructure/monitoring/logstash.conf`, `logstash.yml` |

### Appendix F: Traceability Matrix (Gate -> Evidence)
| Gate | Primary Evidence |
|---|---|
| Kernel Gate | `0-kernel` make output + proof artifacts |
| IR Gate | integration tests + invalid IR rejection evidence |
| Model Gate | `trainer_state.json` metrics evidence |
| API Gate | OpenAPI + endpoint smoke tests |
| Ops Gate | compose/k8s validation commands |
| Security Gate | auth + tamper test evidence |
| Documentation Gate | this RFC section-to-source trace review |

### Appendix G: Doctrine Compatibility Matrix
| Doctrine Pack | Version | Scope | Backward Compatibility Rule |
|---|---|---|---|
| `general.catala_en` | `general_v1` | Baseline clause semantics | Additive-only in patch/minor; breaking semantics require major |
| `gdpr_eu.catala_en` | `gdpr_eu_v1` | GDPR-specific confidentiality constraints | Same as above |
| `contract_ny.catala_en` | `contract_ny_v1` | NY contract limitation semantics | Same as above |

Compatibility policy:
1. Minor updates MAY add fields/rules without changing existing outputs for unchanged inputs.
2. Any output-changing semantic rule update MUST bump major version and include migration notes.
3. Catala wrapper output MUST include selected doctrine pack version metadata.

### Appendix H: Catala Typed Payload Mapping (v1)
Canonical producer: `6-processing/neural/catala_wrapper.py` (`_to_catala_payload`).

Top-level required fields:
- `schema_version`
- `jurisdiction`
- `defs`
- `atoms`
- `scenario`

`atoms[]` required fields:
- `id`, `actor`, `modality`, `action`, `object`, `recipient`, `trigger`
- `deadline`, `exceptions`, `clauses`
- `confidentiality.object`, `confidentiality.disclosure_triggers`

`scenario` required fields:
- `incident_time`, `awareness_time`, `notification_time`
- `disclosure_time`, `breach_by_other_time`, `claimed_damages`

Validation and execution policy:
1. Schema validation MUST run before Catala invocation.
2. Merge/nightly CI MUST run with `CATALA_ENABLE_EXEC=1` and executable presence checks.
3. Payload mapping contract tests MUST assert deterministic serialization for fixed inputs.
4. Reference mapping doc: `4-catala/README.md`.

---

## Document Control Notes
1. Existing documentation files remain unchanged and are treated as references.
2. This RFC is the canonical engineering contract source going forward.
3. Implementers MUST treat unresolved as-built deltas in Section 7 as release blockers until gate evidence exists.
4. Golden governance policy is defined in `docs/Golden-Governance.md`.
5. Demo manifest source of truth: `demos/manifest.json`.
6. CI contract gate workflow: `.github/workflows/ci-cd.yml`.
