# Secrets Baseline

Required secrets in non-test mode:

- `SECRET_KEY`: JWT signing key for API auth.
- `CERTIFICATE_ENCRYPTION_KEY`: urlsafe-base64-encoded 32-byte key used for certificate encryption/decryption.

Source-of-truth module:
- `7-services/runtime_secrets.py` (`REQUIRED_RUNTIME_SECRETS`, `require_runtime_secrets`)

Optional feature flags:

- `CATALA_ENABLE_EXEC`: when `1`, run Catala executable path in wrapper.

Rules:

1. Services MUST fail startup if required secrets are missing and `TEST_MODE` is not enabled.
2. CI merge/nightly lanes MUST validate required secrets before running strict gates.
3. Local development MAY use `TEST_MODE=1` for deterministic non-secret demo execution.
