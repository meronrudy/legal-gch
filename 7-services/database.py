"""Database models and setup for auth + processing persistence."""

from __future__ import annotations

from datetime import UTC, datetime
import os

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./legal_ai_auth.db")

engine_kwargs = {}
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(SQLALCHEMY_DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
SCHEMA_COMPONENT_API = "api_persistence"
SCHEMA_VERSION_API = "1"


def _utcnow() -> datetime:
    return datetime.now(UTC)

class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationship
    users = relationship("User", back_populates="tenant")
    processing_requests = relationship("ProcessingRequest", back_populates="tenant")
    audit_events = relationship("AuditEvent", back_populates="tenant")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="user")  # "admin" or "user"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)

    # Relationship
    tenant = relationship("Tenant", back_populates="users")
    processing_requests = relationship("ProcessingRequest", back_populates="user")
    audit_events = relationship("AuditEvent", back_populates="user")


class ProcessingRequest(Base):
    __tablename__ = "processing_requests"

    id = Column(Integer, primary_key=True, index=True)
    processing_id = Column(String, unique=True, index=True, nullable=False)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    text = Column(Text, nullable=False)
    jurisdiction = Column(String, nullable=False, default="GENERAL")
    scenario_json = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="uploaded")
    error_code = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    tenant = relationship("Tenant", back_populates="processing_requests")
    user = relationship("User", back_populates="processing_requests")
    artifacts = relationship("ProcessingArtifact", back_populates="processing_request")
    audit_events = relationship("AuditEvent", back_populates="processing_request")


class ProcessingArtifact(Base):
    __tablename__ = "processing_artifacts"

    id = Column(Integer, primary_key=True, index=True)
    processing_request_id = Column(Integer, ForeignKey("processing_requests.id"), nullable=False, index=True)
    artifact_type = Column(String, nullable=False, index=True)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_utcnow)

    processing_request = relationship("ProcessingRequest", back_populates="artifacts")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String, unique=True, nullable=False, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    processing_request_id = Column(Integer, ForeignKey("processing_requests.id"), nullable=True, index=True)
    action = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, index=True)
    details_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    tenant = relationship("Tenant", back_populates="audit_events")
    user = relationship("User", back_populates="audit_events")
    processing_request = relationship("ProcessingRequest", back_populates="audit_events")


class SchemaVersion(Base):
    __tablename__ = "schema_versions"

    id = Column(Integer, primary_key=True, index=True)
    component = Column(String, unique=True, nullable=False, index=True)
    version = Column(String, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

# Create tables
Base.metadata.create_all(bind=engine)


def ensure_schema_version(db: Session | None = None) -> None:
    """Fail-fast on schema version mismatch and initialize version row when absent."""
    owns_session = db is None
    if db is None:
        db = SessionLocal()
    try:
        row = (
            db.query(SchemaVersion)
            .filter(SchemaVersion.component == SCHEMA_COMPONENT_API)
            .first()
        )
        if row is None:
            db.add(SchemaVersion(component=SCHEMA_COMPONENT_API, version=SCHEMA_VERSION_API))
            db.commit()
            return
        if row.version != SCHEMA_VERSION_API:
            raise RuntimeError(
                f"DB_SCHEMA_VERSION_MISMATCH:{SCHEMA_COMPONENT_API}:{row.version}!={SCHEMA_VERSION_API}"
            )
    finally:
        if owns_session:
            db.close()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
