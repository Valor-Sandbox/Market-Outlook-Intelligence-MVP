"""Test configuration.

Integration tests run against a real PostgreSQL database (TEST_DATABASE_URL). The
test database's ``moi`` schema is dropped and rebuilt from the Alembic chain, so
never point TEST_DATABASE_URL at a database whose data you care about.
"""

import os
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text

TEST_DATABASE_URL = os.environ.setdefault(
    "TEST_DATABASE_URL", "postgresql+psycopg://moi:moi@localhost:5432/moi_test"
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["APP_ENV"] = "test"
os.environ.setdefault("LOG_FORMAT", "json")

from alembic.config import Config  # noqa: E402

from alembic import command  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db.session import get_engine, get_sessionmaker  # noqa: E402

API_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def alembic_config() -> Config:
    cfg = Config(os.path.join(API_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(API_DIR, "alembic"))
    cfg.attributes["database_url"] = TEST_DATABASE_URL
    cfg.attributes["configure_logger"] = False
    return cfg


def reset_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS moi CASCADE"))


def clear_caches() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()


@pytest.fixture(scope="session")
def admin_engine() -> Iterator[Engine]:
    engine = create_engine(TEST_DATABASE_URL)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def migrated_db(admin_engine: Engine) -> Engine:
    """A database built from zero using only the Alembic migration chain."""
    reset_schema(admin_engine)
    command.upgrade(alembic_config(), "head")
    return admin_engine


@pytest.fixture
def client(migrated_db: Engine) -> Iterator[object]:
    from fastapi.testclient import TestClient

    from app.main import create_app

    clear_caches()
    with TestClient(create_app(), raise_server_exceptions=False) as c:
        yield c
    clear_caches()
