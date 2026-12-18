# Implementation Status

**Last updated:** 2026-12-18
**Current phase:** Phase 0 — CI green on PR #1, review blockers addressed, awaiting re-review. Phase 1 — implemented on a stacked branch/PR (#2), product-owner decisions recorded, awaiting independent review.
**Details and evidence:** [PHASE0_ASSESSMENT.md](PHASE0_ASSESSMENT.md)

## Implemented and verified (Phase 0)
- [x] Repository audit and implementation assessment.
- [x] Monorepo layout decision recorded (ADR 0001): backend in `services/api/`, web app in `apps/web/` from Phase 5.
- [x] Python project (uv + lockfile), FastAPI, SQLAlchemy 2, Alembic, pytest.
- [x] Docker Compose: PostgreSQL 16, Redis 7, one-shot migration, API, Celery worker — started and verified (API healthy, worker executed a task).
- [x] `.env.example` with placeholders only; `.env` git-ignored (tested).
- [x] Lint/format (ruff), strict type checking (mypy).
- [x] Structured JSON logging with request IDs (`X-Request-ID`) and job IDs.
- [x] Secret sanitisation of log messages, exception text/tracebacks, extras (also nested) and console format; tests prove fictional tokens/passwords/keys never appear (review blocker 2).
- [x] Docker Compose publishes PostgreSQL, Redis and API on 127.0.0.1 only (review blocker 1; verified: reachable on loopback, not on the container's network address; test guards the compose file).
- [x] Stable error format without stack traces (tested).
- [x] `/api/v1/health` (liveness) and `/api/v1/ready` (PostgreSQL migrated + Redis), 503 when unready.
- [x] Draft SQL executed on clean PostgreSQL 16 (applies; 30 tables) and reconciled into Alembic baseline `0001`.
- [x] ORM models for all 30 tables; `alembic check` reports no drift; drift detection tested.
- [x] Migrations: from empty database, downgrade to base and re-upgrade (tested).
- [x] JSON Schema validated as Draft 2020-12; format checking enforced; positive/negative fixtures (fictional).
- [x] Command sequence of `.github/workflows/ci.yml` run locally: format, lint, mypy, migrate, drift, 64 tests pass; GitHub Actions green on PR #1.

## Review of PR #1 (2026-12-18)
- [x] Blocker 1 — loopback-only port bindings.
- [x] Blocker 2 — log message/exception sanitisation with tests.
- [x] PR #1 merged into main by the product owner.

## Phase 1 — source registry and GAAC discovery (branch `claude/phase1-source-registry`, under review)
Details: [PHASE1_NOTES.md](PHASE1_NOTES.md), [channel investigation](sources/XP_GAAC_CHANNEL_INVESTIGATION.md).
- [x] Migration `0002`: approved P1 (classification reason/signals/version/date), P2 (updated/skipped/failed counters), P3 (immutable first capture, last_seen_at, unique canonical URL per source); `api_tokens`.
- [x] Institution/Source API; create/edit/activate/deactivate restricted to administrators in the backend and audited.
- [x] YouTube discovery through the public channel feed (no key, no cost), behind an adapter; safe XML parsing (defusedxml); transient vs permanent errors.
- [x] GAAC classifier `gaac-rules-1.1` (relevant / uncertain / irrelevant with reason, signals and version). 1.1 sends a description-only committee mention to triage (incidental-mention regression test); pending PO acknowledgement.
- [x] Idempotent ingestion preserving original metadata; per-item failure isolation; sync logs with discovered/new/updated/skipped/failed.
- [x] Manual sync endpoint (inline or Celery job), retries with backoff for transient errors, daily Celery beat schedule.
- [x] Uncertain-content triage list and human triage decision (audited, machine classification preserved in audit).
- [x] Sync counters account for every feed entry, including entries with no `yt:videoId` element (discovered + skipped, reason "missing video id") or an invalid id ("invalid video id"); aggregate test checks discovered = new + updated + skipped + failed.
- [x] Token operational-security rules and "not ready for public exposure" documented (PHASE1_NOTES).
- [x] Feed-window operation documented: ~15 entries (~10 days), daily sync required, no automatic backfill; manual URL registration is a proposal only, not implemented.
- [x] Tests with fixtures/mocks only: 149 passing (no live YouTube access in CI).
- [x] Docker stack verified end-to-end with a locally served FICTIONAL feed (classifier 1.0; the fixture entries classify the same under 1.1): 4 discovered → 3 new (1 relevant, 1 uncertain, 1 irrelevant), 1 skipped; re-run → 0 new; triage list shows the uncertain item. This proves pipeline logic only, not a real sync.
- [ ] Live sync of the real channel — not possible from the cloud dev environment (youtube.com blocked); recorded there as a retryable `failed` sync. Real feed structure/content inspected in the product owner's browser instead.
- [x] Product owner confirmed channel ID `UCf15n72n6pV0RK6-GOi1s1Q` (D1, 2026-12-18).
- [x] Product owner approved the minimal bearer-token access control until Phase 4 (2026-12-18).

## Not started
- [ ] Phase 2 — transcripts and evidence.
- [ ] Phase 3 — AI Intelligence Engine.
- [ ] Phase 4 — authentication, RBAC and Review Center.
- [ ] Phase 5+ — UI, history, macro data, reports, hardening.

## Blocked on product-owner input (see PHASE0_ASSESSMENT §8)
- [x] D1 decided: XP channel ID `UCf15n72n6pV0RK6-GOi1s1Q` confirmed (2026-12-18).
- [x] D2 decided: public feed only, no API key, no Google Cloud project.
- [ ] Transcript approach (D3): no unofficial extraction; legitimate options to be presented in Phase 2.
- [ ] Authentication approach (D4) and AI provider (D5).
- [x] P1–P3 approved and applied in Phase 1. [ ] P4–P13 pending (later phases).

## Not yet verified / not complete (unchanged from planning)
- [ ] YouTube discovery connector tested with credentials.
- [ ] Transcript retrieval tested and rights/terms validated.
- [ ] AI provider configured and tested.
- [ ] Review workflow, dashboard, end-to-end GAAC flow.
- [ ] Deployment, backups, monitoring and security review.

## Current next action
Independent re-review of the Phase 1 PR after the review adjustments (missing videoId counters,
incidental-mention rule 1.1, token operational security, feed-window operation).
