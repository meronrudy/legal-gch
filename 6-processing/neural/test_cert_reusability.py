import json
from pathlib import Path

import pytest

from cert_gen import CERT_SCHEMA_VERSION, CertificateGenerator
from cert_verify import CertificateVerifier


FIXTURE_DIR = Path(__file__).resolve().parent


@pytest.fixture
def sample_ir():
    return {
        "jurisdiction": "GENERAL",
        "atoms": [],
        "defs": [],
    }


@pytest.fixture
def modified_ir():
    return {
        "jurisdiction": "CONTRACT_NY",
        "atoms": [],
        "defs": [],
    }


@pytest.fixture
def generator():
    return CertificateGenerator()


@pytest.fixture
def verifier():
    return CertificateVerifier()


def test_generate_and_verify_immediately(generator, verifier, sample_ir):
    cert = generator.generate_certificate(sample_ir)
    assert cert["schema_version"] == CERT_SCHEMA_VERSION
    assert verifier.verify_certificate(cert) is True


def test_verify_after_ir_modification(generator, verifier, sample_ir, modified_ir):
    cert = generator.generate_certificate(sample_ir)
    cert["ir"] = modified_ir
    assert verifier.verify_certificate(cert) is False

    new_cert = generator.generate_certificate(modified_ir)
    assert verifier.verify_certificate(new_cert) is True


def test_hash_integrity(generator, sample_ir):
    cert = generator.generate_certificate(sample_ir)
    computed_hash = generator._hash_ir(sample_ir)
    assert cert["ir_hash"] == computed_hash


def test_re_generation(generator, verifier, sample_ir):
    cert1 = generator.generate_certificate(sample_ir)
    cert2 = generator.generate_certificate(sample_ir)
    assert cert1["ir_hash"] == cert2["ir_hash"]
    assert cert1["theorem_name"] == cert2["theorem_name"]
    assert verifier.verify_certificate(cert1) is True
    assert verifier.verify_certificate(cert2) is True


def test_tampered_certificate(verifier):
    cert = json.loads((FIXTURE_DIR / "cert_tampered.json").read_text(encoding="utf-8"))
    assert verifier.verify_certificate(cert) is False


def test_schema_version_mismatch_rejected(verifier):
    cert = json.loads((FIXTURE_DIR / "cert_multi_version.json").read_text(encoding="utf-8"))
    assert cert["schema_version"] != CERT_SCHEMA_VERSION
    assert verifier.verify_certificate(cert) is False


def test_simulated_coq_version_update(verifier, sample_ir, generator):
    cert = generator.generate_certificate(sample_ir)
    cert["coq_version"] = "The Coq Proof Assistant, version 8.99"
    # Coq version is metadata and not a verifier rejection criterion in v2.
    assert verifier.verify_certificate(cert) is True


def test_edge_case_empty_ir(generator, verifier):
    empty_ir = {"jurisdiction": "GENERAL", "atoms": [], "defs": []}
    cert = generator.generate_certificate(empty_ir)
    assert verifier.verify_certificate(cert) is True
