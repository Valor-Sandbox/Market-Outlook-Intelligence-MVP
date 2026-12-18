# Technical Implementation Plan

**Status:** target architecture and implementation guidance. This is not a claim that these services are already deployed.

## 1. Target architecture

Use a modular monolith with asynchronous processing workers.

\`\`\`text
Next.js Web Application
        |
        v
FastAPI Application / REST API
        |
        +------------------------------+
        |                              |
        v                              v
PostgreSQL                      Object Storage
(domain data, history,          (permitted originals,
reviews, reports, audit)         transcripts, exports)
        ^
        |
Celery Workers <---- Redis Broker/Result Backend
        |
        +--> Source Connectors (YouTube first)
        +--> Transcript / Document Extraction
        +--> Segmentation
        +--> AI Provider Adapter
        +--> Schema & Business Validation
        +--> Report Generation
        |
        v
Provider APIs (YouTube / AI / macro data)
\`\`\`

## 2. Recommended stack

| Layer | Default | Notes |
|---|---|---|
| Frontend | Next.js + TypeScript | App Router; componentized UI |
| UI | Tailwind CSS + accessible component primitives | Dark-first design system |
| Backend | Python + FastAPI | Versioned REST API |
| ORM | SQLAlchemy 2.x | Typed models |
| Migrations | Alembic | Canonical migration history |
| Database | PostgreSQL | UUIDs, JSONB, indexes |
| Jobs | Celery | Retryable async tasks |
| Broker | Redis | Local Docker service initially |
| Object storage | S3-compatible | Local MinIO for development, cloud bucket later |
| AI | Provider adapter | Model/provider replaceable |
| Validation | JSON Schema + Pydantic | Schema is canonical contract |
| Tests | pytest; frontend test framework | Unit, integration, contract, e2e |
| Deployment | Docker Compose local; AWS reference | Production choice requires environment confirmation |

Do not hard-wire AWS-specific APIs into domain services. Use adapters/configuration.

## 3. Suggested repository target structure

Adapt to the actual repository after inspection; avoid gratuitous rewrites.

\`\`\`text
/
├── CLAUDE.md
├── README.md
├── .env.example
├── docker-compose.yml
├── apps/
│   └── web/                       # Next.js
├── services/
│   └── api/                       # FastAPI application
│       ├── app/
│       │   ├── api/v1/
│       │   ├── core/
│       │   ├── db/
│       │   ├── models/
│       │   ├── schemas/
│       │   ├── repositories/
│       │   ├── services/
│       │   ├── connectors/
│       │   ├── ai/
│       │   ├── workers/
│       │   └── main.py
│       ├── alembic/
│       ├── tests/
│       └── pyproject.toml
├── packages/
│   └── contracts/                 # shared API/JSON contracts if useful
├── schemas/
│   └── analysis-output.schema.json
├── database/
│   └── migrations/                # reconcile with Alembic; one canonical migration path
├── docs/
├── scripts/
└── .github/workflows/
\`\`\`

The current repository contains documentation, JSON Schema and a draft SQL migration. It does not yet contain this complete application structure. Claude Code must inspect before deciding whether to create a monorepo or use a simpler backend-first structure.

## 4. Domain boundaries

Suggested backend modules:
- institutions: institution registry.
- sources: source registry, configuration and sync state.
- ingestion: discovery, deduplication, source content and asset storage.
- transcription: transcript adapters, versions and segments.
- analysis: analysis run lifecycle and output validation.
- intelligence: investment views, evidence, risks, opportunities, scenarios and indicator mentions.
- history: view series, snapshots and changes.
- comparison: cross-institution comparison and coverage.
- review: human decisions, comments and corrections.
- reports: source reports, monthly outlook and versioning.
- users: authentication, roles and authorization.
- audit: security and business audit events.
- operations: scheduled jobs, sync logs, retries and health.

Keep business rules out of HTTP controllers and UI components.

## 5. Data model — canonical domain concepts

The existing database/migrations/001_initial_schema.sql is a starting draft, not yet a verified migration. Claude Code must validate it against the domain model and JSON Schema, fix inconsistencies and establish one migration source of truth (prefer Alembic).

Core entities:
- Institution
- Source
- SourceSyncLog
- ContentItem
- OriginalAsset
- Transcript
- ContentSegment
- AnalysisRun
- InvestmentView
- Evidence
- RiskOpportunity
- Scenario
- Indicator
- IndicatorObservation
- IndicatorMention
- ViewSeries
- ViewSnapshot
- ViewChange
- CrossInstitutionalComparison
- ComparisonView
- User / Role / UserRole
- Review
- Report / ReportVersion
- AuditEvent

Important modeling rules:
1. ContentItem is the source publication; AnalysisRun is one immutable processing attempt.
2. Transcript is versioned; segments belong to a transcript version.
3. Extracted views belong to an analysis run. Evidence is a first-class relation to segments and claims.
4. A ViewSeries represents a comparable continuing institutional thesis across publications. Matching must use institution + stable normalized dimensions and be reviewed/tested; do not naïvely match every view sharing a broad topic.
5. ViewSnapshot stores a point-in-time state. Do not overwrite snapshots.
6. ViewChange compares two snapshots and retains reason and comparability status.
7. Review decision attaches to a specific analysis run.
8. Reports refer to exact approved analysis-run IDs and a cutoff timestamp.
9. Human corrections must be recorded separately from raw AI output.
10. Use foreign keys, unique constraints and indexes for idempotency and common dashboard filters.

### Important schema audit before implementation
The initial SQL migration and JSON Schema are drafts. Validate:
- all output objects have a persistence destination and evidence relationship;
- the view snapshot/series relationship is coherent;
- risk, scenario and indicator evidence links are representable;
- not_mentioned is persisted if used by comparisons/coverage;
- review approval applies to one immutable analysis run;
- report provenance is relationally queryable, not only hidden in JSON arrays;
- constraints and indexes match query patterns;
- schema uses one canonical PostgreSQL schema/search path consistently;
- SQL is not applied in parallel with Alembic creating duplicate tables.

Do not silently discard fields from the JSON contract.

## 6. API conventions

Use /api/v1, OpenAPI documentation and typed request/response schemas.

Suggested resource groups (final endpoints can be refined without changing semantics):
- GET/POST /institutions
- GET/POST /sources
- PATCH /sources/{id}
- POST /sources/{id}/sync
- GET /sync-runs
- GET /content-items
- GET /content-items/{id}
- GET /content-items/{id}/transcript
- POST /content-items/{id}/analyze
- GET /analysis-runs/{id}
- GET /review-queue
- POST /analysis-runs/{id}/review
- GET /dashboard/summary
- GET /views
- GET /comparisons
- GET /history/changes
- GET /reports
- POST /reports/monthly/generate
- GET /reports/{id}/versions

Use pagination, filtering, stable error response format, request IDs and authorization. Avoid exposing raw provider credentials or internal stack traces.

## 7. AI analysis pipeline

Inputs: source/institution metadata; content metadata; original transcript/document text and segments; current taxonomy; JSON Schema version; prompt version and provider/model configuration.

Stages:
1. Content understanding and document coverage.
2. Macro extraction.
3. Asset allocation extraction.
4. Risks and opportunities extraction.
5. Scenarios and indicators to monitor.
6. Sentiment, conviction and horizon normalization.
7. Historical comparison (separate process; do not mix with source extraction).
8. JSON Schema validation.
9. Business validation: evidence, attribution, allowed taxonomy, no unsupported probability/conviction/horizon, etc.
10. Persist raw output and normalized structured result.

Each run records provider, model, prompt version, schema version, parameters, timestamps, token usage/cost if available, status and errors. Raw AI output remains available for audit. Invalid output is not a completed analysis and cannot be reviewed as if valid.

### Epistemic and provenance controls
- Source expression retained verbatim.
- Normalized statement is separate.
- Direction, conviction and horizon each carry provenance status.
- Extraction confidence is not institutional conviction.
- Explicit consensus only when source explicitly presents committee consensus.
- SYSTEM_INFERENCE is clearly labeled and must not masquerade as a source statement.
- Missing dimensions are represented as unavailable/not mentioned, not neutral.
- Every material claim has evidence references to source segments/pages/timestamps.

Use a mock AI provider for deterministic tests. Production provider selection is configurable and must not be assumed.

## 8. GAAC connector requirements

Follow docs/GAAC_PIPELINE.md.
- Confirm official XP YouTube channel ID; do not guess it.
- Configure channel ID and discovery scope rather than hard-coding an unverified URL.
- Discover candidates from channel uploads/search strategy supported by YouTube API.
- Classify relevant / uncertain / irrelevant with reason and classifier version.
- Only relevant items enter full analysis; uncertain items go to triage.
- Store video ID as external ID, canonical URL, title, description, publish date, duration, channel identity and capture timestamp.
- Deduplicate by source + external ID, canonical URL and content hash.
- Transcripts only from permitted and actually available sources. Never bypass access controls or fabricate captions.
- If transcript is unavailable, retain metadata and explicit unavailable status.
- Preserve timestamps and speaker only when provided/verified.
- Sync must isolate failures per video and be safe to rerun.

## 9. Quantitative macro data

Potential open/public sources:
- FRED: https://fred.stlouisfed.org/
- IMF WEO: https://www.imf.org/en/Publications/WEO
- World Bank: https://data.worldbank.org/
- Eurostat: https://ec.europa.eu/eurostat
- OECD: https://www.oecd.org/en/data.html
- CBOE: https://www.cboe.com/

Validate API availability, license, rate limits, definitions and update cadence before implementation. Publicly accessible does not mean real-time or unrestricted redistribution. No Bloomberg/LSEG/FactSet entitlement is assumed.

Store source, source series identifier, region, value, unit, observation date, release date, frequency, lag, methodology, capture timestamp and license notes.

## 10. Review and publication gates

Content processing status and publication/review status should be modeled separately where necessary.

Target lifecycle: Captured → Processing → Pending Review → Approved → Published.  
Other outcomes: Rejected, Changes Requested, Failed / Partial / Insufficient Source.

Rules:
- Only a reviewer/authorized administrator can approve.
- Only an approved analysis run can be included in official dashboards/reports.
- Published report version requires an approval record.
- Corrections create new versions and retain previous versions.
- All approval, rejection, edits and privileged source changes are audited.

## 11. Security and privacy
- Authentication required before non-public use.
- Backend RBAC and object-level authorization.
- Least-privilege roles.
- Secrets in environment/secret manager; .env ignored.
- Audit access and mutation of sensitive system objects.
- Validate uploaded file type/size; scan where infrastructure supports it.
- Protect signed object-storage URLs and limit their lifetime.
- Do not store private client portfolios or personal financial account data in this product scope.
- Establish retention, deletion and source-rights policy before production.
- Rate-limit authentication and expensive sync/analyze endpoints.
- Never log API keys, access tokens or sensitive headers.

## 12. Observability and resilience
- Structured JSON logs with correlation/request/job IDs.
- Sync and analysis run status, duration, retry count and error class.
- Metrics: discovered, relevant, uncertain, irrelevant, transcript availability, analysis success/failure, schema invalidity, pending review age, cost/tokens.
- Retry transient failures with bounded exponential backoff and jitter.
- Do not retry permanent errors indefinitely.
- Dead-letter/failure inspection path.
- One failed content item must not abort the whole source sync.
- Health/readiness endpoints for API, database, Redis and worker.

## 13. Local development and deployment

First provide a reliable local developer environment using Docker Compose:
- web (if included in first phase);
- API;
- PostgreSQL;
- Redis;
- worker;
- scheduler (may be separate process);
- MinIO (optional for local S3-compatible storage).

Provide .env.example with placeholders only; migration commands; seed command for fictional development data; test/lint/type-check commands; local startup and reset instructions.

AWS deployment, backups, monitoring, TLS, IAM, secrets manager and object lifecycle rules are separate deployment tasks after local flow is stable.

## 14. Testing strategy
- Unit: classifiers, normalization, permissions, idempotency, state transitions.
- Contract: JSON Schema positive/negative fixtures.
- Integration: PostgreSQL repositories, migrations, object storage adapter, Celery tasks.
- Connector: YouTube adapter mocked; no live API dependency for regular CI.
- AI: deterministic mock provider; fixture-based extraction and schema validation.
- Review: approved/rejected/changes requested; verify approval binds to exact run.
- Security: role access, unauthorized source administration, file upload validation.
- E2E: fixture video → ingest → transcript fixture → analysis fixture → review → approved dashboard.
- Regression: unapproved/invalid outputs never appear in official views or reports.

## 15. Production readiness
Do not call the system production-ready until authentication, RBAC, backups/restore test, monitoring, secret management, retention/rights review, deployment configuration, migrations, security review and end-to-end acceptance tests are complete.
