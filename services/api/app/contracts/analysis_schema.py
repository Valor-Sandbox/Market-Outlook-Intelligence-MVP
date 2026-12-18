"""Loader/validator for the canonical AI analysis output contract (JSON Schema 2020-12).

Phase 0 only proves the contract is technically valid and enforceable; AI output
validation and persistence are Phase 3.
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from app.core.config import get_settings


@lru_cache
def load_analysis_schema(path: Path | None = None) -> dict[str, Any]:
    schema_path = path or get_settings().analysis_schema_path
    with schema_path.open(encoding="utf-8") as fh:
        schema: dict[str, Any] = json.load(fh)
    Draft202012Validator.check_schema(schema)
    return schema


def analysis_validator() -> Draft202012Validator:
    # FormatChecker makes "uuid", "uri" and "date-time" formats enforced, not just annotations.
    return Draft202012Validator(load_analysis_schema(), format_checker=FormatChecker())


def validation_errors(payload: Any) -> list[str]:
    errors = sorted(analysis_validator().iter_errors(payload), key=lambda e: list(e.absolute_path))
    return [f"/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in errors]
