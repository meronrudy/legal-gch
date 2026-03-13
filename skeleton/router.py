from fastapi import APIRouter, HTTPException
from .models import Tenant, Job
from .service import TenantService, JobService, VerificationService, PluginService
from datetime import datetime
import uuid

# Create routers for different domains
tenant_router = APIRouter(prefix="/tenants", tags=["tenants"])
job_router = APIRouter(prefix="/jobs", tags=["jobs"])
verification_router = APIRouter(prefix="/verify", tags=["verification"])
plugin_router = APIRouter(prefix="/plugins", tags=["plugins"])

# Tenant endpoints
@tenant_router.post("")
def create_tenant_endpoint(name: str):
    tenant = TenantService.create_tenant(name)
    return {"message": "Tenant created", "tenant": tenant}

@tenant_router.get("/{tenant_id}")
def get_tenant_endpoint(tenant_id: str):
    tenant = TenantService.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant

# Job endpoints
@job_router.post("")
def create_job_endpoint(tenant_id: str, description: str):
    try:
        job = JobService.create_job_for_tenant(tenant_id, description)
        return {"message": "Job created", "job": job}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@job_router.get("/{tenant_id}")
def get_jobs_endpoint(tenant_id: str):
    jobs = JobService.get_jobs_for_tenant(tenant_id)
    return {"jobs": jobs}

# Verification endpoints
@verification_router.post("")
def verify_code_endpoint(code: str):
    result = VerificationService.verify_code(code)
    return {"result": result}

# Plugin endpoints
@plugin_router.post("/{plugin_name}")
def run_plugin_endpoint(plugin_name: str, data: str):
    try:
        result = PluginService.execute_plugin(plugin_name, data)
        return {"result": result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@plugin_router.get("")
def list_plugins_endpoint():
    plugins = PluginService.list_available_plugins()
    return {"plugins": plugins}