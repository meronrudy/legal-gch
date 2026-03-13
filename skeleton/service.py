from .models import Tenant, Job
from .store import get_tenant, create_tenant, get_jobs_for_tenant, create_job, update_job
from .verifier import verify
from .plugins import plugins
from datetime import datetime
import uuid

class TenantService:
    """Service layer for tenant operations."""

    @staticmethod
    def create_tenant(name: str) -> Tenant:
        tenant_id = str(uuid.uuid4())
        tenant = Tenant(id=tenant_id, name=name)
        create_tenant(tenant)
        return tenant

    @staticmethod
    def get_tenant(tenant_id: str) -> Tenant:
        return get_tenant(tenant_id)

class JobService:
    """Service layer for job operations."""

    @staticmethod
    def create_job_for_tenant(tenant_id: str, description: str) -> Job:
        if not get_tenant(tenant_id):
            raise ValueError("Tenant not found")
        job = Job(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            status="pending",
            description=description,
            created_at=datetime.utcnow()
        )
        create_job(job)
        return job

    @staticmethod
    def get_jobs_for_tenant(tenant_id: str) -> list[Job]:
        return get_jobs_for_tenant(tenant_id)

class VerificationService:
    """Service layer for code verification."""

    @staticmethod
    def verify_code(code: str) -> str:
        return verify(code)

class PluginService:
    """Service layer for plugin operations."""

    @staticmethod
    def execute_plugin(plugin_name: str, data: str) -> str:
        if plugin_name not in plugins:
            raise ValueError("Plugin not found")
        return plugins[plugin_name](data)

    @staticmethod
    def list_available_plugins() -> list[str]:
        return list(plugins.keys())