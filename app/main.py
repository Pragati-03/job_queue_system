import logging

from fastapi import FastAPI

from app.api import health,jobs
from app.config import settings

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

app.include_router(health.router)
app.include_router(jobs.router)


@app.get("/")
async def root() -> dict:
    return {"message": f"{settings.app_name} is running", "docs": "/docs"}


logger.info("Application started in %s mode", settings.environment)