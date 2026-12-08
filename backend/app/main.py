from contextlib import asynccontextmanager
from time import monotonic
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.system import router
from app.api.v1.owner import router as owner_router
from app.config import get_settings
from app.core.logging import logger
from app.database.session import database_engine
from app.dependencies import get_dependencies
from app.security.credentials import dummy_hash

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.setLevel(settings.alter_log_level)
    app.state.started = monotonic()
    dummy_hash()
    app.state.engine = database_engine(settings)
    app.state.redis = Redis.from_url(
        settings.redis_url.get_secret_value(),
        socket_connect_timeout=1,
        socket_timeout=1,
        retry_on_timeout=False,
    )
    try:
        logger.info("application_started")
        yield
    finally:
        app.state.redis.close()
        app.state.engine.dispose()


app = FastAPI(title="ALTER", version=settings.alter_version, lifespan=lifespan)
if settings.alter_env == "development":
    app.add_middleware(
        CORSMiddleware, allow_origins=[settings.alter_web_origin], allow_methods=["GET"]
    )
app.include_router(router)
app.include_router(owner_router)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    return JSONResponse({
        "detail": "Invalid request",
        "errors": [{"field": str(error["loc"][1]) if len(error["loc"]) > 1
                    and str(error["loc"][1]).isidentifier()
                    and error["type"] != "extra_forbidden" else "request",
                    "code": error["type"]} for error in exc.errors()],
    }, status_code=422)


@app.middleware("http")
async def handle_unexpected_errors(request: Request, call_next):
    request.state.correlation_id = uuid4()
    try:
        response = await call_next(request)
    except Exception:
        logger.error("request_failed")
        response = JSONResponse({"detail": "Internal server error"}, status_code=500)
    response.headers["X-Request-ID"] = str(request.state.correlation_id)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(dependencies=Depends(get_dependencies)):
    engine, cache = dependencies
    try:
        with engine.connect() as connection:
            database_ok = connection.scalar(text(
                "SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') "
                "AND to_regclass('public.owners') IS NOT NULL "
                "AND to_regclass('public.auth_sessions') IS NOT NULL"
            ))
    except SQLAlchemyError:
        logger.warning("database_unavailable")
        database_ok = False
    try:
        redis_ok = cache.ping()
    except RedisError:
        logger.warning("redis_unavailable")
        redis_ok = False
    healthy = database_ok and redis_ok
    return JSONResponse(
        {
            "status": "ready" if healthy else "unavailable",
            "services": {"database": bool(database_ok), "redis": bool(redis_ok)},
        },
        status_code=200 if healthy else 503,
    )

