"""Source synchronisation: discover → classify → ingest metadata idempotently.

* Idempotent: (source_id, external_id) and (source_id, canonical_url) are unique; a
  re-run updates operational metadata only and never duplicates content.
* The first capture (``original_metadata``) is never overwritten (P3).
* Classification happens once, at first capture; later changes are human triage.
* Each item is processed in its own savepoint: one failure never aborts the sync.
* Only relevant items move to ``captured``; uncertain/irrelevant stay ``discovered``
  (metadata only — nothing is transcribed or analysed).
* Concurrency: at most one sync runs per source. The ``running`` sync log is an atomic lease
  (partial unique index ``uq_source_sync_logs_one_running``), committed before the HTTP call, so
  no database transaction stays open while the feed is fetched. A second sync for the same source
  is rejected with ``SyncAlreadyRunning`` (API: 409; worker: no retry). A lease older than
  ``SYNC_LEASE_TIMEOUT_SECONDS`` is treated as abandoned and closed as ``failed``.
* Defence in depth: if an insert still loses a race on the unique keys, the item is re-read and
  handled as an existing item (updated/unchanged), not counted as failed. Other database
  errors are not masked.
"""

import json
import logging
import uuid
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.connectors.youtube_feed import (
    CHANNEL_ID_RE,
    VIDEO_ID_RE,
    ConnectorError,
    DiscoveredVideo,
    YouTubeFeedClient,
)
from app.core.config import get_settings
from app.models.content import ContentItem
from app.models.registry import Source, SourceSyncLog
from app.services import audit
from app.services.gaac_classifier import classify

__all__ = ["SourceNotSyncable", "SyncAlreadyRunning", "classify", "run_sync"]

logger = logging.getLogger(__name__)
MAX_RECORDED_ISSUES = 50


UNIQUE_VIOLATION = "23505"
LEASE_INDEX = "uq_source_sync_logs_one_running"


class SourceNotSyncable(Exception):
    pass


class SyncAlreadyRunning(Exception):
    """Another sync of the same source holds the lease. Callers reject (API 409) or skip."""

    def __init__(self, source_id: uuid.UUID, running_log_id: uuid.UUID | None) -> None:
        super().__init__("A sync of this source is already running")
        self.source_id = source_id
        self.running_log_id = running_log_id


def _is_unique_violation(exc: IntegrityError, constraint: str | None = None) -> bool:
    orig = exc.orig
    if getattr(orig, "sqlstate", None) != UNIQUE_VIOLATION:
        return False
    if constraint is None:
        return True
    diag = getattr(orig, "diag", None)
    return getattr(diag, "constraint_name", None) == constraint


@dataclass
class _Tally:
    discovered: int = 0
    new: int = 0
    updated: int = 0
    skipped: int = 0
    failed: int = 0


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _ingestion_status(relevance: str) -> str:
    return "captured" if relevance == "relevant" else "discovered"


def _committee_members(source: Source) -> list[str]:
    members = source.scope_config.get("committee_members", [])
    return [m for m in members if isinstance(m, str)] if isinstance(members, list) else []


def _stable(payload: Mapping[str, Any] | None) -> str:
    """Order-independent, JSON-normalised form of a feed payload, for change detection."""
    return json.dumps(payload or {}, sort_keys=True, ensure_ascii=False, default=str)


def _find_existing(db: Session, source: Source, video_id: str) -> ContentItem | None:
    return db.execute(
        select(ContentItem).where(ContentItem.source_id == source.id, ContentItem.external_id == video_id)
    ).scalar_one_or_none()


def _ingest_one(
    db: Session, source: Source, video: DiscoveredVideo, now: datetime, relevance: Counter[str]
) -> tuple[str, str | None]:
    """Returns (outcome, note). Outcomes: new | updated | unchanged | skipped."""
    if not video.video_id:
        return "skipped", "missing video id"
    if not VIDEO_ID_RE.match(video.video_id):
        return "skipped", "invalid video id"
    if video.channel_id and video.channel_id != source.external_source_id:
        return "skipped", "entry belongs to a different channel"

    raw: dict[str, Any] = dict(video.raw)
    existing = _find_existing(db, source, video.video_id)

    if existing is not None:
        existing.last_seen_at = now
        if _stable(existing.metadata_) != _stable(raw):
            # Any change in the feed payload (title, description, dates, author, thumbnail, ...)
            # refreshes the latest operational view. original_metadata, title and the
            # classification stay as first captured.
            existing.metadata_ = raw
            return "updated", None
        return "unchanged", None

    result = classify(video.title, video.description, _committee_members(source))
    item = ContentItem(
        source_id=source.id,
        external_id=video.video_id,
        canonical_url=video.canonical_url,
        title=video.title or "(untitled)",
        description=video.description,
        content_type=str(source.scope_config.get("default_content_type", "other"))
        if result.status == "relevant"
        else "other",
        content_format="video",
        published_at=video.published_at,
        ingestion_status=_ingestion_status(result.status),
        relevance_status=result.status,
        relevance_reason=result.reason,
        relevance_signals=[s.as_dict() for s in result.signals],
        classifier_version=result.version,
        classified_at=now,
        original_metadata=raw,
        metadata_=raw,
        last_seen_at=now,
    )
    db.add(item)
    db.flush()
    relevance[result.status] += 1
    return "new", None


