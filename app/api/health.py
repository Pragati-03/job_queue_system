import sys
import time
from datetime import datetime, timezone

from fastapi import APIRouter

from app.config import settings
from sqlalchemy import text
from app.database import engine

router = APIRouter(prefix="/health", tags=["health"])

START_TIME = time.monotonic()


@router.get("")
async def health_check() -> dict:
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/info")
async def health_info() -> dict:
    return {
        "python_version": sys.version.split()[0],
        "debug": settings.debug,
        "uptime_seconds": round(time.monotonic() - START_TIME, 1),
    }
@router.get("/db")
async def database_health() -> dict:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": "connected"
        }

    except Exception as e:
        return {
            "status": "error",
            "database": "disconnected",
            "detail": str(e)
        }