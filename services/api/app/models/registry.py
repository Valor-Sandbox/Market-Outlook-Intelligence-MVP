"""Institutions, sources and source synchronisation logs."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CHAR,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models._common import created_at, updated_at, uuid_pk
from app.models.enums import INSTITUTION_STATUSES, SOURCE_TYPES, SYNC_STATUSES, in_list


class Institution(Base):
    __tablename__ = "institutions"
    __table_args__ = (CheckConstraint(in_list("status", INSTITUTION_STATUSES), name="status"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    institution_type: Mapped[str | None] = mapped_column(String(50))
    website_url: Mapped[str | None] = mapped_column(Text)
    country: Mapped[str | None] = mapped_column(CHAR(2))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'active'"))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (
        CheckConstraint(in_list("source_type", SOURCE_TYPES), name="source_type"),
        CheckConstraint("priority BETWEEN 1 AND 5", name="priority"),
        UniqueConstraint("institution_id", "name", "source_url"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    institution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.institutions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    external_source_id: Mapped[str | None] = mapped_column(String(255))
    content_types: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'"))
    monitoring_frequency: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=text("'daily'")
    )
    scope_config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'"))
    priority: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("3"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class SourceSyncLog(Base):
    __tablename__ = "source_sync_logs"
    __table_args__ = (
        CheckConstraint(in_list("status", SYNC_STATUSES), name="status"),
        CheckConstraint("items_discovered >= 0", name="items_discovered"),
        CheckConstraint("items_new >= 0", name="items_new"),
        CheckConstraint("items_updated >= 0", name="items_updated"),
        CheckConstraint("items_skipped >= 0", name="items_skipped"),
        CheckConstraint("items_failed >= 0", name="items_failed"),
        # Per-source sync lease (Phase 1 review): at most one running sync per source.
        Index(
            "uq_source_sync_logs_one_running",
            "source_id",
            unique=True,
            postgresql_where=text("status = 'running'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    items_discovered: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    items_new: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    # P2 (approved 2026-12-18): full per-run accounting.
    items_updated: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    items_skipped: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    items_failed: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("moi.users.id", ondelete="RESTRICT"))
    error_code: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(Text)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'")
    )
