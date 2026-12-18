"""Source publications, original assets, versioned transcripts and segments."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models._common import created_at, updated_at, uuid_pk
from app.models.enums import (
    ASSET_TYPES,
    CONTENT_FORMATS,
    CONTENT_REVIEW_STATUSES,
    CONTENT_TYPES,
    INGESTION_STATUSES,
    RELEVANCE_STATUSES,
    TRANSCRIPT_STATUSES,
    in_list,
)


class ContentItem(Base):
    __tablename__ = "content_items"
    __table_args__ = (
        CheckConstraint(in_list("content_type", CONTENT_TYPES), name="content_type"),
        CheckConstraint(in_list("content_format", CONTENT_FORMATS), name="content_format"),
        CheckConstraint("duration_seconds IS NULL OR duration_seconds >= 0", name="duration_seconds"),
        CheckConstraint(in_list("ingestion_status", INGESTION_STATUSES), name="ingestion_status"),
        CheckConstraint(in_list("review_status", CONTENT_REVIEW_STATUSES), name="review_status"),
        CheckConstraint(in_list("relevance_status", RELEVANCE_STATUSES), name="relevance_status"),
        UniqueConstraint("source_id", "external_id"),
        # P3 (approved 2026-12-18): the same canonical URL cannot be registered twice per source.
        UniqueConstraint("source_id", "canonical_url"),
        Index(
            "uq_content_source_hash",
            "source_id",
            "content_hash",
            unique=True,
            postgresql_where=sql_text("content_hash IS NOT NULL"),
        ),
        Index("ix_content_published_at", sql_text("published_at DESC")),
        Index("ix_content_status", "ingestion_status", "review_status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.sources.id", ondelete="RESTRICT"), nullable=False
    )
    external_id: Mapped[str | None] = mapped_column(String(255))
    canonical_url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    content_format: Mapped[str] = mapped_column(String(30), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    event_date: Mapped[date | None] = mapped_column(Date)
    authors_or_participants: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=sql_text("'[]'")
    )
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    language: Mapped[str | None] = mapped_column(String(10))
    content_hash: Mapped[str | None] = mapped_column(CHAR(64))
    ingestion_status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=sql_text("'captured'")
    )
    review_status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=sql_text("'pending'")
    )
    relevance_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=sql_text("'unclassified'")
    )
    # P1 (approved 2026-12-18): explainable, versioned relevance classification.
    relevance_reason: Mapped[str | None] = mapped_column(Text)
    relevance_signals: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=sql_text("'[]'")
    )
    classifier_version: Mapped[str | None] = mapped_column(String(80))
    classified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # P3 (approved 2026-12-18): first-capture payload is immutable; ``metadata`` holds the latest seen.
    original_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=sql_text("'{}'")
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=sql_text("'{}'")
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class OriginalAsset(Base):
    __tablename__ = "original_assets"
    __table_args__ = (
        CheckConstraint(in_list("asset_type", ASSET_TYPES), name="asset_type"),
        CheckConstraint("storage_uri IS NOT NULL OR source_url IS NOT NULL", name="location"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    content_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.content_items.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    asset_type: Mapped[str] = mapped_column(String(30), nullable=False)
    storage_uri: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    mime_type: Mapped[str | None] = mapped_column(String(150))
    language: Mapped[str | None] = mapped_column(String(10))
    content_hash: Mapped[str | None] = mapped_column(CHAR(64))
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    rights_or_access_notes: Mapped[str | None] = mapped_column(Text)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=sql_text("'{}'")
    )


class Transcript(Base):
    __tablename__ = "transcripts"
    __table_args__ = (
        CheckConstraint("version > 0", name="version"),
        CheckConstraint(in_list("status", TRANSCRIPT_STATUSES), name="status"),
        CheckConstraint("quality_score IS NULL OR quality_score BETWEEN 0 AND 1", name="quality_score"),
        CheckConstraint("full_text IS NOT NULL OR storage_uri IS NOT NULL", name="body"),
        UniqueConstraint("content_item_id", "version"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    content_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.content_items.id", ondelete="RESTRICT"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    full_text: Mapped[str | None] = mapped_column(Text)
    storage_uri: Mapped[str | None] = mapped_column(Text)
    extraction_method: Mapped[str] = mapped_column(String(80), nullable=False)
    language: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    quality_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    quality_notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()


class ContentSegment(Base):
    __tablename__ = "content_segments"
    __table_args__ = (
        CheckConstraint("segment_index >= 0", name="segment_index"),
        CheckConstraint("page_number IS NULL OR page_number > 0", name="page_number"),
        CheckConstraint(
            "start_timestamp_seconds IS NULL OR start_timestamp_seconds >= 0", name="start_timestamp"
        ),
        CheckConstraint("end_timestamp_seconds IS NULL OR end_timestamp_seconds >= 0", name="end_timestamp"),
        CheckConstraint(
            "start_timestamp_seconds IS NULL OR end_timestamp_seconds IS NULL "
            "OR end_timestamp_seconds >= start_timestamp_seconds",
            name="timestamp_order",
        ),
        UniqueConstraint("transcript_id", "segment_index"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    transcript_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moi.transcripts.id", ondelete="RESTRICT"), nullable=False
    )
    segment_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(200))
    start_timestamp_seconds: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    end_timestamp_seconds: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    page_number: Mapped[int | None] = mapped_column(Integer)
    section_reference: Mapped[str | None] = mapped_column(String(500))
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=sql_text("'{}'")
    )
