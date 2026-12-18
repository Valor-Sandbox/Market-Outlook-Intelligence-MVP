"""The Alembic chain is the single source of truth for the database schema."""

import uuid

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.db.base import DB_SCHEMA, Base
from tests.conftest import TEST_DATABASE_URL, alembic_config, reset_schema

EXPECTED_TABLES = {
    "institutions", "sources", "source_sync_logs", "content_items", "original_assets",
    "transcripts", "content_segments", "analysis_runs", "investment_views", "evidences",
    "risks_opportunities", "scenarios", "risk_opportunity_evidences", "scenario_evidences",
    "indicator_mentions", "indicator_mention_evidences", "indicators", "indicator_observations",
    "view_series", "view_snapshots", "view_changes", "cross_institutional_comparisons",
    "comparison_views", "users", "roles", "user_roles", "reviews", "reports",
    "report_versions", "audit_events", "api_tokens",
}  # fmt: skip


def _tables(engine: Engine) -> set[str]:
    return set(inspect(engine).get_table_names(schema=DB_SCHEMA)) - {"alembic_version"}


def _drift(engine: Engine) -> list[object]:
    import app.models  # noqa: F401

    # Same connection setup as alembic/env.py: schema off the search path.
    eng = create_engine(TEST_DATABASE_URL, connect_args={"options": "-c search_path=public"})
    with eng.connect() as conn:
        ctx = MigrationContext.configure(
            conn,
            opts={
                "include_schemas": True,
                "compare_type": True,
                "compare_server_default": True,
                "include_object": lambda obj, name, type_, reflected, compare_to: (
                    type_ != "table" or obj.schema == DB_SCHEMA
                ),
                "version_table_schema": DB_SCHEMA,
            },
        )
        diff = compare_metadata(ctx, Base.metadata)
    eng.dispose()
    return [d for d in diff if not (isinstance(d, tuple) and d[0] == "remove_table")]


def test_database_is_created_from_zero_by_migrations(migrated_db: Engine) -> None:
    assert _tables(migrated_db) == EXPECTED_TABLES
    with migrated_db.connect() as conn:
        roles = conn.execute(text("SELECT name FROM moi.roles ORDER BY name")).scalars().all()
        rev = conn.execute(text("SELECT version_num FROM moi.alembic_version")).scalar_one()
    assert roles == ["administrator", "committee_member", "reviewer"]
    assert rev == "0002"


def test_orm_models_match_migrations_no_drift(migrated_db: Engine) -> None:
    assert _drift(migrated_db) == []


def test_drift_detection_actually_detects_drift(migrated_db: Engine) -> None:
    with migrated_db.begin() as conn:
        conn.execute(text("ALTER TABLE moi.institutions ADD COLUMN rogue_column TEXT"))
    try:
        diffs = _drift(migrated_db)
        assert any("rogue_column" in repr(d) for d in diffs)
    finally:
        with migrated_db.begin() as conn:
            conn.execute(text("ALTER TABLE moi.institutions DROP COLUMN rogue_column"))


def test_downgrade_to_base_and_upgrade_again(migrated_db: Engine) -> None:
    cfg = alembic_config()
    command.downgrade(cfg, "base")
    assert _tables(migrated_db) == set()
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")  # re-running at head is a no-op
    assert _tables(migrated_db) == EXPECTED_TABLES
    assert _drift(migrated_db) == []


def test_upgrade_works_on_completely_empty_database(admin_engine: Engine) -> None:
    reset_schema(admin_engine)  # schema itself absent; env.py must create it
    command.upgrade(alembic_config(), "head")
    assert _tables(admin_engine) == EXPECTED_TABLES


# --- constraint smoke tests: business invariants encoded in the schema -----------------


def _insert_institution_and_source(conn: object) -> tuple[uuid.UUID, uuid.UUID]:
    inst = conn.execute(  # type: ignore[attr-defined]
        text("INSERT INTO moi.institutions(name) VALUES (:n) RETURNING id"),
        {"n": f"FICTIONAL TEST INSTITUTION {uuid.uuid4()}"},
    ).scalar_one()
    src = conn.execute(  # type: ignore[attr-defined]
        text(
            "INSERT INTO moi.sources(institution_id,name,source_type,source_url) "
            "VALUES (:i,'fictional source','youtube','https://example.invalid/feed') RETURNING id"
        ),
        {"i": inst},
    ).scalar_one()
    return inst, src


