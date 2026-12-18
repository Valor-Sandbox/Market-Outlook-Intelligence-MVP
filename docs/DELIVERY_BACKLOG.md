# Delivery Backlog and Acceptance Criteria

This is the implementation sequence. Prioritize a complete vertical slice over breadth.

## Delivery principles
- First make one source flow reliable.
- Do not add sources before GAAC works end-to-end.
- Human review and evidence are core product capabilities, not later polish.
- Do not build advanced consensus analytics before historical identity and comparability are reliable.
- Keep the product usable with sparse coverage; display coverage and limitations.
- Every phase ends with tested acceptance criteria and updated implementation status.

## Phase 0 — Repository and technical foundation

Tasks:
- [x] Inspect current repository and produce implementation assessment.
- [x] Decide monorepo layout and record decision.
- [x] Set up Python project, FastAPI, SQLAlchemy, Alembic and pytest.
- [x] Set up PostgreSQL and Redis via Docker Compose.
- [x] Add environment configuration and .env.example.
- [x] Add lint/format/type-check tooling.
- [x] Add CI for backend tests, lint and migration checks.
- [x] Establish structured logging and request IDs.
- [x] Reconcile SQL draft with ORM models and JSON Schema; create one canonical migration chain.

Status: implemented and verified locally on 2026-12-18 (see docs/PHASE0_ASSESSMENT.md); CI first run on the PR.

Acceptance:
- Clean checkout can be started following README.
- API health endpoint works.
- Database can be created from zero using migrations.
- CI passes without live provider credentials.
- No secrets committed.
- Migration tests detect schema drift.

## Phase 1 — Source registry and GAAC discovery

Tasks:
- [x] Implement Institution and Source models/APIs.
- [x] Implement Administrator-only source create/edit/activate/deactivate.
- [x] Add source sync logs.
- [ ] Confirm official XP YouTube channel ID using authoritative source; store as configuration. *(Evidence collected — `UCf15n72n6pV0RK6-GOi1s1Q`, see docs/sources/XP_GAAC_CHANNEL_INVESTIGATION.md — awaiting product-owner confirmation; stored as source configuration, not code.)*
- [x] Implement YouTube discovery adapter.
- [x] Implement candidate relevance classifier with reason, signals and version.
- [x] Implement idempotent content ingestion.
- [x] Add manual sync endpoint and job.
- [x] Add uncertain-content triage list.
- [x] Add connector unit tests with fixtures/mocks.

