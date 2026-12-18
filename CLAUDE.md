# Claude Code — Project Instructions

You are the implementation engineer for **Market Outlook Intelligence**. Product planning and architecture are documented in this repository. Your job is to implement the approved product faithfully, validate it, and report evidence of completion.

## Mandatory first steps
1. Read this file completely.
2. Read docs/CLAUDE_CODE_HANDOVER.md.
3. Read docs/PRODUCT_BLUEPRINT.md, docs/TECHNICAL_IMPLEMENTATION_PLAN.md, docs/DELIVERY_BACKLOG.md and docs/UX_AND_DESIGN_SYSTEM.md.
4. Read the existing docs/PRODUCT_AND_TECHNICAL_SPECIFICATION.md, docs/GAAC_PIPELINE.md, docs/AI_EXTRACTION_FRAMEWORK.md, docs/ARCHITECTURE.md, docs/DATA_MODEL.md, docs/REQUIREMENTS.md, schemas/analysis-output.schema.json and database/migrations/001_initial_schema.sql.
5. Inspect the actual repository tree and current git state before editing. Do not assume an application already exists: the repository currently contains planning/specification artifacts and a draft SQL migration, not a verified production application.
6. Produce a concise implementation assessment: what exists, what is missing, inconsistencies found, and the first vertical slice you will implement.

## Product invariants — do not violate
- This is institutional market intelligence and decision support, not an automated investment adviser, portfolio optimizer, order router or execution system.
- Initial end-to-end source is XP's GAAC content on YouTube. Do not ingest every XP investment video. Use the GAAC relevance rules in docs/GAAC_PIPELINE.md.
- Preserve original source content and immutable analysis runs. Never silently overwrite historical analyses.
- Every material investment view, risk, opportunity, scenario and indicator-monitoring claim must be linked to source evidence.
- No fabricated quotes, participants, conviction, horizon, probability, asset-class subclass or institutional consensus.
- Missing mention is not_mentioned, not neutral and not evidence of an unchanged view.
- Distinguish institutional conviction from AI extraction confidence.
- Preserve the original expression and normalized interpretation separately.
- Distinguish facts/observations, market expectations, individual opinions, explicit committee consensus, formal decisions, recommendations and system inference.
- Human review is mandatory before any analysis enters official dashboards or reports.
- Only approved analyses may feed official intelligence. A new analysis run does not inherit an older run's approval.
- Cross-institutional consensus must not be a simple unweighted average. Display coverage and methodology.
- Never infer a subclass view from an aggregate asset-class view.
- Internal investment thesis is a separate future module, not a synonym for external institutional intelligence.
- No live market-data entitlement is assumed. Display source, observation date, publication date, frequency, lag, methodology and license/access caveats for quantitative indicators.

## Engineering principles
- Build a modular monolith with independently executed asynchronous jobs. Do not introduce microservices without an explicit architecture decision.
- Preferred stack: Next.js + TypeScript frontend; Python + FastAPI backend; PostgreSQL; SQLAlchemy + Alembic; Celery + Redis; S3-compatible object storage; provider-agnostic AI adapter. AWS is the reference deployment environment, not a hard-coded dependency.
- Keep provider credentials in environment/secret management. Never commit secrets or real client information.
- Use migrations, typed contracts, structured logging, idempotent jobs, retries with backoff and automated tests.
- Validate every AI output against the versioned JSON Schema before persistence. Store raw response and validation errors for failed outputs.
- Make timestamps timezone-aware (UTC internally); render localized dates in the UI.
- Enforce authorization in the backend, not only in frontend navigation.
- Prefer accessible, responsive UI and meaningful empty/loading/error states.
- Do not create fake market facts. Any seeded/demo data must be visibly labelled as fictional.
- Avoid premature optimization and unnecessary dependencies.

## Implementation workflow
- Work in small, reviewable vertical slices, in the sequence defined in docs/DELIVERY_BACKLOG.md.
- Before each phase, state its scope and acceptance criteria. After each phase, run tests, lint/type checks and relevant migrations; report exact commands and outcomes.
- Do not mark a task complete unless it is implemented and tested. Separate implemented, partially implemented, blocked and not started.
- Update documentation and docs/IMPLEMENTATION_STATUS.md as work progresses.
- Keep main stable. Prefer feature branches and pull requests if the environment supports them.
- Do not change product scope, role permissions, taxonomies, approval gates or data semantics without documenting the proposed change and asking the product owner.
- If existing SQL/JSON contracts conflict with these specifications, identify the mismatch and propose a backward-compatible correction before changing the canonical contract.
- Never claim a deployment, integration, test or data capture succeeded unless you actually ran it and can show evidence.

## First vertical slice
1. Application boots locally with documented environment configuration.
2. Administrator can create/activate the XP GAAC YouTube source.
3. A manual sync discovers videos from the configured channel/feed and stores metadata idempotently.
4. Relevance classification yields relevant / uncertain / irrelevant with reason and classifier version.
5. A relevant video can receive a transcript if legitimately available; unavailable captions are recorded as unavailable, never fabricated.
6. Transcript segments preserve timestamps where available.
7. An analysis run can be invoked through an AI provider adapter (mock provider allowed for tests).
8. Output is validated against the schema and persisted with evidence references.
9. Reviewer can inspect, approve, reject or request changes.
10. Only approved analysis appears in the initial dashboard/list.

Do not start by building all dashboard charts or adding many institutions. Prove this vertical slice first.

## Definition of done
A phase is done only when acceptance criteria pass; automated tests cover important paths and failure cases; migrations work on a clean database; setup instructions work on a clean environment; secrets are not committed; known limitations are documented; and implementation status/handover notes are updated.
