# Alert Runbook

This runbook maps monitoring alerts to release gates and operational triage actions.

## HighErrorRate
- Gate linkage: `ops_gate`
- Trigger: `rate(app_errors_total[5m]) > 0.1`
- Immediate checks:
  1. Inspect API error logs for top error class.
  2. Run `python3 scripts/run_all_demos.py --gate pr` to confirm contract regressions.
  3. Verify database connectivity and auth secret availability.

## HighInferenceLatency
- Gate linkage: `slo_gate`
- Trigger: `histogram_quantile(0.95, rate(app_request_duration_seconds_bucket[5m])) > 2`
- Immediate checks:
  1. Inspect `inference_duration_seconds` by step label.
  2. Verify Coq/Catala process health and queue depth.
  3. Run `python3 demos/demo_perf_smoke.py` equivalent via nightly lane.

## PipelineExecutionErrors
- Gate linkage: `pipeline_gate`
- Trigger: `increase(inference_errors_total{type="pipeline_failed"}[5m]) > 0`
- Immediate checks:
  1. Inspect orchestrator fail-fast error payloads (`error_code`, `details`).
  2. Validate step dependency graph by restarting service (startup validation must pass).
  3. Execute `python3 scripts/run_all_demos.py --gate pr`.

## CertificateVerificationErrors
- Gate linkage: `certificate_gate`
- Trigger: `increase(inference_errors_total{type="cert_verification"}[5m]) > 0`
- Immediate checks:
  1. Run `python3 -m pytest -q 6-processing/neural/test_cert_reusability.py`.
  2. Confirm Coq toolchain availability and `CERTIFICATE_ENCRYPTION_KEY`.
  3. Re-verify known-good certificate bundle.

## RateLimitExceeded
- Gate linkage: `security_gate`
- Trigger: `increase(app_errors_total{type="rate_limit"}[5m]) > 5`
- Immediate checks:
  1. Verify traffic source and tenant distribution.
  2. Confirm no auth bypass or abusive token activity.
  3. Adjust temporary limits only with incident ticket and rollback window.
