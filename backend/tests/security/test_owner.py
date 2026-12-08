import concurrent.futures
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, text, update
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.main import app
from app.models.owner import audit_logs, auth_sessions, owners
from app.security import recovery


PASSWORD = "a test password only"
NEW_PASSWORD = "a different test password"
ORIGIN = {"origin": "http://web:3000"}


@pytest.fixture
def client():
    settings = get_settings()
    if settings.alter_env != "testing" or settings.postgres_db != "alter_phase1_test":
        pytest.skip("Owner tests require the isolated Compose stack")
    with TestClient(app) as browser:
        with app.state.engine.begin() as db:
            assert db.scalar(text("select current_database()")) == "alter_phase1_test"
            db.execute(delete(owners))
            db.execute(delete(audit_logs))
        for action in ("setup", "login", "password"):
            app.state.redis.delete("alter:auth:" + action)
        yield browser
        with app.state.engine.begin() as db:
            db.execute(delete(owners))
            db.execute(delete(audit_logs))
        for action in ("setup", "login", "password"):
            app.state.redis.delete("alter:auth:" + action)


def signup():
    return {
        "username": "owner", "display_name": "Test Owner",
        "password": PASSWORD, "confirmation": PASSWORD,
        "bootstrap_secret": get_settings().alter_bootstrap_secret.get_secret_value(),
    }


def setup(client):
    return client.post("/api/v1/setup/owner", json=signup(), headers=ORIGIN)


def login(client, password=PASSWORD, username="owner"):
    return client.post("/api/v1/auth/login", json={"username": username, "password": password}, headers=ORIGIN)


def csrf(client):
    return ORIGIN | {"x-csrf-token": client.get("/api/v1/auth/me").json()["csrf_token"]}


def test_single_owner_setup_and_password_storage(client):
    assert client.get("/api/v1/setup/status").json() == {"required": True}
    rejected = signup() | {"bootstrap_secret": "invalid secret"}
    assert client.post("/api/v1/setup/owner", json=rejected, headers=ORIGIN).status_code == 403
    assert setup(client).status_code == 201
    assert setup(client).status_code == 409
    assert client.get("/api/v1/setup/status").json() == {"required": False}
    with app.state.engine.connect() as db:
        owner = db.execute(select(owners)).mappings().one()
        assert owner["password_hash"].startswith("$argon2id$")
        assert PASSWORD not in owner["password_hash"]
        db.rollback()
        with pytest.raises(IntegrityError), db.begin():
            db.execute(owners.insert().values(dict(owner) | {"id": uuid4(), "username": "another"}))


def test_concurrent_setup(client):
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: setup(client).status_code, range(2)))
    assert sorted(responses) == [201, 409]


@pytest.mark.parametrize("path", ["auth/me", "auth/sessions", "profile", "settings", "activity", "system/monitor"])
def test_protected_reads(client, path):
    assert client.get("/api/v1/" + path).status_code == 401


def test_login_rate_limit_and_generic_errors(client):
    assert setup(client).status_code == 201
    first = login(client, "wrong password")
    second = login(client, "wrong password", username="missing")
    assert first.status_code == second.status_code == 401
    assert first.json() == second.json()
    for _ in range(get_settings().alter_login_attempts - 2):
        assert login(client, "wrong password").status_code == 401
    assert login(client).status_code == 429


def test_cookie_storage_rotation_and_csrf(client):
    assert setup(client).status_code == 201
    cookie = login(client).headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie
    token = client.cookies["alter_session"]
    identity = client.get("/api/v1/auth/me").json()
    with app.state.engine.connect() as db:
        stored = db.scalar(select(auth_sessions.c.token_digest))
        assert stored != token and len(stored) == 64
    assert client.patch("/api/v1/profile", json={"display_name": "Changed"}, headers=ORIGIN).status_code == 403
    assert client.patch("/api/v1/profile", json={"display_name": "Changed"}, headers=csrf(client) | {"origin": "https://example.invalid"}).status_code == 403
    assert login(client).status_code == 200
    assert client.get("/api/v1/auth/me").json()["session"]["id"] != identity["session"]["id"]
    assert len(client.get("/api/v1/auth/sessions").json()["items"]) == 1


