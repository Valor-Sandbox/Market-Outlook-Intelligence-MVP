"""Celery application (Redis broker). Jobs are idempotent and retried with bounded backoff.

Phase 1 adds source sync jobs (app.workers.tasks) and a daily beat schedule.
"""

import logging
from typing import Any

from celery import Celery
from celery.schedules import crontab
from celery.signals import task_postrun, task_prerun

from app.core.config import get_settings
from app.core.context import job_id_var
from app.core.logging import configure_logging

_settings = get_settings()

celery_app = Celery("moi", broker=_settings.redis_url, backend=_settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_default_retry_delay=10,
    enable_utc=True,
    timezone="UTC",
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    worker_hijack_root_logger=False,
    imports=("app.workers.tasks",),
    beat_schedule={
        "daily-source-sync": {
            "task": "moi.sources.sync_all_active",
            "schedule": crontab(minute=0, hour=_settings.scheduled_sync_hour_utc),
        }
    },
)

logger = logging.getLogger("app.worker")
_tokens: dict[str, Any] = {}


@celery_app.on_after_configure.connect  # type: ignore[untyped-decorator]
def _setup_logging(**_: Any) -> None:
    configure_logging(_settings.log_level, _settings.log_format)


@task_prerun.connect  # type: ignore[untyped-decorator]
def _bind_job_id(task_id: str | None = None, **_: Any) -> None:
    if task_id:
        _tokens[task_id] = job_id_var.set(task_id)


@task_postrun.connect  # type: ignore[untyped-decorator]
def _unbind_job_id(task_id: str | None = None, **_: Any) -> None:
    if task_id and (token := _tokens.pop(task_id, None)) is not None:
        job_id_var.reset(token)


@celery_app.task(name="moi.diagnostics.ping")  # type: ignore[untyped-decorator]
def ping() -> str:
    logger.info("worker ping")
    return "pong"
