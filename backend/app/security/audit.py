from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import delete, select

from app.models.owner import audit_logs


def audit(db, event, resource, *, actor=None, correlation=None, outcome="success"):
    now = datetime.now(UTC)
    db.exec_driver_sql("SELECT pg_advisory_xact_lock(1095521351)")
    db.execute(delete(audit_logs).where(audit_logs.c.occurred_at < now - timedelta(days=90)))
    overflow = select(audit_logs.c.id).order_by(
        audit_logs.c.occurred_at.desc(), audit_logs.c.id.desc()
    ).offset(4999)
    db.execute(delete(audit_logs).where(audit_logs.c.id.in_(overflow)))
    db.execute(audit_logs.insert().values(
        id=uuid4(), event_type=event, resource_type=resource,
        occurred_at=now, actor_id=actor, correlation_id=correlation or uuid4(),
        outcome=outcome, metadata={},
    ))

