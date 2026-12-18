"""Configuration hygiene: no secrets in defaults or in the committed example file."""

import re
from pathlib import Path

from app.core.config import REPO_ROOT, Settings

SECRET_KEYS = ("YOUTUBE_API_KEY", "AI_API_KEY")


def test_provider_credentials_default_to_none() -> None:
    s = Settings(_env_file=None)
    assert s.youtube_api_key is None
    assert s.ai_api_key is None
    assert s.ai_provider == "mock"


def test_secrets_are_not_echoed_in_repr() -> None:
    s = Settings(_env_file=None, youtube_api_key="real-looking-key-123")
    assert "real-looking-key-123" not in repr(s)


def test_env_example_has_placeholders_only() -> None:
    example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    for key in SECRET_KEYS:
        match = re.search(rf"^{key}=(.*)$", example, flags=re.MULTILINE)
        assert match is not None, f"{key} must be documented in .env.example"
        assert match.group(1).strip() == "", f"{key} must be empty in .env.example"


def test_dotenv_is_git_ignored() -> None:
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in gitignore


def test_schema_path_points_to_repository_contract() -> None:
    assert Settings(_env_file=None).analysis_schema_path == Path(
        REPO_ROOT / "schemas" / "analysis-output.schema.json"
    )


def test_compose_publishes_ports_on_loopback_only() -> None:
    compose = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    mappings = re.findall(r"ports:\s*\[([^\]]*)\]", compose)
    mappings += re.findall(r"^\s*-\s*[\"']?(\d[^\s\"']*:\d+)", compose, flags=re.MULTILINE)
    assert mappings, "expected published ports in docker-compose.yml"
    for group in mappings:
        for mapping in re.findall(r"[\"']([^\"']+)[\"']", group) or [group]:
            assert mapping.startswith("127.0.0.1:"), f"port mapping {mapping!r} must bind to 127.0.0.1"
