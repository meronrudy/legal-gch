#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_yaml(path: Path):
    return list(yaml.safe_load_all(path.read_text(encoding="utf-8")))


def main() -> int:
    errors: list[str] = []

    compose_path = REPO_ROOT / "9-infrastructure" / "deployment" / "docker-compose.yml"
    compose = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    services = compose.get("services", {})
    for name in ["streamlit-app", "neural-service"]:
        if name not in services:
            errors.append(f"COMPOSE_SERVICE_MISSING:{name}")
            continue
        if "healthcheck" not in services[name]:
            errors.append(f"COMPOSE_HEALTHCHECK_MISSING:{name}")

    k8s_dir = REPO_ROOT / "9-infrastructure" / "kubernetes"
    streamlit_dep = _load_yaml(k8s_dir / "streamlit-deployment.yaml")[0]
    neural_dep = _load_yaml(k8s_dir / "neural-deployment.yaml")[0]
    for dep, name in [(streamlit_dep, "streamlit"), (neural_dep, "neural")]:
        containers = dep.get("spec", {}).get("template", {}).get("spec", {}).get("containers", [])
        if not containers:
            errors.append(f"K8S_CONTAINER_MISSING:{name}")
            continue
        container = containers[0]
        if "readinessProbe" not in container:
            errors.append(f"K8S_READINESS_MISSING:{name}")
        if "livenessProbe" not in container:
            errors.append(f"K8S_LIVENESS_MISSING:{name}")

    services_docs = _load_yaml(k8s_dir / "services.yaml")
    service_names = {doc.get("metadata", {}).get("name") for doc in services_docs if isinstance(doc, dict)}
    for name in ["streamlit-service", "neural-service"]:
        if name not in service_names:
            errors.append(f"K8S_SERVICE_MISSING:{name}")

    ingress = _load_yaml(k8s_dir / "ingress.yaml")[0]
    rules = ingress.get("spec", {}).get("rules", [])
    paths = []
    for rule in rules:
        for path in rule.get("http", {}).get("paths", []):
            paths.append(path.get("path"))
    for required in ["/", "/api"]:
        if required not in paths:
            errors.append(f"INGRESS_PATH_MISSING:{required}")

    if errors:
        for err in errors:
            print(err)
        return 1
    print("INFRA_MANIFESTS_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
