"""Coq interface used by pipeline certification step."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict

from cert_gen import CertificateGenerator

logger = logging.getLogger(__name__)


class CoqInterface:
    def __init__(self, coq_dir: str | None = None):
        if coq_dir is None:
            repo_root = Path(__file__).resolve().parents[2]
            coq_dir = str(repo_root / "0-kernel" / "3-proofs")
        self.coq_dir = str(Path(coq_dir).resolve())
        self.generator = CertificateGenerator(coq_dir=self.coq_dir)

    def certify_ir_sync(self, ir_json: Dict[str, Any]) -> bool:
        cert = self.generator.generate_certificate(ir_json)
        return bool(cert.get("verified", False))

    async def certify_ir(self, ir_json: Dict[str, Any]) -> bool:
        logger.info("Starting Coq certification for IR")
        return await asyncio.to_thread(self.certify_ir_sync, ir_json)
