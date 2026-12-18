"""Liveness and readiness probes.

/health  — process is up (no dependencies).
/ready   — dependencies reachable: PostgreSQL (and migrated) and Redis.
"""

import logging
from typing import Literal

import redis
from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import text

from app import __version__
from app.core.config import get_settings
from app.db.session import get_engine

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)

CheckStatus = Literal["ok", "error"]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    environment: str


class DependencyCheck(BaseModel):
    status: CheckStatus
    detail: str | None = None


class ReadinessResponse(BaseModel):
    status: CheckStatus
    checks: dict[str, DependencyCheck]


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", version=__version__, environment=get_settings().app_env)


def _check_database() -> DependencyCheck:
    settings = get_settings()
    try:
        with get_engine().connect() as conn:
            revision = conn.execute(
                text(f"SELECT version_num FROM {settings.db_schema}.alembic_version")  # noqa: S608
            ).scalar_one_or_none()
        if revision is None:
            return DependencyCheck(status="error", detail="database not migrated")
        return DependencyCheck(status="ok", detail=f"migration {revision}")
    except Exception as exc:
        logger.warning("database readiness check failed", extra={"error_class": type(exc).__name__})
        return DependencyCheck(status="error", detail="database unreachable or not migrated")


def _check_redis() -> DependencyCheck:
    try:
        client = redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=2, socket_timeout=2)
        client.ping()
        return DependencyCheck(status="ok")
    except Exception as exc:
        logger.warning("redis readiness check failed", extra={"error_class": type(exc).__name__})
        return DependencyCheck(status="error", detail="redis unreachable")


@router.get("/ready", response_model=ReadinessResponse)
def ready(response: Response) -> ReadinessResponse:
    checks = {"database": _check_database(), "redis": _check_redis()}
    overall: CheckStatus = "ok" if all(c.status == "ok" for c in checks.values()) else "error"
    if overall != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(status=overall, checks=checks)
