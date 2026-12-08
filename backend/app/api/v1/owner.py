from datetime import UTC, datetime, timedelta
from secrets import compare_digest, token_urlsafe
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError
from sqlalchemy import delete, func, select, update

from app.config import get_settings
from app.models.owner import application_settings, audit_logs, auth_sessions, owner_profiles, owners
from app.schemas.owner import Login, PasswordChange, Preferences, Profile, ProfilePatch, Setup
from app.security.audit import audit
from app.security.credentials import csrf_token, digest, dummy_hash, hash_password, matches, password_hasher

router = APIRouter(prefix="/api/v1")
COOKIE = "alter_session"


def connect(request: Request):
    with request.app.state.engine.begin() as db:
        yield db


def origin(request: Request):
    if request.headers.get("origin") != get_settings().alter_web_origin:
        raise HTTPException(403, "Request origin rejected")


def account(db, *, lock=False):
    query = select(owners).where(owners.c.singleton == 1)
    return db.execute(query.with_for_update() if lock else query).mappings().first()


def emit(request, db, event, resource, actor=None, outcome="success"):
    audit(db, event, resource, actor=actor, correlation=request.state.correlation_id, outcome=outcome)


def limit(request, action):
    settings = get_settings()
    try:
        count = request.app.state.redis.eval(
            "local n=redis.call('INCR',KEYS[1]); if n==1 then "
            "redis.call('EXPIRE',KEYS[1],ARGV[1]); end; return n",
            1, "alter:auth:" + action, settings.alter_rate_seconds,
        )
    except RedisError as exc:
        raise HTTPException(503, "Authentication temporarily unavailable") from exc
    if count > settings.alter_login_attempts:
        raise HTTPException(
            429, "Too many attempts",
            headers={"Retry-After": str(settings.alter_rate_seconds)},
        )


def secure_cookie():
    settings = get_settings()
    return (
        settings.alter_secure_cookies or settings.alter_env == "production"
        or settings.alter_web_origin.startswith("https://")
    )


def set_cookie(response, token):
    response.set_cookie(
        COOKIE, token, httponly=True, samesite="strict", path="/",
        secure=secure_cookie(),
        max_age=get_settings().alter_session_hours * 3600,
    )


def clear_cookie(response):
    response.delete_cookie(
        COOKIE, path="/", httponly=True, samesite="strict",
        secure=secure_cookie(),
    )


def owner_view(owner):
    return {
        key: owner[key] for key in (
            "id", "username", "display_name", "email", "status",
            "created_at", "updated_at", "last_login_at", "password_changed_at",
        )
    }


def idle_limit(db, owner_id):
    options = db.scalar(select(application_settings.c.preferences).where(
        application_settings.c.owner_id == owner_id
    ))
    return timedelta(minutes=options["idle_minutes"])


def current(request: Request, db=Depends(connect, scope="function")):
    token = request.cookies.get(COOKIE, "")
    if request.method not in ("GET", "HEAD"):
        origin(request)
        supplied = request.headers.get("x-csrf-token", "")
        if token and not compare_digest(supplied.encode(), csrf_token(token).encode()):
            raise HTTPException(403, "CSRF validation failed")

    # Serialize authenticated mutations with password changes and recovery.
    owner = account(db, lock=request.method not in ("GET", "HEAD")) if 32 <= len(token) <= 128 else None
    if owner and owner["status"] == "active":
        now = datetime.now(UTC)
        cutoff = now - idle_limit(db, owner["id"])
        session = db.execute(update(auth_sessions).where(
            auth_sessions.c.owner_id == owner["id"],
            auth_sessions.c.token_digest == digest(token),
            auth_sessions.c.expires_at > now,
            auth_sessions.c.last_seen_at > cutoff,
        ).values(last_seen_at=func.greatest(auth_sessions.c.last_seen_at, now))
          .returning(auth_sessions)).mappings().first()
        if session:
            return owner, session, csrf_token(token)
    if request.method not in ("GET", "HEAD"):
        emit(request, db, "access.rejected", "authentication", outcome="denied")
        db.commit()
    raise HTTPException(401, "Authentication required")


def session_view(session, current_id):
    return {
        **{key: session[key] for key in ("id", "created_at", "last_seen_at", "expires_at")},
        "current": session["id"] == current_id,
    }


@router.get("/setup/status")
def setup_status(db=Depends(connect, scope="function")):
    return {"required": account(db) is None}


