"""View series, append-only snapshots, view changes and cross-institution comparisons."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models._common import created_at, uuid_pk
from app.models.enums import CHANGE_STATUSES, CHANGE_TYPES, in_list


class ViewSeries(Base):
    __tablename__ = "view_series"
    __table_args__ = (
        UniqueConstraint("institution_id", "view_key"),
        Index("ix_view_series_dimensions", "topic", "region", "asset_class", "asset_subclass"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    institution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.institutions.id", ondelete="RESTRICT"), nullable=False
    )
    view_key: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    region: Mapped[str | None] = mapped_column(String(80))
    asset_class: Mapped[str | None] = mapped_column(String(80))
    asset_subclass: Mapped[str | None] = mapped_column(String(100))
    instrument_or_market: Mapped[str | None] = mapped_column(String(200))
    epistemic_type: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = created_at()


class ViewSnapshot(Base):
    __tablename__ = "view_snapshots"
    __table_args__ = (
        UniqueConstraint("investment_view_id", "snapshot_hash"),
        Index("ix_snapshots_view_date", "investment_view_id", text("snapshot_at DESC")),
        # Added vs draft: the institution timeline query walks a series by date.
        Index("ix_snapshots_series_date", "series_id", text("snapshot_at DESC")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    series_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.view_series.id", ondelete="RESTRICT"), nullable=False
    )
    investment_view_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.investment_views.id", ondelete="RESTRICT"), nullable=False
    )
    snapshot_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    source_published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    direction: Mapped[str] = mapped_column(String(20), nullable=False)
    conviction: Mapped[str] = mapped_column(String(20), nullable=False)
    horizon: Mapped[str] = mapped_column(String(20), nullable=False)
    normalized_statement: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(Uuid), nullable=False, server_default=text("'{}'")
    )
    snapshot_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)


class ViewChange(Base):
    __tablename__ = "view_changes"
    __table_args__ = (
        CheckConstraint(in_list("change_type", CHANGE_TYPES), name="change_type"),
        CheckConstraint(in_list("change_status", CHANGE_STATUSES), name="change_status"),
        CheckConstraint("previous_snapshot_id <> current_snapshot_id", name="distinct_snapshots"),
        UniqueConstraint(
            "previous_snapshot_id",
            "current_snapshot_id",
            "change_type",
            name="uq_view_changes_snapshot_pair_type",
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    previous_snapshot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.view_snapshots.id", ondelete="RESTRICT"), nullable=False
    )
    current_snapshot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.view_snapshots.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    change_type: Mapped[str] = mapped_column(String(30), nullable=False)
    change_status: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    comparability_notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()


class CrossInstitutionalComparison(Base):
    __tablename__ = "cross_institutional_comparisons"
    __table_args__ = (CheckConstraint("coverage_count >= 0", name="coverage_count"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    region: Mapped[str | None] = mapped_column(String(80))
    asset_class: Mapped[str | None] = mapped_column(String(80))
    horizon: Mapped[str | None] = mapped_column(String(20))
    comparison_period_start: Mapped[date | None] = mapped_column(Date)
    comparison_period_end: Mapped[date | None] = mapped_column(Date)
    comparison_method: Mapped[str] = mapped_column(String(80), nullable=False)
    result: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    coverage_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    caveats: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'"))
    created_at: Mapped[datetime] = created_at()


comparison_views = Table(
    "comparison_views",
    Base.metadata,
    Column(
        "comparison_id",
        ForeignKey(
            "moi.cross_institutional_comparisons.id",
            ondelete="RESTRICT",
            name="fk_comparison_views_comparison",
        ),
        primary_key=True,
    ),
    Column(
        "investment_view_id",
        ForeignKey("moi.investment_views.id", ondelete="RESTRICT"),
        primary_key=True,
        index=True,
    ),
)
