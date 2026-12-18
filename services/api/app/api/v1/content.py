"""Sync runs, content inventory and relevance triage (operational views: reviewers/admins)."""

import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.api.deps import Limit, Offset
from app.core.security import DbSession, ReviewerOrAdmin
from app.models.content import ContentItem
from app.models.registry import SourceSyncLog
from app.schemas.registry import ContentItemDetail, ContentItemOut, Page, SyncRunOut, TriageDecision
from app.services import audit

router = APIRouter(tags=["discovery"])

TRIAGE_VERSION = "human-triage"


@router.get("/sync-runs", response_model=Page[SyncRunOut])
def list_sync_runs(
    db: DbSession,
    _: ReviewerOrAdmin,
    source_id: uuid.UUID | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[SyncRunOut]:
    q = select(SourceSyncLog)
    if source_id:
        q = q.where(SourceSyncLog.source_id == source_id)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(SourceSyncLog.started_at.desc()).limit(limit).offset(offset)).all()
    return Page(items=[SyncRunOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset)


@router.get("/sync-runs/{run_id}", response_model=SyncRunOut)
def get_sync_run(run_id: uuid.UUID, db: DbSession, _: ReviewerOrAdmin) -> SyncRunOut:
    log = db.get(SourceSyncLog, run_id)
    if log is None:
        raise HTTPException(status_code=404, detail="Sync run not found")
    return SyncRunOut.model_validate(log)


def _content_page(
    db: DbSession, source_id: uuid.UUID | None, relevance: str | None, limit: int, offset: int
) -> Page[ContentItemOut]:
    q = select(ContentItem)
    if source_id:
        q = q.where(ContentItem.source_id == source_id)
    if relevance:
        q = q.where(ContentItem.relevance_status == relevance)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(
        q.order_by(ContentItem.published_at.desc().nulls_last(), ContentItem.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return Page(
        items=[ContentItemOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset
    )


@router.get("/content-items", response_model=Page[ContentItemOut])
def list_content_items(
    db: DbSession,
    _: ReviewerOrAdmin,
    source_id: uuid.UUID | None = None,
    relevance_status: Literal["unclassified", "relevant", "uncertain", "irrelevant"] | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ContentItemOut]:
    return _content_page(db, source_id, relevance_status, limit, offset)


@router.get("/triage", response_model=Page[ContentItemOut], summary="Uncertain items awaiting human triage")
def triage_queue(
    db: DbSession,
    _: ReviewerOrAdmin,
    source_id: uuid.UUID | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ContentItemOut]:
    return _content_page(db, source_id, "uncertain", limit, offset)


@router.get("/content-items/{content_id}", response_model=ContentItemDetail)
def get_content_item(content_id: uuid.UUID, db: DbSession, _: ReviewerOrAdmin) -> ContentItemDetail:
    item = db.get(ContentItem, content_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Content item not found")
    return ContentItemDetail.model_validate(item)


@router.post("/content-items/{content_id}/triage", response_model=ContentItemDetail)
def triage_content_item(
    content_id: uuid.UUID, body: TriageDecision, db: DbSession, user: ReviewerOrAdmin
) -> ContentItemDetail:
    """Human relevance decision. The machine classification is kept in the audit trail."""
    item = db.get(ContentItem, content_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Content item not found")
    if item.ingestion_status not in ("discovered", "captured"):
        raise HTTPException(
            status_code=409, detail="Item is already in processing; relevance can no longer change"
        )
    before = {
        "relevance_status": item.relevance_status,
        "relevance_reason": item.relevance_reason,
        "relevance_signals": item.relevance_signals,
        "classifier_version": item.classifier_version,
        "ingestion_status": item.ingestion_status,
    }
    now = datetime.now(UTC)
    item.relevance_status = body.decision
    item.relevance_reason = body.reason
    item.classifier_version = TRIAGE_VERSION
    item.classified_at = now
    item.ingestion_status = "captured" if body.decision == "relevant" else "discovered"
    if body.decision == "relevant" and item.content_type == "other":
        from app.models.registry import Source

        src = db.get(Source, item.source_id)
        if src is not None:
            item.content_type = str(src.scope_config.get("default_content_type", "other"))
    audit.record(
        db,
        actor_id=user.id,
        action="content.relevance_triaged",
        entity_type="content_item",
        entity_id=item.id,
        details={"before": before, "after": {"relevance_status": body.decision, "reason": body.reason}},
    )
    db.commit()
    db.refresh(item)
    return ContentItemDetail.model_validate(item)
