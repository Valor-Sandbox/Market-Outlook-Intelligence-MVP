# ADR 0001 — Repository layout and canonical migration chain

**Status:** accepted (engineering decision, within documented architecture) · **Date:** 2026-12-18

## Context
The repository held only documentation, a JSON Schema draft and a hand-written SQL migration draft.
The technical plan prescribes a modular monolith (FastAPI, SQLAlchemy, Alembic, Celery/Redis, PostgreSQL)
and a Next.js frontend, and requires a single source of truth for the database schema.

## Decision
1. **Backend-first monorepo.** Python code lives in `services/api/`. The Next.js app will be added as
   `apps/web/` in Phase 5; no empty frontend scaffold is created before then.
2. **Alembic is the only migration chain.** `alembic/versions/0001_baseline_schema.py` reproduces the
   draft's 30 tables with technical-only corrections (naming convention, NULLS NOT DISTINCT on indicator
   observations, FK lookup indexes, no pgcrypto). `database/migrations/001_initial_schema.sql` is kept as a
   historical reference and **must not be applied**.
3. **Dedicated `moi` schema**, referenced explicitly by every model. Alembic connects with
   `search_path=public` so reflection is always schema-qualified (prevents false drift when the DB role is
   also named `moi`).
4. **Drift is a test.** `alembic check` runs in CI and a pytest compares ORM metadata to the migrated
   database and proves drift detection works.
5. **uv + lockfile** for reproducible Python environments (local, Docker, CI).
6. Controlled vocabularies are VARCHAR + CHECK (as in the draft), sourced from `app/models/enums.py`.

## Consequences
- Semantic changes to the data model go through new Alembic revisions after product-owner approval
  (see docs/PHASE0_ASSESSMENT.md §2.3).
- Tests require a real PostgreSQL (`TEST_DATABASE_URL`); its `moi` schema is dropped on every run.
