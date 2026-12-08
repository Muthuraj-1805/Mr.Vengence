from sqlalchemy import CHAR, CheckConstraint, Column, DateTime, ForeignKey, Index, SmallInteger, String, Table, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB

from app.database.session import Base


metadata = Base.metadata
owners = Table(
    "owners", metadata,
    Column("id", Uuid, primary_key=True),
    Column("singleton", SmallInteger, nullable=False, unique=True),
    Column("username", String(32), nullable=False, unique=True),
    Column("display_name", String(80), nullable=False),
    Column("email", String(254)),
    Column("password_hash", Text, nullable=False),
    Column("status", String(16), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("last_login_at", DateTime(timezone=True)),
    Column("password_changed_at", DateTime(timezone=True), nullable=False),
    CheckConstraint("singleton = 1"),
    CheckConstraint("status IN ('active','disabled')"),
)
owner_profiles = Table(
    "owner_profiles", metadata,
    Column("owner_id", Uuid, ForeignKey("owners.id", ondelete="CASCADE"), primary_key=True),
    Column("preferences", JSONB, nullable=False),
)
application_settings = Table(
    "application_settings", metadata,
    Column("owner_id", Uuid, ForeignKey("owners.id", ondelete="CASCADE"), primary_key=True),
    Column("preferences", JSONB, nullable=False),
)
auth_sessions = Table(
    "auth_sessions", metadata,
    Column("id", Uuid, primary_key=True),
    Column("owner_id", Uuid, ForeignKey("owners.id", ondelete="CASCADE"), nullable=False),
    Column("token_digest", CHAR(64), nullable=False, unique=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Index("ix_auth_sessions_owner_expiry", "owner_id", "expires_at"),
)
audit_logs = Table(
    "audit_logs", metadata,
    Column("id", Uuid, primary_key=True),
    Column("event_type", String(64), nullable=False),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
    Column("actor_id", Uuid, ForeignKey("owners.id", ondelete="SET NULL")),
    Column("outcome", String(16), nullable=False),
    Column("resource_type", String(32), nullable=False),
    Column("correlation_id", Uuid, nullable=False),
    Column("metadata", JSONB, nullable=False),
    Index("ix_audit_logs_time", "occurred_at", "id"),
)
