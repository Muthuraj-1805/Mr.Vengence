"""Add single-owner authentication and preferences."""

from alembic import op

revision = "0002_owner_auth"
down_revision = "0001_pgvector"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE owners (
        id uuid PRIMARY KEY,
        singleton smallint NOT NULL UNIQUE CHECK (singleton = 1),
        username varchar(32) NOT NULL UNIQUE,
        display_name varchar(80) NOT NULL,
        email varchar(254),
        password_hash text NOT NULL,
        status varchar(16) NOT NULL CHECK (status IN ('active','disabled')),
        created_at timestamptz NOT NULL,
        updated_at timestamptz NOT NULL,
        last_login_at timestamptz,
        password_changed_at timestamptz NOT NULL
    )""")
    op.execute("""CREATE TABLE owner_profiles (
        owner_id uuid PRIMARY KEY REFERENCES owners(id) ON DELETE CASCADE,
        preferences jsonb NOT NULL
    )""")
    op.execute("""CREATE TABLE application_settings (
        owner_id uuid PRIMARY KEY REFERENCES owners(id) ON DELETE CASCADE,
        preferences jsonb NOT NULL
    )""")
    op.execute("""CREATE TABLE auth_sessions (
        id uuid PRIMARY KEY,
        owner_id uuid NOT NULL REFERENCES owners(id) ON DELETE CASCADE,
        token_digest char(64) NOT NULL UNIQUE,
        created_at timestamptz NOT NULL,
        last_seen_at timestamptz NOT NULL,
        expires_at timestamptz NOT NULL
    )""")
    op.execute("""CREATE TABLE audit_logs (
        id uuid PRIMARY KEY,
        event_type varchar(64) NOT NULL,
        occurred_at timestamptz NOT NULL,
        actor_id uuid REFERENCES owners(id) ON DELETE SET NULL,
        outcome varchar(16) NOT NULL,
        resource_type varchar(32) NOT NULL,
        correlation_id uuid NOT NULL,
        metadata jsonb NOT NULL
    )""")
    op.create_index("ix_auth_sessions_owner_expiry", "auth_sessions", ["owner_id", "expires_at"])
    op.create_index("ix_audit_logs_time", "audit_logs", ["occurred_at", "id"])


def downgrade():
    op.drop_table("audit_logs")
    op.drop_table("auth_sessions")
    op.drop_table("application_settings")
    op.drop_table("owner_profiles")
    op.drop_table("owners")
