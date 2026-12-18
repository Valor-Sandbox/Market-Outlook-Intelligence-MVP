"""Institutions & Sources. Reads: any authenticated user. Mutations: administrators only, audited."""

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import FeedClient, Limit, Offset
from app.connectors.youtube_feed import ConnectorError
from app.core.config import get_settings
from app.core.security import Administrator, AnyUser, DbSession
from app.models.registry import Institution, Source
from app.schemas.registry import (
    InstitutionCreate,
    InstitutionOut,
    InstitutionUpdate,
    Page,
    SourceCreate,
    SourceOut,
    SourceUpdate,
    SyncAccepted,
    SyncRunOut,
)
from app.services import audit
from app.services.source_sync import SourceNotSyncable, SyncAlreadyRunning, run_sync

router = APIRouter(tags=["institutions & sources"])


def _jsonable(data: dict[str, Any]) -> dict[str, Any]:
    return {k: (str(v) if v is not None and not isinstance(v, bool | int | float | list | dict) else v)
            for k, v in data.items()}  # fmt: skip


def _conflict(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)


def _get_or_404(db: DbSession, model: type[Institution] | type[Source], obj_id: uuid.UUID) -> Any:
    obj = db.get(model, obj_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return obj


# --- institutions ----------------------------------------------------------------------


@router.get("/institutions", response_model=Page[InstitutionOut])
def list_institutions(
    db: DbSession, _: AnyUser, limit: Limit = 50, offset: Offset = 0
) -> Page[InstitutionOut]:
    total = db.scalar(select(func.count()).select_from(Institution)) or 0
    rows = db.scalars(select(Institution).order_by(Institution.name).limit(limit).offset(offset)).all()
    return Page(
        items=[InstitutionOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset
    )


@router.post("/institutions", response_model=InstitutionOut, status_code=201)
def create_institution(body: InstitutionCreate, db: DbSession, admin: Administrator) -> InstitutionOut:
    data = body.model_dump(mode="json")
    inst = Institution(**data)
    db.add(inst)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("An institution with this name already exists") from exc
    audit.record(db, actor_id=admin.id, action="institution.created", entity_type="institution",
                 entity_id=inst.id, details={"after": data})  # fmt: skip
    db.commit()
    return InstitutionOut.model_validate(inst)


@router.get("/institutions/{institution_id}", response_model=InstitutionOut)
def get_institution(institution_id: uuid.UUID, db: DbSession, _: AnyUser) -> InstitutionOut:
    return InstitutionOut.model_validate(_get_or_404(db, Institution, institution_id))


@router.patch("/institutions/{institution_id}", response_model=InstitutionOut)
def update_institution(
    institution_id: uuid.UUID, body: InstitutionUpdate, db: DbSession, admin: Administrator
) -> InstitutionOut:
    inst: Institution = _get_or_404(db, Institution, institution_id)
    changes = body.model_dump(mode="json", exclude_unset=True)
    before = {k: getattr(inst, k) for k in changes}
    for k, v in changes.items():
        setattr(inst, k, v)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("An institution with this name already exists") from exc
    audit.record(db, actor_id=admin.id, action="institution.updated", entity_type="institution",
                 entity_id=inst.id, details={"before": _jsonable(before), "after": changes})  # fmt: skip
    db.commit()
    db.refresh(inst)
    return InstitutionOut.model_validate(inst)


# --- sources ---------------------------------------------------------------------------


@router.get("/sources", response_model=Page[SourceOut])
def list_sources(
    db: DbSession, _: AnyUser, institution_id: uuid.UUID | None = None, limit: Limit = 50, offset: Offset = 0
) -> Page[SourceOut]:
    q = select(Source)
    if institution_id:
        q = q.where(Source.institution_id == institution_id)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(Source.priority, Source.name).limit(limit).offset(offset)).all()
    return Page(items=[SourceOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset)


@router.post("/sources", response_model=SourceOut, status_code=201)
def create_source(body: SourceCreate, db: DbSession, admin: Administrator) -> SourceOut:
    _get_or_404(db, Institution, body.institution_id)
    data = body.model_dump(mode="json")
    src = Source(**data)
    db.add(src)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("This source is already registered for the institution") from exc
    audit.record(db, actor_id=admin.id, action="source.created", entity_type="source",
                 entity_id=src.id, details={"after": data})  # fmt: skip
    db.commit()
    return SourceOut.model_validate(src)


@router.get("/sources/{source_id}", response_model=SourceOut)
def get_source(source_id: uuid.UUID, db: DbSession, _: AnyUser) -> SourceOut:
    return SourceOut.model_validate(_get_or_404(db, Source, source_id))


@router.patch("/sources/{source_id}", response_model=SourceOut)
def update_source(source_id: uuid.UUID, body: SourceUpdate, db: DbSession, admin: Administrator) -> SourceOut:
    src: Source = _get_or_404(db, Source, source_id)
    changes = body.model_dump(mode="json", exclude_unset=True)
    before = {k: getattr(src, k) for k in changes}
    merged = {
        "institution_id": src.institution_id, "source_type": src.source_type, "name": src.name,
        "source_url": src.source_url, "external_source_id": src.external_source_id,
        "content_types": src.content_types, "monitoring_frequency": src.monitoring_frequency,
        "scope_config": src.scope_config, "priority": src.priority, "is_active": src.is_active, **changes,
    }  # fmt: skip
    try:
        SourceCreate.model_validate(merged)  # the source must stay valid as a whole
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=[e["msg"] for e in exc.errors()]) from exc
    for k, v in changes.items():
        setattr(src, k, v)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("This source is already registered for the institution") from exc
    action = "source.updated"
    if set(changes) == {"is_active"}:
        action = "source.activated" if changes["is_active"] else "source.deactivated"
    audit.record(db, actor_id=admin.id, action=action, entity_type="source", entity_id=src.id,
                 details={"before": _jsonable(before), "after": changes})  # fmt: skip
    db.commit()
    db.refresh(src)
    return SourceOut.model_validate(src)


@router.post(
    "/sources/{source_id}/sync",
    response_model=SyncRunOut | SyncAccepted,
    responses={
        202: {"model": SyncAccepted},
        409: {"description": "Source inactive, not syncable, or a sync of it is already running"},
    },
)
def sync_source(
    source_id: uuid.UUID, db: DbSession, admin: Administrator, client: FeedClient, response: Response
) -> SyncRunOut | SyncAccepted:
    src: Source = _get_or_404(db, Source, source_id)
    if not src.is_active:
        raise _conflict("Source is inactive; activate it before syncing")
    if get_settings().sync_execution_mode == "celery":
        from app.workers.tasks import sync_source_task

        result = sync_source_task.delay(str(src.id), str(admin.id))
        response.status_code = status.HTTP_202_ACCEPTED
        return SyncAccepted(status="queued", task_id=result.id, source_id=src.id)
    try:
        log = run_sync(db, src.id, client, triggered_by=admin.id)
    except SourceNotSyncable as exc:
        raise _conflict(str(exc)) from exc
    except SyncAlreadyRunning as exc:
        raise _conflict(
            f"A sync of this source is already running (sync log {exc.running_log_id}); "
            "wait for it to finish and check /api/v1/sync-runs"
        ) from exc
    except ConnectorError:
        # The failure is recorded in a sync log; return that log instead of a 5xx.
        db.rollback()
        from app.models.registry import SourceSyncLog

        failed = db.scalars(
            select(SourceSyncLog)
            .where(SourceSyncLog.source_id == src.id)
            .order_by(SourceSyncLog.started_at.desc())
        ).first()
        if failed is None:  # pragma: no cover - run_sync always commits a log first
            raise
        log = failed
    return SyncRunOut.model_validate(log)
