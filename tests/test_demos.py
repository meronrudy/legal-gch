import json
import os
from pathlib import Path

from demos.harness import get_demo_entry, iter_demos_by_gate, load_manifest, validate_manifest, run_demo_by_name


PR_CRITICAL_FEATURES = {
    "normative_ir",
    "court_outcome_surface",
    "certificate_pipeline",
    "catala_validation",
    "paraphrase_invariance",
    "non_equivalence",
    "certificate_reuse",
    "failure_taxonomy",
}


def test_manifest_schema():
    manifest = load_manifest()
    validate_manifest(manifest)

    names = [entry["name"] for entry in manifest.get("demos", [])]
    assert len(names) == len(set(names)), "Manifest demo names must be unique"


def test_feature_matrix_consistency():
    manifest = load_manifest()
    demo_names = {entry["name"]: entry for entry in manifest.get("demos", [])}

    matrix_path = Path(__file__).resolve().parents[1] / "demos" / "feature_matrix.json"
    data = json.loads(matrix_path.read_text(encoding="utf-8"))
    features = data.get("features", {})

    for feature, demos in features.items():
        assert demos, f"Feature {feature} has no demos"
        for demo in demos:
            assert demo in demo_names, f"Feature {feature} references missing demo {demo}"

    for feature in PR_CRITICAL_FEATURES:
        demos = features.get(feature, [])
        assert demos, f"PR-critical feature {feature} has no demos"
        pr_demos = [demo for demo in demos if demo_names[demo]["ci_gate"] == "pr"]
        assert pr_demos, f"PR-critical feature {feature} lacks PR-gated demo"


def test_run_pr_gate_demos():
    manifest = load_manifest()
    gate = os.getenv("DEMO_CI_GATE", "pr")
    entries = [entry for entry in iter_demos_by_gate(gate, manifest) if entry.get("deterministic", True)]

    assert entries, f"No demos selected for gate {gate}"

    for entry in entries:
        result = run_demo_by_name(entry["name"])
        assert result["demo_version"] == entry["demo_version"]
        assert result["success"] is True, f"Demo failed: {entry['name']}"
