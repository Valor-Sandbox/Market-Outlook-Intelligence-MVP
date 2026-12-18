import pytest
from fastapi.testclient import TestClient

from tests.conftest import clear_caches


def test_health_is_dependency_free(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["environment"] == "test"


def test_ready_reports_database_and_redis(client: TestClient) -> None:
    resp = client.get("/api/v1/ready")
    body = resp.json()
    assert body["checks"]["database"] == {"status": "ok", "detail": "migration 0001"}
    # Redis is a hard dependency of readiness; CI provides it as a service.
    assert body["checks"]["redis"]["status"] == "ok"
    assert resp.status_code == 200
    assert body["status"] == "ok"


def test_ready_returns_503_when_database_unreachable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://nobody:wrong@127.0.0.1:1/none")
    clear_caches()
    resp = client.get("/api/v1/ready")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "error"
    assert body["checks"]["database"]["status"] == "error"
    # Credentials / connection strings never leak in the response.
    assert "wrong" not in resp.text


def test_openapi_is_versioned(client: TestClient) -> None:
    resp = client.get("/api/v1/openapi.json")
    assert resp.status_code == 200
    assert "/api/v1/health" in resp.json()["paths"]
