"""REST API for Legal AI inference pipeline."""

from __future__ import annotations

from datetime import timedelta
from contextlib import asynccontextmanager
import hashlib
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from auth import (
    authenticate_user,
    create_access_token,
    get_current_active_user,
    get_password_hash,
    require_role,
)
from runtime_secrets import in_test_mode, require_runtime_secrets
from database import (
    AuditEvent,
    ProcessingArtifact,
    ProcessingRequest,
    ensure_schema_version,
    Tenant,
    User,
    get_db,
)

load_dotenv()

_REPO_ROOT = Path(__file__).resolve().parents[1]
_NEURAL_DIR = _REPO_ROOT / "6-processing" / "neural"
if str(_NEURAL_DIR) not in sys.path:
    sys.path.insert(0, str(_NEURAL_DIR))

try:
    from inference import main_async as inference_main_async
except Exception as exc:  # pragma: no cover - boot-time guard
    if os.getenv("TEST_MODE", "").lower() in {"1", "true", "yes"}:
        async def inference_main_async(text: str, jurisdiction: str, scenario: Dict[str, Any] | None):
            return {
                "ir": {
                    "atoms": [],
                    "defs": [],
                    "jurisdiction": jurisdiction,
                },
                "outcome": {},
                "realized_text": "",
                "certified": False,
                "certificate": {"error": "TEST_MODE_INFERENCE_STUB"},
            }
    else:
        raise RuntimeError(f"INFERENCE_BACKEND_IMPORT_FAILED: {exc}") from exc


def _in_test_mode() -> bool:
    return in_test_mode()


def _require_runtime_secrets() -> None:
    require_runtime_secrets()


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _audit_event_id(
    tenant_id: int,
    user_id: int,
    processing_id: str | None,
    action: str,
    status: str,
    details: Dict[str, Any],
) -> str:
    base = f"{tenant_id}:{user_id}:{processing_id or 'none'}:{action}:{status}:{_canonical_json(details)}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:32]


def _log_audit(
    db: Session,
    *,
    user: User,
    action: str,
    status: str,
    details: Dict[str, Any],
    request_row: ProcessingRequest | None = None,
) -> None:
    base_event_id = _audit_event_id(
        user.tenant_id,
        user.id,
        request_row.processing_id if request_row else None,
        action,
        status,
        details,
    )
    event_id = base_event_id
    suffix = 1
    while db.query(AuditEvent).filter(AuditEvent.event_id == event_id).first() is not None:
        suffix += 1
        event_id = f"{base_event_id}-{suffix}"
    event = AuditEvent(
        event_id=event_id,
        tenant_id=user.tenant_id,
        user_id=user.id,
        processing_request_id=request_row.id if request_row else None,
        action=action,
        status=status,
        details_json=_canonical_json(details),
    )
    db.add(event)
    db.commit()


def _require_request_for_tenant(db: Session, processing_id: str, tenant_id: int) -> ProcessingRequest:
    row = (
        db.query(ProcessingRequest)
        .filter(ProcessingRequest.processing_id == processing_id)
        .filter(ProcessingRequest.tenant_id == tenant_id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Processing ID not found")
    return row


def _store_artifacts(db: Session, request_row: ProcessingRequest, result: Dict[str, Any]) -> None:
    db.query(ProcessingArtifact).filter(
        ProcessingArtifact.processing_request_id == request_row.id
    ).delete()

    artifact_map = {
        "ir": result.get("ir"),
        "outcome": result.get("outcome"),
        "realized-text": result.get("realized_text"),
        "certificate": result.get("certificate"),
        "certified": {"certified": bool(result.get("certified", False))},
    }
    for artifact_type, payload in artifact_map.items():
        if payload is None:
            continue
        db.add(
            ProcessingArtifact(
                processing_request_id=request_row.id,
                artifact_type=artifact_type,
                payload_json=_canonical_json(payload),
            )
        )
    db.commit()


def _fetch_artifact(db: Session, request_row: ProcessingRequest, artifact: str) -> Any:
    row = (
        db.query(ProcessingArtifact)
        .filter(ProcessingArtifact.processing_request_id == request_row.id)
        .filter(ProcessingArtifact.artifact_type == artifact)
        .first()
    )
    if row is None:
        return None
    return json.loads(row.payload_json)


@asynccontextmanager
async def _lifespan(_: FastAPI):
    _require_runtime_secrets()
    ensure_schema_version()
    yield


app = FastAPI(
    title="Legal AI Inference API",
    description="REST API for processing legal text through neural inference pipeline",
    version="1.0.0",
    lifespan=_lifespan,
)


class TenantCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Tenant name")
    description: Optional[str] = Field(None, description="Tenant description")


class TenantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str]
    is_active: bool


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    email: str = Field(..., description="Email address")
    password: str = Field(..., min_length=8, description="Password")
    role: Optional[str] = Field("user", description="User role (admin or user)")
    tenant_id: Optional[int] = Field(None, description="Tenant ID to associate user with (optional for initial setup)")


class UserLogin(BaseModel):
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    tenant_id: int


class UploadTextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=100000, description="Legal text to process")
    jurisdiction: str = Field("GENERAL", description="Jurisdiction for processing")


class ProcessRequest(BaseModel):
    jurisdiction: str = Field("GENERAL", description="Jurisdiction for processing")
    scenario: Optional[Dict[str, Any]] = Field(None, description="Scenario parameters for outcome computation")


class ProcessingResponse(BaseModel):
    processing_id: str = Field(..., description="Unique ID for the processing request")


