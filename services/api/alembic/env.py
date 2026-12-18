"""Alembic environment. Alembic is the single canonical migration chain."""

from logging.config import fileConfig

from sqlalchemy import create_engine, pool, text

import app.models  # noqa: F401  (register every table on Base.metadata)
from alembic import context
from app.core.config import get_settings
from app.db.base import DB_SCHEMA, Base

config = context.config
if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _url() -> str:
    return config.attributes.get("database_url") or get_settings().database_url


def _include_object(obj, name, type_, reflected, compare_to):  # type: ignore[no-untyped-def]
    # Only manage objects in our schema.
    if type_ == "table":
        return getattr(obj, "schema", None) == DB_SCHEMA
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        version_table_schema=DB_SCHEMA,
        include_schemas=True,
        include_object=_include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # Keep our schema OFF the search path (set at connect time, before the dialect caches
    # the default schema) so reflection reports schema-qualified tables and FK targets.
    # Otherwise a role named like the schema would get it via "$user" and break drift checks.
    engine = create_engine(_url(), poolclass=pool.NullPool, connect_args={"options": "-c search_path=public"})
    with engine.connect() as connection:
        connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {DB_SCHEMA}"))
        connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=DB_SCHEMA,
            include_schemas=True,
            include_object=_include_object,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
