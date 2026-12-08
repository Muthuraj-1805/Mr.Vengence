from datetime import UTC, datetime
from getpass import GetPassWarning, getpass
import sys
import warnings

from sqlalchemy import delete, select, update

from app.config import get_settings
from app.database.session import database_engine
from app.models.owner import auth_sessions, owners
from app.security.audit import audit
from app.security.credentials import hash_password


def replace_password(db, owner_id, password):
    now = datetime.now(UTC)
    db.execute(update(owners).where(owners.c.id == owner_id).values(
        password_hash=hash_password(password), password_changed_at=now, updated_at=now,
    ))
    db.execute(delete(auth_sessions).where(auth_sessions.c.owner_id == owner_id))


def main():
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise SystemExit("Password recovery requires an interactive terminal.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        password = getpass("New owner password: ")
        confirmation = getpass("Confirm owner password: ")
    if not 12 <= len(password) <= 128 or password != confirmation:
        raise SystemExit("Use matching passwords of 12 to 128 characters.")
    engine = database_engine(get_settings())
    try:
        with engine.begin() as db:
            owner_id = db.scalar(select(owners.c.id).where(owners.c.singleton == 1).with_for_update())
            if owner_id is None:
                raise SystemExit("Complete initial owner setup first.")
            replace_password(db, owner_id, password)
            audit(db, "password.recovered", "owner", actor=owner_id)
    finally:
        engine.dispose()
    print("Owner password changed and sessions revoked.")


if __name__ == "__main__":
    main()

