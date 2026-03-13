# Deployment Secrets Map

## Runtime Secrets

| Secret | Purpose | Required In |
|---|---|---|
| `SECRET_KEY` | JWT signing for API auth | API service, auth module |
| `CERTIFICATE_ENCRYPTION_KEY` | Certificate encrypt/decrypt key | neural cert verification/generation paths |
| `API_KEY` | Service API auth token (infra wiring) | docker-compose, k8s manifests |
| `SECRET_TOKEN` | Service shared secret token (infra wiring) | docker-compose, k8s manifests |

## Runtime Model Config (non-secret but required for prod determinism)

| Env var | Purpose |
|---|---|
| `LEGAL_BERT_MODEL_PATH` | Pinned local checkpoint for entity extraction |
| `IR_SYNTHESIZER_MODEL_PATH` | Pinned local checkpoint for IR synthesis |
| `REALIZER_MODEL_PATH` | Pinned local checkpoint for text realization |
| `VERIFY_CHECKPOINT_HASH` | Enforce checkpoint manifest validation (`1` in strict/prod) |

## Locations

- Local env template: `7-services/.env.example`
- CI secret checks: `scripts/check_required_secrets.py`
- Kubernetes secret config validation: `scripts/validate_secrets_config.py`
- K8s secret file: `9-infrastructure/kubernetes/secrets.yaml`

## Policy

1. Required secrets MUST be present for merge/nightly strict lanes.
2. Placeholder secret literals MUST NOT remain in deployment config.
3. Secrets MUST be injected via environment/secret stores, not hardcoded in source.