def _ingest_with_race_retry(
    db: Session, source: Source, video: DiscoveredVideo, now: datetime, relevance: Counter[str]
) -> tuple[str, str | None]:
    """Ingest in a savepoint. If the insert loses a race on a unique key (another transaction
    inserted the same video after our lookup), roll the savepoint back and handle the item once
    more as an existing one. Any other error propagates and is counted as failed."""
    try:
        with db.begin_nested():
            return _ingest_one(db, source, video, now, relevance)
    except IntegrityError as exc:
        if not _is_unique_violation(exc):
            raise
        logger.info("concurrent insert detected; re-reading item", extra={"video_id": video.video_id})
    with db.begin_nested():
        outcome, note = _ingest_one(db, source, video, now, relevance)
    if outcome == "unchanged":
        note = note or "already inserted by a concurrent sync"
    return outcome, note


def _acquire_lease(db: Session, source: Source, triggered_by: uuid.UUID | None) -> SourceSyncLog:
    """Atomically take the per-source lease by committing a 'running' sync log.

    Closes an abandoned lease first (older than SYNC_LEASE_TIMEOUT_SECONDS). Raises
    SyncAlreadyRunning if a live lease exists. Commits, so no transaction is left open."""
    now = _utcnow()
    cutoff = now - timedelta(seconds=get_settings().sync_lease_timeout_seconds)
    expired = (
        db.execute(
            update(SourceSyncLog)
            .where(
                SourceSyncLog.source_id == source.id,
                SourceSyncLog.status == "running",
                SourceSyncLog.started_at < cutoff,
            )
            .values(
                status="failed",
                error_code="stale_sync_lease",
                error_message="Sync lease expired (abandoned run); closed by a later sync",
                completed_at=now,
            )
            .returning(SourceSyncLog.id)
        )
        .scalars()
        .all()
    )
    if expired:
        logger.warning(
            "closed abandoned sync lease",
            extra={"source_id": str(source.id), "sync_log_ids": [str(i) for i in expired]},
        )
    log = SourceSyncLog(source_id=source.id, status="running", triggered_by=triggered_by)
    db.add(log)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if not _is_unique_violation(exc, LEASE_INDEX):
            raise
        running = db.scalars(
            select(SourceSyncLog.id).where(
                SourceSyncLog.source_id == source.id, SourceSyncLog.status == "running"
            )
        ).first()
        logger.info("sync already running", extra={"source_id": str(source.id)})
        raise SyncAlreadyRunning(source.id, running) from exc
    return log


def run_sync(
    db: Session,
    source_id: uuid.UUID,
    client: YouTubeFeedClient,
    triggered_by: uuid.UUID | None = None,
) -> SourceSyncLog:
    """Run one sync. Always leaves a committed SourceSyncLog. Re-raises connector errors
    (after logging them) so a worker can decide to retry transient ones."""
    source = db.get(Source, source_id)
    if source is None:
        raise SourceNotSyncable("Source not found")
    if not source.is_active:
        raise SourceNotSyncable("Source is inactive")
    if source.source_type != "youtube" or not CHANNEL_ID_RE.match(source.external_source_id or ""):
        raise SourceNotSyncable("Only YouTube sources with a valid channel id can be synced")

    log = _acquire_lease(db, source, triggered_by)
    channel_id = source.external_source_id or ""  # read before the HTTP call; no open transaction

    now = _utcnow()
    tally = _Tally()
    relevance: Counter[str] = Counter()
    issues: list[dict[str, str]] = []
    try:
        videos = client.fetch_channel_videos(channel_id)
    except ConnectorError as exc:
        log.status = "failed"
        log.error_code = exc.code
        log.error_message = str(exc)[:2000]
        log.completed_at = _utcnow()
        source.last_checked_at = log.completed_at
        log.metadata_ = {"retryable": exc.transient}
        db.commit()
        logger.warning("source sync failed", extra={"source_id": str(source.id), "error_code": exc.code})
        raise

    for video in videos:
        tally.discovered += 1
        try:
            outcome, note = _ingest_with_race_retry(db, source, video, now, relevance)
        except Exception as exc:
            tally.failed += 1
            logger.exception("item ingestion failed", extra={"video_id": video.video_id})
            if len(issues) < MAX_RECORDED_ISSUES:
                issues.append({"video_id": video.video_id, "outcome": "failed", "error": type(exc).__name__})
            continue
        if outcome == "new":
            tally.new += 1
        elif outcome == "updated":
            tally.updated += 1
        else:
            tally.skipped += 1
            if note and len(issues) < MAX_RECORDED_ISSUES:
                issues.append({"video_id": video.video_id, "outcome": "skipped", "note": note})

    log.items_discovered = tally.discovered
    log.items_new = tally.new
    log.items_updated = tally.updated
    log.items_skipped = tally.skipped
    log.items_failed = tally.failed
    log.status = "partial" if tally.failed else "success"
    log.completed_at = _utcnow()
    log.metadata_ = {
        "adapter": "youtube_feed",
        "new_by_relevance": dict(relevance),
        "issues": issues,
        "note": "Feed lists only the channel's most recent uploads (~15).",
    }
    source.last_checked_at = log.completed_at
    source.last_synced_at = log.completed_at
    audit.record(
        db,
        actor_id=triggered_by,
        action="source.synced",
        entity_type="source",
        entity_id=source.id,
        details={"sync_log_id": str(log.id), "status": log.status, "new": tally.new, "failed": tally.failed},
    )
    db.commit()
    logger.info(
        "source sync completed",
        extra={"source_id": str(source.id), "status": log.status, "discovered": tally.discovered,
               "new": tally.new, "updated": tally.updated, "skipped": tally.skipped, "failed": tally.failed},
    )  # fmt: skip
    return log