@router.post("/setup/owner", status_code=201, dependencies=[Depends(origin)])
def setup_owner(payload: Setup, request: Request, db=Depends(connect, scope="function")):
    if account(db):
        raise HTTPException(409, "Owner setup is closed")
    limit(request, "setup")
    configured = get_settings().alter_bootstrap_secret
    if (
        not configured or len(configured.get_secret_value()) < 32
        or not compare_digest(
            payload.bootstrap_secret.get_secret_value().encode(),
            configured.get_secret_value().encode(),
        )
    ):
        emit(request, db, "setup.rejected", "owner", outcome="denied")
        db.commit()
        raise HTTPException(403, "Setup authorization failed")

    db.exec_driver_sql("SELECT pg_advisory_xact_lock(1095521350)")
    if account(db):
        raise HTTPException(409, "Owner setup is closed")
    encoded = hash_password(payload.password.get_secret_value())
    owner_id, now = uuid4(), datetime.now(UTC)
    db.execute(owners.insert().values(
        id=owner_id, singleton=1, username=payload.username, display_name=payload.display_name,
        email=payload.email, password_hash=encoded, status="active",
        created_at=now, updated_at=now, password_changed_at=now,
    ))
    db.execute(owner_profiles.insert().values(
        owner_id=owner_id,
        preferences=Profile(display_name=payload.display_name).model_dump(exclude={"display_name"}),
    ))
    db.execute(application_settings.insert().values(
        owner_id=owner_id, preferences=Preferences().model_dump(),
    ))
    emit(request, db, "owner.created", "owner", owner_id)
    return {"created": True}


@router.post("/auth/login", dependencies=[Depends(origin)])
def login(payload: Login, request: Request, response: Response, db=Depends(connect, scope="function")):
    limit(request, "login")
    owner = account(db, lock=True)
    known = owner is not None and owner["username"] == payload.username.strip().lower()
    password = payload.password.get_secret_value()
    encoded = owner["password_hash"] if known else dummy_hash()
    valid = matches(encoded, password)
    if not known or not valid or owner["status"] != "active":
        emit(request, db, "login.failed", "authentication", outcome="denied")
        db.commit()
        raise HTTPException(401, "Invalid username or password")

    now = datetime.now(UTC)
    owner_id = owner["id"]
    previous = request.cookies.get(COOKIE, "")
    db.execute(delete(auth_sessions).where(auth_sessions.c.owner_id == owner_id).where(
        (auth_sessions.c.token_digest == digest(previous))
        | (auth_sessions.c.expires_at <= now)
        | (auth_sessions.c.last_seen_at <= now - idle_limit(db, owner_id))
    ))
    fields = {"last_login_at": now, "updated_at": now}
    if password_hasher().check_needs_rehash(encoded):
        fields["password_hash"] = hash_password(password)
    db.execute(update(owners).where(owners.c.id == owner_id).values(**fields))
    token = token_urlsafe(32)
    db.execute(auth_sessions.insert().values(
        id=uuid4(), owner_id=owner_id, token_digest=digest(token),
        created_at=now, last_seen_at=now,
        expires_at=now + timedelta(hours=get_settings().alter_session_hours),
    ))
    emit(request, db, "login.succeeded", "authentication", owner_id)
    set_cookie(response, token)
    return {"authenticated": True}


@router.get("/auth/me")
def me(identity=Depends(current)):
    owner, session, csrf = identity
    return {"owner": owner_view(owner), "session": session_view(session, session["id"]), "csrf_token": csrf}


@router.get("/auth/sessions")
def sessions(identity=Depends(current), db=Depends(connect, scope="function")):
    owner, session, _ = identity
    now = datetime.now(UTC)
    records = db.execute(select(auth_sessions).where(
        auth_sessions.c.owner_id == owner["id"], auth_sessions.c.expires_at > now,
        auth_sessions.c.last_seen_at > now - idle_limit(db, owner["id"]),
    ).order_by(auth_sessions.c.created_at.desc())).mappings()
    return {"items": [session_view(record, session["id"]) for record in records]}


@router.post("/auth/logout")
def logout(request: Request, response: Response, identity=Depends(current), db=Depends(connect, scope="function")):
    owner, session, _ = identity
    db.execute(delete(auth_sessions).where(auth_sessions.c.id == session["id"]))
    emit(request, db, "logout", "session", owner["id"])
    clear_cookie(response)
    return {"authenticated": False}


@router.post("/auth/logout-all")
def logout_all(
    request: Request, response: Response, keep_current: bool = False,
    identity=Depends(current), db=Depends(connect, scope="function"),
):
    owner, session, _ = identity
    statement = delete(auth_sessions).where(auth_sessions.c.owner_id == owner["id"])
    if keep_current:
        statement = statement.where(auth_sessions.c.id != session["id"])
    db.execute(statement)
    emit(request, db, "sessions.revoked", "session", owner["id"])
    if not keep_current:
        clear_cookie(response)
    return {"authenticated": keep_current}


