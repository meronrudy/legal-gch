from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class Tenant(BaseModel):
    id: str
    name: str

class Job(BaseModel):
    id: str
    tenant_id: str
    status: str  # pending, running, completed
    description: str
    created_at: datetime
    result: Optional[str] = None