@pytest.mark.parametrize("field", ["last_seen_at", "expires_at"])
def test_session_expiry(client, field):
    assert setup(client).status_code == 201
    assert login(client).status_code == 200
    with app.state.engine.begin() as db:
        db.execute(update(auth_sessions).values({field: datetime.now(UTC) - timedelta(days=1)}))
    assert client.get("/api/v1/auth/me").status_code == 401


def test_logout_and_revocation(client):
    assert setup(client).status_code == 201
    assert login(client).status_code == 200
    old_token = client.cookies.pop("alter_session")
    assert login(client).status_code == 200
    sessions = client.get("/api/v1/auth/sessions").json()["items"]
    other = next(item for item in sessions if not item["current"])
    assert client.delete("/api/v1/auth/sessions/" + other["id"], headers=csrf(client)).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"cookie": f"alter_session={old_token}"}).status_code == 401
    assert client.post("/api/v1/auth/logout", headers=csrf(client)).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401
    assert login(client).status_code == 200
    assert client.post("/api/v1/auth/logout-all", headers=csrf(client)).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401
    with app.state.engine.connect() as db:
        assert not db.execute(select(auth_sessions)).first()


def test_password_change_and_audit_redaction(client):
    assert setup(client).status_code == 201
    assert login(client).status_code == 200
    old_token = client.cookies.pop("alter_session")
    assert login(client).status_code == 200
    payload = {"current_password": PASSWORD, "password": NEW_PASSWORD, "confirmation": NEW_PASSWORD}
    assert client.post("/api/v1/auth/change-password", headers=csrf(client), json=payload).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"cookie": f"alter_session={old_token}"}).status_code == 401
    assert login(client).status_code == 401
    assert login(client, NEW_PASSWORD).status_code == 200
    events = client.get("/api/v1/activity").text
    assert "password.changed" in events and "login.failed" in events
    for sensitive in (PASSWORD, NEW_PASSWORD, old_token, signup()["bootstrap_secret"]):
        assert sensitive not in events
    rejected = client.post("/api/v1/auth/login", json={"password": {"secretProbe": PASSWORD}}, headers=ORIGIN)
    assert PASSWORD not in rejected.text and "secretProbe" not in rejected.text


def test_profile_settings_and_activity(client):
    assert setup(client).status_code == 201
    assert login(client).status_code == 200
    headers = csrf(client)
    profile = client.patch("/api/v1/profile", json={"timezone": "Asia/Kolkata", "display_name": "Updated"}, headers=headers)
    assert profile.status_code == 200
    assert client.get("/api/v1/profile").json()["display_name"] == "Updated"
    assert client.patch("/api/v1/profile", json={"timezone": "invalid/timezone"}, headers=headers).status_code == 422
    result = client.patch("/api/v1/settings", json={"theme": "contrast", "idle_minutes": 45}, headers=headers)
    assert result.status_code == 200
    assert client.get("/api/v1/settings").json()["idle_minutes"] == 45
    activity = client.get("/api/v1/activity?size=2").json()
    assert activity["has_more"]
    assert {entry["event_type"] for entry in activity["items"]} == {"profile.updated", "settings.updated"}


def test_local_recovery_preserves_profile_and_revokes_sessions(client, monkeypatch, capsys):
    assert setup(client).status_code == 201
    assert login(client).status_code == 200
    terminal = SimpleNamespace(isatty=lambda: True)
    monkeypatch.setattr(recovery, "sys", SimpleNamespace(stdin=terminal, stderr=terminal))
    passwords = iter([NEW_PASSWORD, NEW_PASSWORD])
    monkeypatch.setattr(recovery, "getpass", lambda prompt: next(passwords))
    recovery.main()
    assert NEW_PASSWORD not in capsys.readouterr().out
    assert client.get("/api/v1/auth/me").status_code == 401
    assert login(client, NEW_PASSWORD).status_code == 200
    assert client.get("/api/v1/profile").json()["display_name"] == "Test Owner"
    assert "password.recovered" in client.get("/api/v1/activity").text

