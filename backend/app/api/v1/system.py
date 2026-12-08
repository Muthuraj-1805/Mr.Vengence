from fastapi import APIRouter, Depends

from app.config import Settings, get_settings

router = APIRouter(prefix="/api/v1")


@router.get("/system/info")
def system_info(settings: Settings = Depends(get_settings)):
    return {
        "name": "ALTER",
        "version": settings.alter_version,
        "environment": settings.alter_env,
        "services": ["api", "postgresql", "redis", "worker", "scheduler", "web"],
        "development_mode": settings.alter_env == "development",
        "phase": 1,
    }

