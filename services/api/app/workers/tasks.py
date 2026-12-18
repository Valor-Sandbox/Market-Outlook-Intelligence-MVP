"""Discovery jobs. Idempotent: re-running a sync never duplicates content."""

import logging
import uuid

from sqlalchemy import select

from app.api.deps import get_feed_client
from app.connectors.youtube_feed import TransientConnectorError
from app.db.session import get_sessionmaker
from app.models.registry import Source
from app.services.source_sync import SourceNotSyncable, SyncAlreadyRunning, run_sync
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(  # type: ignore[untyped-decorator]
    name="moi.sources.sync",
    autoretry_for=(TransientConnectorError,),
    retry_backoff=30,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=3,
)
def sync_source_task(source_id: str, triggered_by: str | None = None) -> dict[str, object]:
    with get_sessionmaker()() as db:
        try:
            log = run_sync(
                db, uuid.UUID(source_id), get_feed_client(), uuid.UUID(triggered_by) if triggered_by else None
            )
        except SourceNotSyncable as exc:
            logger.warning("source not syncable", extra={"source_id": source_id, "reason": str(exc)})
            return {"source_id": source_id, "status": "not_syncable", "reason": str(exc)}
        except SyncAlreadyRunning as exc:
            # Rejected, not queued or retried: the running sync covers the same feed window.
            logger.info("sync already running; skipped", extra={"source_id": source_id})
            return {
                "source_id": source_id,
                "status": "already_running",
                "running_sync_log_id": str(exc.running_log_id) if exc.running_log_id else None,
            }
        return {"source_id": source_id, "sync_log_id": str(log.id), "status": log.status}


@celery_app.task(name="moi.sources.sync_all_active")  # type: ignore[untyped-decorator]
def sync_all_active_sources() -> list[str]:
    """Scheduled entry point: enqueue one sync per active, daily-monitored YouTube source."""
    with get_sessionmaker()() as db:
        ids = db.scalars(
            select(Source.id).where(
                Source.is_active.is_(True),
                Source.source_type == "youtube",
                Source.monitoring_frequency == "daily",
            )
        ).all()
    for sid in ids:
        sync_source_task.delay(str(sid))
    return [str(i) for i in ids]
