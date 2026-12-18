"""Immutable analysis runs and the intelligence extracted from them, with evidence links."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models._common import created_at, uuid_pk
from app.models.enums import (
    ANALYSIS_STATUSES,
    CONVICTIONS,
    DIRECTIONS,
    EPISTEMIC_TYPES,
    HORIZONS,
    IMPACTS,
    RISK_OPPORTUNITY_TYPES,
    SCENARIO_TYPES,
    in_list,
)

_TS_CHECKS = (
    ("timestamp_start_seconds IS NULL OR timestamp_start_seconds >= 0", "timestamp_start"),
    ("timestamp_end_seconds IS NULL OR timestamp_end_seconds >= 0", "timestamp_end"),
    (
        "timestamp_start_seconds IS NULL OR timestamp_end_seconds IS NULL "
        "OR timestamp_end_seconds >= timestamp_start_seconds",
        "timestamp_order",
    ),
)


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"
    __table_args__ = (
        CheckConstraint(in_list("status", ANALYSIS_STATUSES), name="status"),
        CheckConstraint(
            "completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at", name="time_order"
        ),
        Index("ix_analysis_content_created", "content_item_id", text("created_at DESC")),
        Index("ix_analysis_status", "status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    content_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.content_items.id", ondelete="RESTRICT"), nullable=False
    )
    transcript_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("moi.transcripts.id", ondelete="RESTRICT")
    )
    model_provider: Mapped[str] = mapped_column(String(80), nullable=False)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(80), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(30), nullable=False, server_default=text("'1.0'"))
    parameters_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'")
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    raw_output: Mapped[Any | None] = mapped_column(JSONB)
    structured_output: Mapped[Any | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()


class InvestmentView(Base):
    __tablename__ = "investment_views"
    __table_args__ = (
        CheckConstraint(in_list("epistemic_type", EPISTEMIC_TYPES), name="epistemic_type"),
        CheckConstraint(in_list("direction", DIRECTIONS), name="direction"),
        CheckConstraint(in_list("conviction", CONVICTIONS), name="conviction"),
        CheckConstraint(in_list("horizon", HORIZONS), name="horizon"),
        CheckConstraint("extraction_confidence BETWEEN 0 AND 1", name="extraction_confidence"),
        Index("ix_views_topic_region", "topic", "region"),
        Index("ix_views_asset", "asset_class", "asset_subclass"),
        Index("ix_views_direction", "direction", "conviction", "horizon"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.analysis_runs.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    region: Mapped[str | None] = mapped_column(String(80))
    asset_class: Mapped[str | None] = mapped_column(String(80))
    asset_subclass: Mapped[str | None] = mapped_column(String(100))
    instrument_or_market: Mapped[str | None] = mapped_column(String(200))
    epistemic_type: Mapped[str] = mapped_column(String(40), nullable=False)
    direction: Mapped[str] = mapped_column(String(20), nullable=False)
    conviction: Mapped[str] = mapped_column(String(20), nullable=False)
    horizon: Mapped[str] = mapped_column(String(20), nullable=False)
    original_expression: Mapped[str | None] = mapped_column(Text)
    normalized_statement: Mapped[str] = mapped_column(Text, nullable=False)
    direction_provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    conviction_provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    horizon_provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    extraction_confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    attribution: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = created_at()


class Evidence(Base):
    __tablename__ = "evidences"
    __table_args__ = (
        CheckConstraint("page_number IS NULL OR page_number > 0", name="page_number"),
        *(CheckConstraint(sql, name=name) for sql, name in _TS_CHECKS),
        Index("ix_evidence_view", "investment_view_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    investment_view_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("moi.investment_views.id", ondelete="RESTRICT")
    )
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.analysis_runs.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    segment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("moi.content_segments.id", ondelete="RESTRICT"), index=True
    )
    quote: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column()
    section_reference: Mapped[str | None] = mapped_column(String(500))
    timestamp_start_seconds: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    timestamp_end_seconds: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    source_url: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()


class RiskOpportunity(Base):
    __tablename__ = "risks_opportunities"
    __table_args__ = (
        CheckConstraint(in_list("item_type", RISK_OPPORTUNITY_TYPES), name="item_type"),
        CheckConstraint(in_list("horizon", HORIZONS), name="horizon"),
        CheckConstraint("probability IS NULL OR probability BETWEEN 0 AND 1", name="probability"),
        CheckConstraint(in_list("impact", IMPACTS), name="impact"),
        CheckConstraint(in_list("epistemic_type", EPISTEMIC_TYPES), name="epistemic_type"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.analysis_runs.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    item_type: Mapped[str] = mapped_column(String(15), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    region: Mapped[str | None] = mapped_column(String(80))
    horizon: Mapped[str] = mapped_column(String(20), nullable=False)
    probability: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    impact: Mapped[str] = mapped_column(String(20), nullable=False)
    epistemic_type: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = created_at()


class Scenario(Base):
    __tablename__ = "scenarios"
    __table_args__ = (
        CheckConstraint(in_list("scenario_type", SCENARIO_TYPES), name="scenario_type"),
        CheckConstraint("probability IS NULL OR probability BETWEEN 0 AND 1", name="probability"),
        CheckConstraint(in_list("horizon", HORIZONS), name="horizon"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.analysis_runs.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    scenario_type: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    assumptions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'"))
    triggers: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'"))
    probability: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    horizon: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = created_at()


class IndicatorMention(Base):
    __tablename__ = "indicator_mentions"

    id: Mapped[uuid.UUID] = uuid_pk()
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.analysis_runs.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    indicator_name: Mapped[str] = mapped_column(String(200), nullable=False)
    region: Mapped[str | None] = mapped_column(String(80))
    reason_to_monitor: Mapped[str] = mapped_column(Text, nullable=False)
    trigger_or_threshold: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()


def _evidence_link(name: str, owner_col: str, owner_table: str, owner_short: str) -> Table:
    return Table(
        name,
        Base.metadata,
        Column(
            owner_col,
            ForeignKey(f"moi.{owner_table}.id", ondelete="RESTRICT", name=f"fk_{name}_{owner_short}"),
            primary_key=True,
        ),
        Column(
            "evidence_id",
            ForeignKey("moi.evidences.id", ondelete="RESTRICT"),
            primary_key=True,
            index=True,
        ),
    )


risk_opportunity_evidences = _evidence_link(
    "risk_opportunity_evidences", "risk_opportunity_id", "risks_opportunities", "owner"
)
scenario_evidences = _evidence_link("scenario_evidences", "scenario_id", "scenarios", "owner")
indicator_mention_evidences = _evidence_link(
    "indicator_mention_evidences", "indicator_mention_id", "indicator_mentions", "owner"
)