Status: implemented on branch `claude/phase1-source-registry` (stacked on PR #1), pending review; decisions and limitations in docs/PHASE1_NOTES.md. Discovery uses the public channel feed (D2), not the YouTube Data API.

Acceptance:
- Administrator can configure the source without code changes.
- Re-running sync does not duplicate content.
- Video ID and canonical URL are persisted.
- GAAC-relevant, uncertain and irrelevant examples classify correctly.
- Generic XP macro/investment content is not automatically treated as GAAC.
- Failed item does not stop the whole sync.
- Sync logs explain discovered/new/skipped/failed counts.

## Phase 2 — Transcript, document segments and evidence

Tasks:
- [ ] Implement transcript adapter interface.
- [ ] Implement permitted YouTube caption/transcript adapter, subject to availability and terms.
- [ ] Record unavailable/partial/failed transcript status and reason.
- [ ] Add manual transcript upload for authorized users.
- [ ] Version transcript records.
- [ ] Segment transcript with stable segment IDs, text and timestamps.
- [ ] Store original/derived files in object-storage abstraction.
- [ ] Implement evidence model and source-location references.
- [ ] Add transcript viewer or inspectable API.

Acceptance:
- Transcript can be retrieved where legitimately available.
- Unavailable transcript is represented honestly.
- No fabricated text or timestamps.
- Transcript versions do not overwrite prior versions.
- Evidence points to segment and shows timestamp/page/section as available.
- Manual upload is authenticated, authorized and audited.

## Phase 3 — AI Intelligence Engine

Tasks:
- [ ] Implement provider-agnostic AI adapter.
- [ ] Implement deterministic mock provider for CI.
- [ ] Version prompts and schemas.
- [ ] Implement content understanding, macro, allocation, risk/opportunity and scenario extraction.
- [ ] Implement epistemic type and sentiment/conviction/horizon normalization.
- [ ] Require evidence for each material claim.
- [ ] Implement JSON Schema validation.
- [ ] Implement business validation and validation error reporting.
- [ ] Store raw output, normalized output, model/provider/prompt/schema metadata.
- [ ] Persist views, risks, opportunities, scenarios, indicator mentions and not-mentioned coverage.
- [ ] Add analysis retry/re-run with immutable run history.

Acceptance:
- Valid fixture output passes schema and business validation.
- Invalid output is retained for diagnostics but cannot be approved/published.
- Every material view has evidence.
- Conviction is not inferred from rhetorical style.
- AI extraction confidence is separate from institution conviction.
- No source mention is not represented as neutral.
- Original wording and normalized statement are both retained.
- Re-running creates a new analysis run; old run remains unchanged.

## Phase 4 — Review Center and access control

Tasks:
- [ ] Implement authentication.
- [ ] Implement roles: administrator, reviewer, committee_member.
- [ ] Enforce RBAC in API.
- [ ] Implement pending review queue.
- [ ] Build analysis detail with transcript, extracted views and evidence.
- [ ] Implement approve/reject/request-changes actions.
- [ ] Store reviewer, timestamp, comments and corrections.
- [ ] Add audit events.
- [ ] Gate official data queries on approval status.

Acceptance:
- Committee member cannot edit sources or approve.
- Reviewer can review only authorized records.
- Review decision attaches to exact analysis run.
- Unapproved/rejected/invalid analysis never appears in official dashboard queries.
- Human correction does not erase raw AI output.
- All decisions are auditable.

## Phase 5 — Initial Intelligence UI

Tasks:
- [ ] Implement dark institutional design system.
- [ ] Build app shell/navigation and role-aware menus.
- [ ] Build Institutions & Sources screen.
- [ ] Build content inventory and Latest Intelligence.
- [ ] Build Source Report detail.
- [ ] Build Review Center.
- [ ] Build first Executive Dashboard with honest empty states.
- [ ] Show source date, coverage, approval status and evidence links.
- [ ] Add Portuguese/English UI foundation (i18n).

Acceptance:
- User can navigate from source to content to analysis to evidence.
- Dashboard displays approved data only.
- Empty/insufficient coverage is clearly represented.
- Fictional demo data is visibly labelled.
- UI is responsive and accessible for core workflows.

## Phase 6 — Historical Intelligence and comparisons

Tasks:
- [ ] Define and test stable view-series matching.
- [ ] Persist append-only snapshots.
- [ ] Compare consecutive comparable snapshots.
- [ ] Classify view changes with comparability notes.
- [ ] Build institution-level historical timeline.
- [ ] Build cross-institution comparison and coverage metrics.
- [ ] Implement consensus/divergence displays with method disclosure.

Acceptance:
- Snapshot history is never overwritten.
- No comparison across incompatible dimensions without explicit caveat/exclusion.
- Silence is not interpreted as unchanged view.
- Coverage count and participating institutions are visible.
- No unweighted average is presented as institutional consensus.

## Phase 7 — Macro data and indicators

Tasks:
- [ ] Build indicator registry and observation model.
- [ ] Implement one or two open-data connectors selected by product owner.
- [ ] Store frequency, lag, source, methodology, units and observation/release dates.
- [ ] Build Market Overview data panel.
- [ ] Separate quantitative facts from institutional interpretations.

Acceptance:
- Each value has provenance and a date.
- Delayed data is not described as real-time.
- Definitions/units are consistent and displayed.
- API rate limits and licensing caveats are respected.

## Phase 8 — Consolidated Outlook and PDF

Tasks:
- [ ] Build monthly report generation from approved analyses only.
- [ ] Implement report sections from Product Blueprint.
- [ ] Show coverage, cutoff date, source attribution and evidence.
- [ ] Add draft/review/approval/publish/version lifecycle.
- [ ] Generate downloadable PDF.
- [ ] Add Portuguese and English output.
- [ ] Preserve published versions and corrections.

Acceptance:
- Report includes only approved analyses before cutoff timestamp.
- Every material statement has traceable sources.
- Draft cannot be distributed as published.
- Corrections create a new version and retain prior version.
- PDF matches approved report content.

## Phase 9 — Expansion and operational hardening

Tasks:
- [ ] Add next sources only after connector due diligence.
- [ ] Add material-change alerts.
- [ ] Add retry/dead-letter operations interface.
- [ ] Add cost/token monitoring.
- [ ] Add backups and restore test.
- [ ] Complete security and retention review.
- [ ] Prepare cloud deployment.

Acceptance:
- Connector failures are visible and recoverable.
- Alerts are based on material, approved changes.
- Operational metrics and costs are reviewable.
- Backup restore is tested.
- Production-readiness checklist is signed off.

## Phase 10 — Internal Macro Investment Thesis (future)

Tasks:
- [ ] Define internal thesis data model and governance.
- [ ] Store base/upside/downside scenarios, assumptions, arguments, triggers, risks, horizon, conviction, owner and history.
- [ ] Compare external intelligence against internal thesis.
- [ ] Allow AI to surface contradictions/questions only.
- [ ] Require human edits and approval.

Acceptance:
- Internal thesis is clearly separated from external house views.
- AI cannot autonomously change or approve thesis.
- All changes are versioned and attributable.

## Immediate first sprint
Do only:
1. Phase 0 repository audit and backend foundation.
2. Phase 1 minimum source registry and GAAC discovery skeleton.

Do not attempt every phase in one large change. Return with a working local setup, tests, migration evidence and a short demo path before continuing.
