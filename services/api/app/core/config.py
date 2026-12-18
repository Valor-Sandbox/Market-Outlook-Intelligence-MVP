"""Application settings, loaded from the environment (12-factor).

Secrets (API keys, passwords) must only come from the environment or a secret
manager. Nothing here has a real credential as default.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["local", "test", "staging", "production"] = "local"
    log_level: str = "INFO"
    log_format: Literal["json", "console"] = "json"

    database_url: str = Field(
        default="postgresql+psycopg://moi:moi@localhost:5432/moi",
        description="SQLAlchemy URL. Local default matches docker-compose; override everywhere else.",
    )
    db_schema: str = "moi"
    redis_url: str = "redis://localhost:6379/0"

    # Provider configuration (used from Phase 1/3 onwards). Optional on purpose:
    # CI and local development must work without live credentials.
    youtube_api_key: SecretStr | None = None
    ai_provider: Literal["mock"] | str = "mock"
    ai_api_key: SecretStr | None = None
    ai_model: str | None = None
    ai_prompt_version: str | None = None
    analysis_schema_version: str = "1.0"

    # Phase 1: discovery. "inline" runs a manual sync inside the request (local/dev/tests);
    # "celery" enqueues it on the worker.
    sync_execution_mode: Literal["inline", "celery"] = "inline"
    youtube_feed_base_url: str = "https://www.youtube.com/feeds/videos.xml"
    http_timeout_seconds: float = 15.0
    # A 'running' sync log is the per-source lease. One older than this is considered abandoned
    # (crashed worker) and is closed as failed so that a new sync can start.
    sync_lease_timeout_seconds: int = Field(default=900, ge=60)
    # Daily scheduled sync of active sources (UTC hour; 10 UTC = 07:00 in São Paulo).
    scheduled_sync_hour_utc: int = Field(default=10, ge=0, le=23)

    object_storage_endpoint: str | None = None
    object_storage_bucket: str | None = None

    analysis_schema_path: Path = REPO_ROOT / "schemas" / "analysis-output.schema.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
