"""Source synchronisation: discover → classify → ingest metadata idempotently.

* Idempotent: (source_id, external_id) and (source_id, canonical_url) are unique; a
  re-run updates operational metadata only and never duplicates content.
* The first capture (``original_metadata``) is never overwritten (P3).
* Classification happens once, at first capture; later changes are human triage.
* Each item is processed in its own savepoint: one failure never aborts the sync.
* Only relevant items move to ``captured``; uncertain/irrelevant stay ``discovered``
  (metadata only — nothing is transcribed or analysed).
"""

import json
import logging
import uuid
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.connectors.youtube_feed import (
    CHANNEL_ID_RE,
    VIDEO_ID_RE,
    ConnectorError,
    DiscoveredVideo,
    YouTubeFeedClient,
)
from app.models.content import ContentItem
from app.models.registry import Source, SourceSyncLog
from app.services import audit
from app.services.gaac_classifier import classify

__all__ = ["SourceNotSyncable", "classify", "run_sync"]

logger = logging.getLogger(__name__)
MAX_RECORDED_ISSUES = 50


class SourceNotSyncable(Exception):
    pass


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
    existing = db.execute(
        select(ContentItem).where(
            ContentItem.source_id == source.id, ContentItem.external_id == video.video_id
        )
    ).scalar_one_or_none()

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
    relevance[result.status] += 1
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
    return "new", None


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

    log = SourceSyncLog(source_id=source.id, status="running", triggered_by=triggered_by)
    db.add(log)
    db.commit()

    now = _utcnow()
    tally = _Tally()
    relevance: Counter[str] = Counter()
    issues: list[dict[str, str]] = []
    try:
        videos = client.fetch_channel_videos(source.external_source_id or "")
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
            with db.begin_nested():
                outcome, note = _ingest_one(db, source, video, now, relevance)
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
