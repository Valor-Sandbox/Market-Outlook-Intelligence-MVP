"""Secrets never reach the logs: messages, exceptions, extras and console output.

Every secret below is a FICTIONAL test value.
"""

import io
import json
import logging

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.core.context import job_id_var, request_id_var
from app.core.logging import REDACTED, JsonFormatter, SanitizingFormatter, configure_logging, sanitize_text

API_TOKEN = "moi_FICTIONALtokenVALUE1234567890abcdef"  # noqa: S105 - fictional test value
PASSWORD = "Fict1onalPassw0rd"  # noqa: S105 - fictional test value
PROVIDER_KEY = "sk-FICTIONALproviderKEY0123456789"
BEARER = "eyJFICTIONAL.jwt.value123"

SECRETS = (API_TOKEN, PASSWORD, PROVIDER_KEY, BEARER)


def _format(record: logging.LogRecord) -> dict[str, object]:
    out: dict[str, object] = json.loads(JsonFormatter().format(record))
    return out


def _record(msg: str, *args: object, exc: BaseException | None = None) -> logging.LogRecord:
    exc_info = (type(exc), exc, exc.__traceback__) if exc else None
    return logging.LogRecord("t", logging.ERROR, __file__, 1, msg, args, exc_info)


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        (f"connect postgresql+psycopg://moi:{PASSWORD}@db:5432/moi failed", "postgresql+psycopg://moi:"),
        (f"Authorization: Bearer {BEARER}", "Authorization:"),
        (f"header authorization=Bearer {BEARER}", "authorization="),
        (f"GET /feed?channel_id=UC1&api_key={PROVIDER_KEY}&x=1", "channel_id=UC1"),
        (f"token {API_TOKEN} rejected", "rejected"),
        (f"password={PASSWORD} user=ana", "user=ana"),
        (f'{{"password": "{PASSWORD}", "user": "ana"}}', '"user": "ana"'),
        (f"secret: {PASSWORD}", "secret:"),
        (f"provider key {PROVIDER_KEY}", "provider key"),
    ],
)
def test_sanitize_text_removes_secret_and_keeps_context(text: str, kept: str) -> None:
    out = sanitize_text(text)
    assert all(s not in out for s in SECRETS), out
    assert REDACTED in out
    assert kept in out


def test_non_secrets_are_untouched() -> None:
    text = "sync source 3f2a done: discovered=15 new=1 tokens_input=120 status=success"
    assert sanitize_text(text) == text


def test_secret_in_message_and_args_is_redacted() -> None:
    out = _format(
        _record("login failed for dsn %s with token %s", f"postgres://u:{PASSWORD}@h/db", API_TOKEN)
    )
    assert all(s not in json.dumps(out) for s in SECRETS)
    assert "login failed for dsn postgres://u:" in str(out["message"])


def test_secret_in_exception_message_and_traceback_is_redacted() -> None:
    try:
        raise ConnectionError(
            f"could not connect to postgresql://moi:{PASSWORD}@db/moi using Bearer {BEARER}"
        )
    except ConnectionError as exc:
        record = _record("database unavailable", exc=exc)
    token = request_id_var.set("rid-123")
    jtoken = job_id_var.set("job-456")
    try:
        out = _format(record)
    finally:
        request_id_var.reset(token)
        job_id_var.reset(jtoken)
    dumped = json.dumps(out)
    assert all(s not in dumped for s in SECRETS)
    # Diagnostic value is preserved.
    assert out["request_id"] == "rid-123"
    assert out["job_id"] == "job-456"
    assert "ConnectionError" in str(out["exception"])
    assert "Traceback" in str(out["exception"])
    assert "could not connect to postgresql://moi:" in str(out["exception"])


def test_secrets_in_extra_values_and_nested_structures_are_redacted() -> None:
    record = _record("request")
    record.api_key = PROVIDER_KEY  # sensitive key name
    record.url = f"https://user:{PASSWORD}@example.invalid/path"  # sensitive content, neutral key
    record.details = {"headers": {"Authorization": f"Bearer {BEARER}"}, "items": [f"token={API_TOKEN}"]}
    record.tokens_input = 120  # not a secret: must stay
    out = _format(record)
    dumped = json.dumps(out)
    assert all(s not in dumped for s in SECRETS)
    assert out["api_key"] == REDACTED
    assert out["tokens_input"] == 120
    assert str(out["url"]).startswith("https://user:")


def test_console_format_is_sanitized_too() -> None:
    fmt = SanitizingFormatter("%(levelname)s %(message)s")
    try:
        raise RuntimeError(f"password={PASSWORD}")
    except RuntimeError as exc:
        record = _record("auth %s", API_TOKEN, exc=exc)
    out = fmt.format(record)
    assert all(s not in out for s in SECRETS)
    assert "RuntimeError" in out


def test_end_to_end_unhandled_error_log_has_no_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real request that crashes with a credential in the exception: the log line is clean."""
    stream = io.StringIO()
    configure_logging("INFO", "json")
    logging.getLogger().handlers[0].stream = stream  # type: ignore[attr-defined]

    from app.main import create_app

    app = create_app()
    logging.getLogger().handlers[0].stream = stream  # type: ignore[attr-defined]
    router = APIRouter()

    @router.get("/leak")
    def leak() -> None:
        raise RuntimeError(f"upstream rejected api_key={PROVIDER_KEY} for postgres://moi:{PASSWORD}@db/moi")

    app.include_router(router)
    resp = TestClient(app, raise_server_exceptions=False).get(
        "/leak?token=" + API_TOKEN, headers={"X-Request-ID": "rid-e2e", "Authorization": f"Bearer {BEARER}"}
    )
    assert resp.status_code == 500
    logs = stream.getvalue()
    assert "rid-e2e" in logs
    assert "unhandled error" in logs  # the exception (with traceback) was really logged
    assert "RuntimeError" in logs
    assert all(s not in logs for s in SECRETS), logs
    assert all(s not in resp.text for s in SECRETS)
