"""
Certificate generation step for the legal inference pipeline.
Generates and packages formal certificates of IR validity.
"""

from .base import PipelineStep, PipelineContext, StepResult, StepStatus
from typing import Dict, Any, Optional
import logging
import sys
from pathlib import Path

_NEURAL_DIR = Path(__file__).resolve().parents[2] / "neural"
if str(_NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(_NEURAL_DIR))

from cert_gen import CertificateGenerator
from cert_pack import package_certificate
from cert_verify import encrypt_certificate


class CertificateGeneratorStep(PipelineStep):
    """
    Pipeline step for generating formal certificates.

    Creates cryptographic certificates that prove the mathematical guarantees
    of the certified IR, including court-outcome invariance.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__("certificate_generator", config)
        self.cert_gen = None

    def validate_input(self, context: PipelineContext) -> bool:
        """Validate that IR is available and certified."""
        return ("ir" in context.intermediate_results and
                context.intermediate_results["ir"] is not None and
                "certified" in context.intermediate_results and
                context.intermediate_results["certified"] is True)

    async def execute(self, context: PipelineContext) -> StepResult:
        """Generate and package certificate."""
        ir = context.intermediate_results["ir"]

        try:
            if self.cert_gen is None:
                self.cert_gen = CertificateGenerator(self.config.get("coq_dir"))
            # Generate certificate data
            cert_data = self.cert_gen.generate_certificate(ir)

            # Package certificate with IR
            certificate = package_certificate(ir, cert_data)

            # Encrypt certificate for security
            encrypted = encrypt_certificate(certificate)

            metadata = {
                "jurisdiction": context.jurisdiction,
                "certificate_type": "court_outcome_invariance",
                "encryption_enabled": True,
                "cert_data_keys": list(cert_data.keys()) if cert_data else []
            }

            self.logger.info("Certificate generated successfully", extra=metadata)

            return StepResult(
                step_name=self.name,
                status=StepStatus.COMPLETED,
                output={
                    "certificate": certificate,
                    "encrypted_certificate": encrypted,
                },
                metadata=metadata
            )

        except Exception as e:
            self.logger.error(f"Certificate generation failed: {str(e)}")
            return self._error_result(
                f"Certificate generation failed: {str(e)}",
                error_code="CERTIFICATE_GENERATION_FAILED",
                error_class="execution",
                details={"exception_type": type(e).__name__},
            )

    def get_required_inputs(self) -> list[str]:
        """Required inputs for this step."""
        return ["ir", "certified"]

    def get_output_key(self) -> str:
        """Output key for storing results."""
        return "certificate"

    def can_retry(self) -> bool:
        """Certificate generation can be retried."""
        return True

    def get_retry_count(self) -> int:
        """Allow up to 1 retry for certificate generation."""
        return 1
