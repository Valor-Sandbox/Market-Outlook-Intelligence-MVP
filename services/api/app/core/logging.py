"""Structured JSON logging with request/job correlation IDs and secret sanitisation.

Secrets must never reach the logs. Two layers protect them:

1. Key-based: values of ``extra`` fields whose *name* looks sensitive
   (authorization, api_key, password, token, secret, cookie, credential, dsn) are replaced.
2. Content-based: the formatted message, exception text/traceback and every string
   value (also nested in dicts/lists) are scanned for credential-shaped substrings —
   bearer tokens, our ``moi_`` API tokens, ``sk-`` style keys, ``user:password@`` in
   URLs/DSNs and ``key=value`` / ``key: value`` pairs for sensitive keys — and only the
   secret part is replaced, so the message stays useful for diagnosis.

Request IDs, job IDs, exception class names and stack frames are preserved.
"""

import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

from app.core.context import job_id_var, request_id_var

REDACTED = "[REDACTED]"

_SENSITIVE_KEY_RE = re.compile(
    r"(authorization|api[_-]?key|passw(or)?d|pwd|secret|(^|[_-])token($|[_-])|^token$|cookie|credential|dsn)",
    re.IGNORECASE,
)
_SENSITIVE_WORDS = (
    r"password|passwd|pwd|secret|client[_-]?secret|token|access[_-]?token|refresh[_-]?token|"
    r"id[_-]?token|api[_-]?key|apikey|x-api-key|authorization|auth|cookie|session"
)
# Ordered: most specific first.
_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    # Authorization headers / bearer & basic credentials.
    (re.compile(r"(?i)\b(bearer|basic)(\s+)[A-Za-z0-9._~+/=-]{6,}"), rf"\1\2{REDACTED}"),
    # Our own API tokens and common provider key shapes, wherever they appear.
    (re.compile(r"\bmoi_[A-Za-z0-9_-]{16,}"), REDACTED),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), REDACTED),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"), REDACTED),
    # user:password@host in URLs and DSNs (keeps scheme, user and host).
    (re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://[^\s:/@]+):([^\s@/]+)@"), rf"\1:{REDACTED}@"),
    # key=value, key: value, "key": "value" for sensitive keys (query strings, headers, JSON, repr).
    (
        re.compile(
            rf"(?i)([\"']?\b(?:{_SENSITIVE_WORDS})\b[\"']?\s*[=:]\s*)([\"']?)(?!\[REDACTED\])[^\s\"'&,;)}}\]]+",
        ),
        rf"\1\2{REDACTED}",
    ),
)
_RESERVED = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime"}


def sanitize_text(text: str) -> str:
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def sanitize_value(key: str, value: Any) -> Any:
    if _SENSITIVE_KEY_RE.search(key):
        return REDACTED
    return _sanitize_any(value)


def _sanitize_any(value: Any) -> Any:
    if isinstance(value, str):
        return sanitize_text(value)
    if isinstance(value, dict):
        return {k: sanitize_value(str(k), v) for k, v in value.items()}
    if isinstance(value, list | tuple | set):
        return [_sanitize_any(v) for v in value]
    if isinstance(value, bool | int | float) or value is None:
        return value
    return sanitize_text(str(value))


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        try:
            message = record.getMessage()
        except Exception:  # malformed %-args must not crash logging
            message = str(record.msg)
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": sanitize_text(message),
        }
        if (rid := request_id_var.get()) is not None:
            payload["request_id"] = rid
        if (jid := job_id_var.get()) is not None:
            payload["job_id"] = jid
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = sanitize_value(key, value)
        if record.exc_info:
            payload["exception"] = sanitize_text(self.formatException(record.exc_info))
        elif record.exc_text:
            payload["exception"] = sanitize_text(record.exc_text)
        if record.stack_info:
            payload["stack"] = sanitize_text(self.formatStack(record.stack_info))
        return json.dumps(payload, default=str, ensure_ascii=False)


class SanitizingFormatter(logging.Formatter):
    """Human-readable formatter for LOG_FORMAT=console, with the same sanitisation."""

    def format(self, record: logging.LogRecord) -> str:
        return sanitize_text(super().format(record))


def configure_logging(level: str = "INFO", fmt: str = "json") -> None:
    handler = logging.StreamHandler(sys.stdout)
    if fmt == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(SanitizingFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
    # uvicorn installs its own handlers; route them through ours.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers = []
        lg.propagate = True
