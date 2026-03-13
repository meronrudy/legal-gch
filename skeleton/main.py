from fastapi import FastAPI, HTTPException
from models import Tenant, Job
from store import get_tenant, create_tenant, get_jobs_for_tenant, get_job, create_job, update_job
from verifier import verify
from plugins import plugins
from datetime import datetime
import uuid

app = FastAPI(title="FastAPI Skeleton", description="In-memory tenant/job store with Coq verifier and plugins")

@app.post("/tenants")
def create_tenant_endpoint(tenant: Tenant):
    create_tenant(tenant)
    return {"message": "Tenant created", "tenant": tenant}

@app.get("/tenants/{tenant_id}")
def get_tenant_endpoint(tenant_id: str):
    tenant = get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant

@app.post("/jobs")
def create_job_endpoint(job_data: dict):
    tenant_id = job_data.get("tenant_id")
    description = job_data.get("description")
    if not get_tenant(tenant_id):
        raise HTTPException(status_code=400, detail="Tenant not found")
    job = Job(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        status="pending",
        description=description,
        created_at=datetime.utcnow()
    )
    create_job(job)
    return {"message": "Job created", "job": job}

@app.get("/jobs/{tenant_id}")
def get_jobs_endpoint(tenant_id: str):
    return {"jobs": get_jobs_for_tenant(tenant_id)}

@app.post("/verify")
def verify_code_endpoint(data: dict):
    code = data.get("code")
    result = verify(code)
    return {"result": result}

@app.post("/plugins/{plugin_name}")
def run_plugin_endpoint(plugin_name: str, data: dict):
    input_data = data.get("data")
    if plugin_name not in plugins:
        raise HTTPException(status_code=404, detail="Plugin not found")
    result = plugins[plugin_name](input_data)
    return {"result": result}