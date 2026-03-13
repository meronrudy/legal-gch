"""Inference entrypoint built on the modular pipeline."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
from pathlib import Path

from cachetools import TTLCache, cached
from prometheus_client import Counter, Histogram
from logstash_async.handler import AsynchronousLogstashHandler

_THIS_DIR = Path(__file__).resolve().parent
_PROCESSING_DIR = _THIS_DIR.parent
if str(_PROCESSING_DIR) not in sys.path:
    sys.path.insert(0, str(_PROCESSING_DIR))

from pipeline import PipelineOrchestrator

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add Logstash handler if LOGSTASH_HOST is set
logstash_host = os.getenv("LOGSTASH_HOST")
if logstash_host:
    logger.addHandler(AsynchronousLogstashHandler(logstash_host, 5000, database_path=None))

# Prometheus metrics
INFERENCE_COUNT = Counter('inference_requests_total', 'Total inference requests', ['status'])
INFERENCE_LATENCY = Histogram('inference_duration_seconds', 'Inference duration', ['step'])
INFERENCE_ERRORS = Counter('inference_errors_total', 'Total inference errors', ['type'])

# Cache for inference results
inference_cache = TTLCache(maxsize=50, ttl=600)  # 10 minutes TTL

# Global orchestrator instance (lazy loaded)
_orchestrator = None


def _test_mode() -> bool:
    return os.getenv("TEST_MODE", "").lower() in {"1", "true", "yes"}


def _default_model_path(env_name: str, fallback_name: str) -> str:
    return os.getenv(env_name, str(_THIS_DIR / "models" / fallback_name))


def _require_runtime_secrets() -> None:
    if _test_mode():
        return
    required = ["CERTIFICATE_ENCRYPTION_KEY"]
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"MISSING_REQUIRED_SECRETS:{','.join(sorted(missing))}")


def _get_orchestrator() -> PipelineOrchestrator:
    """Get or create the global pipeline orchestrator."""
    global _orchestrator
    if _orchestrator is None:
        _require_runtime_secrets()
        os.environ.setdefault("VERIFY_CHECKPOINT_HASH", "1")
        # Configure orchestrator with default settings
        config = {
            "timeout": 1800.0,  # 30 minutes
            "fail_fast": True,
            "max_retries": 3,
            "entity_extractor": {
                "model_path": _default_model_path("LEGAL_BERT_MODEL_PATH", "legal_bert_finetuned_extended"),
            },
            "ir_synthesizer": {
                "model_path": _default_model_path("IR_SYNTHESIZER_MODEL_PATH", "ir_synthesizer_finetuned_extended"),
            },
            "text_realizer": {
                "model_path": _default_model_path("REALIZER_MODEL_PATH", "realizer_finetuned_extended"),
            },
        }
        _orchestrator = PipelineOrchestrator(config)
        if not _orchestrator.validate_pipeline_sync():
            raise RuntimeError("PIPELINE_VALIDATION_FAILED")
    return _orchestrator


@cached(inference_cache, key=lambda text, jurisdiction, scenario: (text, jurisdiction, json.dumps(scenario or {}, sort_keys=True)))
async def main_async(text: str, jurisdiction: str = "GENERAL", scenario: dict = None):
    """
    Async version of the main inference function using the new pipeline architecture.

    Args:
        text: Legal text to process
        jurisdiction: Jurisdiction for processing
        scenario: Scenario parameters for outcome computation

    Returns:
        Dictionary with inference results
    """
    start_time = time.time()
    INFERENCE_COUNT.labels(status='started').inc()
    logger.info("Inference started", extra={'event': 'inference_start', 'jurisdiction': jurisdiction, 'text_length': len(text)})

    try:
        if scenario is None:
            scenario = {"breach_occurred": True, "damage_amount": 5000}

        # Get the pipeline orchestrator
        orchestrator = _get_orchestrator()

        # Execute the pipeline
        result = await orchestrator.execute_pipeline(text, jurisdiction, scenario)

        # Handle pipeline results
        if not result.success:
            INFERENCE_ERRORS.labels(type='pipeline_failed').inc()
            INFERENCE_COUNT.labels(status='pipeline_failed').inc()
            logger.error("Pipeline execution failed", extra={'event': 'pipeline_failed', 'error': result.error})
            return {
                "error": result.error,
                "ir": result.context.intermediate_results.get("ir"),
                "outcome": None,
                "realized_text": None,
                "certified": False,
                "certificate": None
            }

        # Extract final results
        total_time = time.time() - start_time
        INFERENCE_LATENCY.labels(step='total').observe(total_time)

        final_result = {
            "ir": result.context.intermediate_results.get("ir"),
            "outcome": result.context.intermediate_results.get("outcome"),
            "realized_text": result.context.intermediate_results.get("realized_text"),
            "certified": result.context.intermediate_results.get("certified", False),
            "certificate": result.context.intermediate_results.get("certificate")
        }

        logger.info("Inference completed successfully", extra={
            'event': 'inference_success',
            'total_time': total_time,
            'certified': final_result['certified'],
            'step_count': len(result.step_results)
        })

        INFERENCE_COUNT.labels(status='success').inc()
        return final_result

    except Exception as e:
        logger.error("Inference failed", extra={'event': 'inference_error', 'error': str(e)})
        INFERENCE_ERRORS.labels(type='general_error').inc()
        INFERENCE_COUNT.labels(status='error').inc()
        raise


# Backward compatibility synchronous wrapper
def main(text: str, jurisdiction: str = "GENERAL", scenario: dict = None):
    """
    Synchronous wrapper for backward compatibility.
    """
    import time
    try:
        # Try to run async version in new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(main_async(text, jurisdiction, scenario))
    except RuntimeError as exc:
        # If there's already an event loop, create a task
        if "already running" in str(exc).lower():
            return asyncio.create_task(main_async(text, jurisdiction, scenario))
        raise


if __name__ == "__main__":
    text = "The plaintiff has the right to compensation if the defendant breached the contract."
    result = main(text)
    with open("inference_output.json", "w") as f:
        json.dump(result, f)
