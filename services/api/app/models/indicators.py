"""Quantitative indicator registry and observations (no live market-data entitlement assumed)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Date, DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models._common import uuid_pk


class Indicator(Base):
    __tablename__ = "indicators"

    id: Mapped[uuid.UUID] = uuid_pk()
    canonical_name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    category: Mapped[str | None] = mapped_column(String(80))
    default_unit: Mapped[str | None] = mapped_column(String(50))
    description: Mapped[str | None] = mapped_column(Text)


class IndicatorObservation(Base):
    __tablename__ = "indicator_observations"
    __table_args__ = (
        # NULLS NOT DISTINCT: the draft's plain UNIQUE allowed duplicate rows when region IS NULL.
        UniqueConstraint(
            "indicator_id",
            "source_name",
            "region",
            "observation_date",
            name="uq_indicator_observations_natural_key",
            postgresql_nulls_not_distinct=True,
        ),
        Index("ix_indicator_obs_date", "indicator_id", text("observation_date DESC")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    indicator_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.indicators.id", ondelete="RESTRICT"), nullable=False
    )
    source_name: Mapped[str] = mapped_column(String(150), nullable=False)
    region: Mapped[str | None] = mapped_column(String(80))
    observation_date: Mapped[date] = mapped_column(Date, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    value: Mapped[Decimal] = mapped_column(Numeric(24, 8), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(50))
    frequency: Mapped[str | None] = mapped_column(String(30))
    methodology: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'")
    )
