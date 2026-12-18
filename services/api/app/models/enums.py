"""Controlled vocabularies shared by the ORM (CHECK constraints) and API contracts.

Values mirror database/migrations/001_initial_schema.sql (draft) and
schemas/analysis-output.schema.json. Changing a vocabulary is a product decision.
"""

EPISTEMIC_TYPES = (
    "FACT_OR_OBSERVATION",
    "MARKET_EXPECTATION",
    "INDIVIDUAL_OPINION",
    "COMMITTEE_CONSENSUS",
    "FORMAL_DECISION",
    "RECOMMENDATION",
    "SYSTEM_INFERENCE",
)
DIRECTIONS = ("very_negative", "negative", "neutral", "positive", "very_positive", "not_available")
CONVICTIONS = ("low", "moderate", "high", "not_available")
HORIZONS = ("short_term", "medium_term", "long_term", "not_available")
IMPACTS = ("low", "moderate", "high", "not_available")
SCENARIO_TYPES = ("base", "upside", "downside", "tail", "other")

INSTITUTION_STATUSES = ("active", "inactive")
SOURCE_TYPES = ("youtube", "website", "pdf_feed", "api", "manual")
SYNC_STATUSES = ("running", "success", "partial", "failed")
CONTENT_TYPES = (
    "committee_transcript",
    "institutional_outlook",
    "high_conviction_views",
    "asset_class_positioning",
    "research_report",
    "market_commentary",
    "other",
)
CONTENT_FORMATS = ("video", "audio", "pdf", "html", "text", "other")
INGESTION_STATUSES = (
    "discovered",
    "captured",
    "transcription_pending",
    "transcribed",
    "processing",
    "processed",
    "failed",
)
CONTENT_REVIEW_STATUSES = (
    "pending",
    "pending_review",
    "approved",
    "rejected",
    "changes_requested",
    "published",
)
RELEVANCE_STATUSES = ("unclassified", "relevant", "irrelevant", "uncertain")
ASSET_TYPES = ("original_video", "original_audio", "pdf", "html_snapshot", "transcript_file", "other")
TRANSCRIPT_STATUSES = ("completed", "partial", "failed")
ANALYSIS_STATUSES = ("queued", "running", "completed", "partial", "failed", "invalid_output")
RISK_OPPORTUNITY_TYPES = ("risk", "opportunity")
CHANGE_TYPES = (
    "new_view",
    "direction_change",
    "conviction_change",
    "horizon_change",
    "rationale_change",
    "reversal",
    "no_material_change",
)
CHANGE_STATUSES = ("explicit", "normalized", "inferred", "uncertain")
ROLE_NAMES = ("administrator", "reviewer", "committee_member")
REVIEW_DECISIONS = ("approved", "rejected", "changes_requested")
REPORT_TYPES = ("source_report", "comparative_intelligence", "consolidated_outlook")
REPORT_VERSION_STATUSES = ("draft", "pending_review", "approved", "published", "superseded")


def in_list(column: str, values: tuple[str, ...]) -> str:
    """SQL text for a CHECK (column IN (...)) constraint."""
    quoted = ",".join(f"'{v}'" for v in values)
    return f"{column} IN ({quoted})"
