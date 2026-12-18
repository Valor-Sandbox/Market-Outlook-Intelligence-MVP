# database/

`migrations/001_initial_schema.sql` is the **original draft** and is kept for historical reference only.
**Do not apply it.** The canonical schema is the Alembic chain in `services/api/alembic/versions/`
(baseline `0001`), which reproduces this draft with technical corrections documented in
`docs/PHASE0_ASSESSMENT.md` and `docs/adr/0001-repository-layout-and-migrations.md`.

The draft was executed once against an empty PostgreSQL 16 database during the Phase 0 audit: it applies
cleanly (30 tables) but is not re-runnable and must not coexist with Alembic.