def test_content_is_unique_per_source_and_external_id(migrated_db: Engine) -> None:
    with migrated_db.connect() as conn:
        _, src = _insert_institution_and_source(conn)
        sql = text(
            "INSERT INTO moi.content_items(source_id,external_id,canonical_url,title,content_type,content_format)"
            " VALUES (:s,'vid-1','https://example.invalid/v/1','FICTIONAL','committee_transcript','video')"
        )
        conn.execute(sql, {"s": src})
        with pytest.raises(IntegrityError):
            conn.execute(sql, {"s": src})
        conn.rollback()


@pytest.mark.parametrize(
    ("column", "bad_value"),
    [("direction", "bullish"), ("conviction", "very_high"), ("epistemic_type", "RUMOUR")],
)
def test_view_vocabularies_are_enforced(migrated_db: Engine, column: str, bad_value: str) -> None:
    values = {
        "direction": "not_available",
        "conviction": "not_available",
        "epistemic_type": "MARKET_EXPECTATION",
    }
    values[column] = bad_value
    with migrated_db.connect() as conn:
        _, src = _insert_institution_and_source(conn)
        content = conn.execute(
            text(
                "INSERT INTO moi.content_items(source_id,canonical_url,title,content_type,content_format)"
                " VALUES (:s,'https://example.invalid/v/2','FICTIONAL','other','video') RETURNING id"
            ),
            {"s": src},
        ).scalar_one()
        run = conn.execute(
            text(
                "INSERT INTO moi.analysis_runs(content_item_id,model_provider,model_name,prompt_version,status)"
                " VALUES (:c,'mock','mock-model','p0','completed') RETURNING id"
            ),
            {"c": content},
        ).scalar_one()
        prov = '{"status":"not_available","original_value":null,"normalization_method":null,"notes":null}'
        with pytest.raises(IntegrityError):
            conn.execute(
                text(
                    "INSERT INTO moi.investment_views(analysis_run_id,topic,epistemic_type,direction,conviction,"
                    "horizon,normalized_statement,direction_provenance,conviction_provenance,horizon_provenance,"
                    "extraction_confidence) VALUES (:r,'fictional topic',:e,:d,:cv,'not_available','x',"
                    "CAST(:p AS jsonb),CAST(:p AS jsonb),CAST(:p AS jsonb),0.5)"
                ),
                {"r": run, "e": values["epistemic_type"], "d": values["direction"],
                 "cv": values["conviction"], "p": prov},
            )  # fmt: skip
        conn.rollback()


def test_report_cannot_be_published_without_approval(migrated_db: Engine) -> None:
    with migrated_db.connect() as conn:
        report = conn.execute(
            text(
                "INSERT INTO moi.reports(report_type,title) VALUES ('consolidated_outlook','FICTIONAL') "
                "RETURNING id"
            )
        ).scalar_one()
        with pytest.raises(IntegrityError):
            conn.execute(
                text(
                    "INSERT INTO moi.report_versions(report_id,version_number,status,content,cutoff_at)"
                    " VALUES (:r,1,'published','{}',now())"
                ),
                {"r": report},
            )
        conn.rollback()


def test_indicator_observation_without_region_cannot_be_duplicated(migrated_db: Engine) -> None:
    with migrated_db.connect() as conn:
        ind = conn.execute(
            text("INSERT INTO moi.indicators(canonical_name) VALUES (:n) RETURNING id"),
            {"n": f"FICTIONAL INDICATOR {uuid.uuid4()}"},
        ).scalar_one()
        sql = text(
            "INSERT INTO moi.indicator_observations(indicator_id,source_name,observation_date,value)"
            " VALUES (:i,'fictional source','2026-01-31',1.0)"
        )
        conn.execute(sql, {"i": ind})
        with pytest.raises(IntegrityError):
            conn.execute(sql, {"i": ind})
        conn.rollback()
