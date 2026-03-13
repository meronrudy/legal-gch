from models import Tenant, Job
from typing import Dict, List

tenants: Dict[str, Tenant] = {}
jobs: Dict[str, Job] = {}

def get_tenant(tenant_id: str) -> Tenant:
    return tenants.get(tenant_id)

def create_tenant(tenant: Tenant):
    tenants[tenant.id] = tenant

def get_jobs_for_tenant(tenant_id: str) -> List[Job]:
    return [job for job in jobs.values() if job.tenant_id == tenant_id]

def get_job(job_id: str) -> Job:
    return jobs.get(job_id)

def create_job(job: Job):
    jobs[job.id] = job

def update_job(job: Job):
    jobs[job.id] = job