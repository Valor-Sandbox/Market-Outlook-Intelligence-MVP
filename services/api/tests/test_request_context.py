import json
import logging
import uuid

from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.core.context import request_id_var
from app.core.logging import JsonFormatter
from app.main import create_app


def _app_with_failing_route() -> TestClient:
    app = create_app()
    router = APIRouter()

    @router.get("/boom")
    def boom() -> None:
        raise RuntimeError("secret internal detail")

    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False)


def test_request_id_generated_when_absent(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    uuid.UUID(resp.headers["X-Request-ID"])  # raises if not a UUID


def test_safe_inbound_request_id_is_propagated(client: TestClient) -> None:
    resp = client.get("/api/v1/health", headers={"X-Request-ID": "corr-42.abc_DEF"})
    assert resp.headers["X-Request-ID"] == "corr-42.abc_DEF"


def test_unsafe_inbound_request_id_is_replaced(client: TestClient) -> None:
    resp = client.get("/api/v1/health", headers={"X-Request-ID": "bad id\r\ninjected"})
    assert resp.headers["X-Request-ID"] != "bad id\r\ninjected"
    uuid.UUID(resp.headers["X-Request-ID"])


def test_not_found_uses_stable_error_format(client: TestClient) -> None:
    resp = client.get("/api/v1/does-not-exist", headers={"X-Request-ID": "rid-1"})
    assert resp.status_code == 404
    assert resp.json() == {"error": {"code": "not_found", "message": "Not Found", "request_id": "rid-1"}}


def test_unhandled_error_hides_internals_and_keeps_request_id() -> None:
    c = _app_with_failing_route()
    resp = c.get("/boom", headers={"X-Request-ID": "rid-500"})
    assert resp.status_code == 500
    assert resp.headers["X-Request-ID"] == "rid-500"
    assert resp.json()["error"] == {
        "code": "internal_error",
        "message": "Internal server error",
        "request_id": "rid-500",
    }
    assert "secret internal detail" not in resp.text
    assert "Traceback" not in resp.text


def test_json_log_includes_request_id_and_redacts_secrets() -> None:
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "hello", (), None)
    record.api_key = "sk-should-not-appear-FICTIONAL"
    record.Authorization = "Bearer xyz"
    record.items_new = 3
    token = request_id_var.set("rid-log")
    try:
        out = json.loads(JsonFormatter().format(record))
    finally:
        request_id_var.reset(token)
    assert out["request_id"] == "rid-log"
    assert out["message"] == "hello"
    assert out["api_key"] == "[REDACTED]"
    assert out["Authorization"] == "[REDACTED]"
    assert out["items_new"] == 3
    assert "sk-should-not-appear-FICTIONAL" not in json.dumps(out)