class ResultResponse(BaseModel):
    status: str = Field(..., description="Processing status")
    data: Optional[Any] = Field(None, description="Result data if available")


@app.get("/")
async def root():
    return {"status": "healthy", "service": "Legal AI Inference API"}


@app.post("/tenants", response_model=TenantResponse)
async def create_tenant(
    tenant: TenantCreate,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    db_tenant = db.query(Tenant).filter(Tenant.name == tenant.name).first()
    if db_tenant:
        raise HTTPException(status_code=400, detail="Tenant name already exists")

    db_tenant = Tenant(name=tenant.name, description=tenant.description)
    db.add(db_tenant)
    db.commit()
    db.refresh(db_tenant)
    _log_audit(
        db,
        user=current_user,
        action="tenant.create",
        status="success",
        details={"tenant_id": db_tenant.id, "tenant_name": db_tenant.name},
    )
    return db_tenant


@app.get("/tenants", response_model=list[TenantResponse])
async def list_tenants(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    tenants = db.query(Tenant).filter(Tenant.is_active == True).all()
    _log_audit(
        db,
        user=current_user,
        action="tenant.list",
        status="success",
        details={"count": len(tenants)},
    )
    return tenants


@app.post("/auth/register", response_model=UserResponse)
async def register_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter((User.username == user.username) | (User.email == user.email)).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    tenant_id = user.tenant_id
    if tenant_id is None:
        default_tenant = db.query(Tenant).first()
        if not default_tenant:
            default_tenant = Tenant(name="Default", description="Default tenant for initial setup")
            db.add(default_tenant)
            db.commit()
            db.refresh(default_tenant)
        tenant_id = default_tenant.id
    else:
        tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
        if not tenant:
            raise HTTPException(status_code=400, detail="Tenant does not exist")

    if user.role == "admin":
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if existing_admin:
            raise HTTPException(status_code=403, detail="Cannot create admin user")

    hashed_password = get_password_hash(user.password)
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        role=user.role,
        tenant_id=tenant_id,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.post("/auth/login", response_model=Token)
async def login_user(user: UserLogin, db: Session = Depends(get_db)):
    db_user = authenticate_user(db, user.username, user.password)
    if not db_user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(data={"sub": db_user.username}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/api/upload-text", response_model=ProcessingResponse)
async def upload_text(
    request: UploadTextRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    processing_id = str(uuid.uuid4())
    row = ProcessingRequest(
        processing_id=processing_id,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        text=request.text,
        jurisdiction=request.jurisdiction,
        status="uploaded",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    _log_audit(
        db,
        user=current_user,
        request_row=row,
        action="processing.upload",
        status="success",
        details={"processing_id": processing_id, "jurisdiction": request.jurisdiction},
    )
    return ProcessingResponse(processing_id=processing_id)


@app.post("/api/process/{processing_id}", response_model=ProcessingResponse)
async def process_text(
    processing_id: str,
    request: ProcessRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    row = _require_request_for_tenant(db, processing_id, current_user.tenant_id)
    if row.status not in {"uploaded", "error"}:
        raise HTTPException(status_code=400, detail="Text already processed")

    row.jurisdiction = request.jurisdiction
    row.scenario_json = _canonical_json(request.scenario or {})
    row.status = "processing"
    db.commit()

    try:
        result = await inference_main_async(row.text, request.jurisdiction, request.scenario)
        row.status = "processed"
        row.error_code = None
        row.error_message = None
        db.commit()
        _store_artifacts(db, row, result)
        _log_audit(
            db,
            user=current_user,
            request_row=row,
            action="processing.execute",
            status="success",
            details={"processing_id": processing_id, "certified": bool(result.get("certified", False))},
        )
        return ProcessingResponse(processing_id=processing_id)
    except Exception as exc:
        row.status = "error"
        row.error_code = "PIPELINE_EXECUTION_FAILED"
        row.error_message = str(exc)
        db.commit()
        _log_audit(
            db,
            user=current_user,
            request_row=row,
            action="processing.execute",
            status="failed",
            details={"processing_id": processing_id, "error": str(exc)},
        )
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/results/{processing_id}/{artifact}", response_model=ResultResponse)
async def get_artifact(
    processing_id: str,
    artifact: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    artifact = artifact.lower()
    valid_artifacts = {"ir", "outcome", "realized-text", "certificate", "certified"}
    if artifact not in valid_artifacts:
        raise HTTPException(status_code=400, detail="Unknown artifact")

    row = _require_request_for_tenant(db, processing_id, current_user.tenant_id)
    if row.status != "processed":
        return ResultResponse(status=row.status)

    payload = _fetch_artifact(db, row, artifact)
    _log_audit(
        db,
        user=current_user,
        request_row=row,
        action="processing.result.fetch",
        status="success",
        details={"processing_id": processing_id, "artifact": artifact},
    )
    return ResultResponse(status="success", data=payload)


@app.get("/api/results/{processing_id}/ir", response_model=ResultResponse)
async def get_ir(
    processing_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return await get_artifact(processing_id, "ir", current_user, db)


@app.get("/api/results/{processing_id}/outcome", response_model=ResultResponse)
async def get_outcome(
    processing_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return await get_artifact(processing_id, "outcome", current_user, db)


@app.get("/api/results/{processing_id}/realized-text", response_model=ResultResponse)
async def get_realized_text(
    processing_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return await get_artifact(processing_id, "realized-text", current_user, db)


@app.get("/api/results/{processing_id}/certificate", response_model=ResultResponse)
async def get_certificate(
    processing_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return await get_artifact(processing_id, "certificate", current_user, db)
