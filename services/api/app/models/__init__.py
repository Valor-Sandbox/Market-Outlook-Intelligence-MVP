"""Import every model so ``Base.metadata`` is complete (Alembic autogenerate / drift checks)."""

from app.models.analysis import (
    AnalysisRun,
    Evidence,
    IndicatorMention,
    InvestmentView,
    RiskOpportunity,
    Scenario,
    indicator_mention_evidences,
    risk_opportunity_evidences,
    scenario_evidences,
)
from app.models.content import ContentItem, ContentSegment, OriginalAsset, Transcript
from app.models.governance import ApiToken, AuditEvent, Report, ReportVersion, Review, Role, User, user_roles
from app.models.history import (
    CrossInstitutionalComparison,
    ViewChange,
    ViewSeries,
    ViewSnapshot,
    comparison_views,
)
from app.models.indicators import Indicator, IndicatorObservation
from app.models.registry import Institution, Source, SourceSyncLog

__all__ = [
    "AnalysisRun",
    "ApiToken",
    "AuditEvent",
    "ContentItem",
    "ContentSegment",
    "CrossInstitutionalComparison",
    "Evidence",
    "Indicator",
    "IndicatorMention",
    "IndicatorObservation",
    "Institution",
    "InvestmentView",
    "OriginalAsset",
    "Report",
    "ReportVersion",
    "Review",
    "RiskOpportunity",
    "Role",
    "Scenario",
    "Source",
    "SourceSyncLog",
    "Transcript",
    "User",
    "ViewChange",
    "ViewSeries",
    "ViewSnapshot",
    "comparison_views",
    "indicator_mention_evidences",
    "risk_opportunity_evidences",
    "scenario_evidences",
    "user_roles",
]
