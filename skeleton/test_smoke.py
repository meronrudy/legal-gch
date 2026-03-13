from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_tenant_operations():
    # Create tenant
    response = client.post("/tenants", json={"id": "test-tenant", "name": "Test Tenant"})
    assert response.status_code == 200
    assert response.json()["tenant"]["id"] == "test-tenant"

    # Get tenant
    response = client.get("/tenants/test-tenant")
    assert response.status_code == 200
    assert response.json()["id"] == "test-tenant"

def test_job_operations():
    # Create job
    response = client.post("/jobs", json={"tenant_id": "test-tenant", "description": "Test job"})
    assert response.status_code == 200
    assert response.json()["job"]["tenant_id"] == "test-tenant"

    # Get jobs
    response = client.get("/jobs/test-tenant")
    assert response.status_code == 200
    assert len(response.json()["jobs"]) == 1

def test_verifier():
    # Verify success
    response = client.post("/verify", json={"code": "valid code"})
    assert response.status_code == 200
    assert "successful" in response.json()["result"]

    # Verify failure
    response = client.post("/verify", json={"code": "code with error"})
    assert response.status_code == 200
    assert "failed" in response.json()["result"]

def test_plugins():
    # Contracts plugin
    response = client.post("/plugins/contracts", json={"data": "contract data"})
    assert response.status_code == 200
    assert "Analyzing contract" in response.json()["result"]

    # ESG plugin
    response = client.post("/plugins/esg", json={"data": "esg data"})
    assert response.status_code == 200
    assert "Evaluating ESG" in response.json()["result"]

    # Invalid plugin
    response = client.post("/plugins/invalid", json={"data": "data"})
    assert response.status_code == 404

if __name__ == "__main__":
    test_tenant_operations()
    test_job_operations()
    test_verifier()
    test_plugins()
    print("All smoke tests passed!")