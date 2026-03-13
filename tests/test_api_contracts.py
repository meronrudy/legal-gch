import json
import os
import sys
from pathlib import Path


def _load_api_routes():
    repo_root = Path(__file__).resolve().parents[1]
    services_path = repo_root / "7-services"
    if str(services_path) not in sys.path:
        sys.path.insert(0, str(services_path))

    os.environ.setdefault("TEST_MODE", "1")
    os.environ.setdefault("SECRET_KEY", "test-only-secret")
    os.environ.setdefault("CERTIFICATE_ENCRYPTION_KEY", "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=")
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

    import api as api_module

    routes = set()
    for route in api_module.app.routes:
        path = getattr(route, "path", None)
        methods = getattr(route, "methods", set())
        if not path or not methods:
            continue
        if path.startswith("/openapi") or path.startswith("/docs") or path.startswith("/redoc"):
            continue
        for method in methods:
            if method in {"HEAD", "OPTIONS"}:
                continue
            routes.add(f"{method} {path}")
    return routes


def test_endpoint_matrix_covers_all_public_routes():
    repo_root = Path(__file__).resolve().parents[1]
    matrix_path = repo_root / "demos" / "endpoint_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    mapped = matrix.get("routes", {})

    api_routes = _load_api_routes()
    missing = sorted(route for route in api_routes if route not in mapped)
    assert not missing, f"Routes missing endpoint-to-demo mapping: {missing}"

    for route, demos in mapped.items():
        assert demos, f"Route {route} must map to at least one demo"
