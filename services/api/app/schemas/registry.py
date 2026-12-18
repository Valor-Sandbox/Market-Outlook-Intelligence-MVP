"""API contracts for institutions, sources, sync runs and content inventory."""

import re
import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from app.connectors.youtube_feed import CHANNEL_ID_RE
from app.models.enums import CONTENT_TYPES, INSTITUTION_STATUSES, SOURCE_TYPES

InstitutionStatus = Literal["active", "inactive"]
SourceType = Literal["youtube", "website", "pdf_feed", "api", "manual"]
ContentType = Literal[
    "committee_transcript", "institutional_outlook", "high_conviction_views",
    "asset_class_positioning", "research_report", "market_commentary", "other",
]  # fmt: skip
assert set(InstitutionStatus.__args__) == set(INSTITUTION_STATUSES)  # type: ignore[attr-defined]
assert set(SourceType.__args__) == set(SOURCE_TYPES)  # type: ignore[attr-defined]
assert set(ContentType.__args__) == set(CONTENT_TYPES)  # type: ignore[attr-defined]


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int


class _ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- institutions ----------------------------------------------------------------------


class InstitutionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    institution_type: str | None = Field(default=None, max_length=50)
    website_url: HttpUrl | None = None
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")


class InstitutionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    institution_type: str | None = Field(default=None, max_length=50)
    website_url: HttpUrl | None = None
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    status: InstitutionStatus | None = None


class InstitutionOut(_ORM):
    id: uuid.UUID
    name: str
    institution_type: str | None
    website_url: str | None
    country: str | None
    status: str
    created_at: datetime
    updated_at: datetime


# --- sources ---------------------------------------------------------------------------


class SourceScopeConfig(BaseModel):
    """Per-source discovery scope. Unknown keys are rejected to avoid silent typos."""

    model_config = ConfigDict(extra="forbid")

    discovery: Literal["youtube_feed"] = "youtube_feed"
    relevance_classifier: Literal["gaac-rules"] = "gaac-rules"
    default_content_type: ContentType = "committee_transcript"
    committee_members: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("committee_members")
    @classmethod
    def _strip(cls, v: list[str]) -> list[str]:
        return [m.strip() for m in v if m.strip()]


YOUTUBE_URL_RE = re.compile(r"^https://(www\.)?youtube\.com/(@[\w.-]+|channel/UC[\w-]{22})/?$")


class SourceBase(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    source_url: str = Field(min_length=1, max_length=2000)
    external_source_id: str | None = Field(default=None, max_length=255)
    content_types: list[ContentType] = Field(default_factory=list)
    monitoring_frequency: Literal["daily", "weekly", "manual"] = "daily"
    scope_config: SourceScopeConfig = Field(default_factory=SourceScopeConfig)
    priority: int = Field(default=3, ge=1, le=5)


class SourceCreate(SourceBase):
    institution_id: uuid.UUID
    source_type: SourceType
    is_active: bool = False

    @model_validator(mode="after")
    def _youtube_rules(self) -> "SourceCreate":
        if self.source_type == "youtube":
            if not self.external_source_id or not CHANNEL_ID_RE.match(self.external_source_id):
                raise ValueError("YouTube sources need external_source_id = the channel id (UC + 22 chars)")
            if not YOUTUBE_URL_RE.match(self.source_url):
                raise ValueError("source_url must be https://www.youtube.com/@handle or /channel/<id>")
        return self


class SourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    source_url: str | None = Field(default=None, min_length=1, max_length=2000)
    external_source_id: str | None = Field(default=None, max_length=255)
    content_types: list[ContentType] | None = None
    monitoring_frequency: Literal["daily", "weekly", "manual"] | None = None
    scope_config: SourceScopeConfig | None = None
    priority: int | None = Field(default=None, ge=1, le=5)
    is_active: bool | None = None


class SourceOut(_ORM):
    id: uuid.UUID
    institution_id: uuid.UUID
    name: str
    source_type: str
    source_url: str
    external_source_id: str | None
    content_types: list[str]
    monitoring_frequency: str
    scope_config: dict[str, Any]
    priority: int
    is_active: bool
    last_checked_at: datetime | None
    last_synced_at: datetime | None
    created_at: datetime
    updated_at: datetime


# --- sync runs -------------------------------------------------------------------------


class SyncRunOut(_ORM):
    id: uuid.UUID
    source_id: uuid.UUID
    status: str
    started_at: datetime
    completed_at: datetime | None
    items_discovered: int
    items_new: int
    items_updated: int
    items_skipped: int
    items_failed: int
    error_code: str | None
    error_message: str | None
    triggered_by: uuid.UUID | None
    metadata: dict[str, Any] = Field(validation_alias="metadata_")


class SyncAccepted(BaseModel):
    status: Literal["queued"]
    task_id: str
    source_id: uuid.UUID


# --- content ---------------------------------------------------------------------------


class ContentItemOut(_ORM):
    id: uuid.UUID
    source_id: uuid.UUID
    external_id: str | None
    canonical_url: str
    title: str
    description: str | None
    content_type: str
    content_format: str
    published_at: datetime | None
    ingestion_status: str
    review_status: str
    relevance_status: str
    relevance_reason: str | None
    relevance_signals: list[Any]
    classifier_version: str | None
    classified_at: datetime | None
    last_seen_at: datetime | None
    created_at: datetime


class ContentItemDetail(ContentItemOut):
    original_metadata: dict[str, Any]
    metadata: dict[str, Any] = Field(validation_alias="metadata_")


class TriageDecision(BaseModel):
    decision: Literal["relevant", "irrelevant"]
    reason: str = Field(min_length=3, max_length=2000)