@router.delete("/auth/sessions/{session_id}")
def revoke(
    session_id: UUID, request: Request, response: Response,
    identity=Depends(current), db=Depends(connect, scope="function"),
):
    owner, session, _ = identity
    result = db.execute(delete(auth_sessions).where(
        auth_sessions.c.owner_id == owner["id"], auth_sessions.c.id == session_id,
    ))
    if not result.rowcount:
        raise HTTPException(404, "Session not found")
    emit(request, db, "session.revoked", "session", owner["id"])
    authenticated = session_id != session["id"]
    if not authenticated:
        clear_cookie(response)
    return {"authenticated": authenticated}


@router.post("/auth/change-password")
def change_password(
    payload: PasswordChange, request: Request, response: Response,
    identity=Depends(current), db=Depends(connect, scope="function"),
):
    owner, _, _ = identity
    limit(request, "password")
    if not matches(owner["password_hash"], payload.current_password.get_secret_value()):
        emit(request, db, "password.rejected", "owner", owner["id"], "denied")
        db.commit()
        raise HTTPException(401, "Current password verification failed")
    from app.security.recovery import replace_password

    replace_password(db, owner["id"], payload.password.get_secret_value())
    emit(request, db, "password.changed", "owner", owner["id"])
    clear_cookie(response)
    return {"authenticated": False}


@router.get("/profile")
def profile(identity=Depends(current), db=Depends(connect, scope="function")):
    owner, _, _ = identity
    values = db.scalar(select(owner_profiles.c.preferences).where(
        owner_profiles.c.owner_id == owner["id"]
    ))
    return Profile(display_name=owner["display_name"], **values)


@router.patch("/profile")
def patch_profile(payload: ProfilePatch, request: Request, identity=Depends(current), db=Depends(connect, scope="function")):
    owner, _, _ = identity
    values = profile(identity, db).model_dump() | payload.model_dump(exclude_unset=True)
    updated = Profile.model_validate(values)
    db.execute(update(owners).where(owners.c.id == owner["id"]).values(
        display_name=updated.display_name, updated_at=datetime.now(UTC),
    ))
    db.execute(update(owner_profiles).where(owner_profiles.c.owner_id == owner["id"]).values(
        preferences=updated.model_dump(exclude={"display_name"}),
    ))
    emit(request, db, "profile.updated", "profile", owner["id"])
    return updated


@router.get("/settings")
def preferences(identity=Depends(current), db=Depends(connect, scope="function")):
    owner, _, _ = identity
    return Preferences.model_validate(db.scalar(select(application_settings.c.preferences).where(
        application_settings.c.owner_id == owner["id"]
    )))


@router.patch("/settings")
def patch_settings(payload: Preferences, request: Request, identity=Depends(current), db=Depends(connect, scope="function")):
    owner, _, _ = identity
    updated = Preferences.model_validate(
        preferences(identity, db).model_dump() | payload.model_dump(exclude_unset=True)
    )
    # Remove sessions already idle under the previous policy before extending it.
    db.execute(delete(auth_sessions).where(
        auth_sessions.c.owner_id == owner["id"],
        auth_sessions.c.last_seen_at <= datetime.now(UTC) - idle_limit(db, owner["id"]),
    ))
    db.execute(update(application_settings).where(
        application_settings.c.owner_id == owner["id"]
    ).values(preferences=updated.model_dump()))
    emit(request, db, "settings.updated", "settings", owner["id"])
    return updated


@router.get("/activity")
def activity(
    page: int = Query(1, ge=1, le=5000), size: int = Query(20, ge=1, le=100),
    identity=Depends(current), db=Depends(connect, scope="function"),
):
    cutoff = datetime.now(UTC) - timedelta(days=90)
    records = db.execute(select(audit_logs).where(audit_logs.c.occurred_at >= cutoff)
                         .order_by(audit_logs.c.occurred_at.desc(), audit_logs.c.id.desc())
                         .offset((page - 1) * size).limit(size + 1)).mappings().all()
    return {"items": [dict(row) for row in records[:size]], "page": page, "has_more": len(records) > size}


@router.get("/system/monitor")
def monitor(request: Request, identity=Depends(current)):
    from time import monotonic

    from app.workers.celery_app import app as celery

    try:
        worker_available = bool(celery.control.ping(timeout=0.7))
    except (OSError, RedisError, OperationalError):
        worker_available = None
    return {"uptime_seconds": int(monotonic() - request.app.state.started), "worker_available": worker_available}

