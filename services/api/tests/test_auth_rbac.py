"""Backend authentication and role-based authorization (enforced server-side)."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.cli import main as cli_main
from app.core.security import hash_token
from app.models.governance import ApiToken, AuditEvent, User

Headers = Callable[..., dict[str, str]]


def test_missing_token_is_401(client: TestClient, clean_db: object) -> None:
    resp = client.get("/api/v1/me")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthorized"
    assert resp.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("value", ["Bearer moi_not-a-real-token", "Bearer something-else", "Basic abc"])
def test_invalid_tokens_are_401(client: TestClient, clean_db: object, value: str) -> None:
    assert client.get("/api/v1/me", headers={"Authorization": value}).status_code == 401


def test_me_returns_roles(client: TestClient, auth_headers: Headers) -> None:
    resp = client.get("/api/v1/me", headers=auth_headers("reviewer", "committee_member"))
    assert resp.status_code == 200
    assert resp.json()["roles"] == ["committee_member", "reviewer"]


def test_token_is_stored_hashed_only(client: TestClient, auth_headers: Headers, db_session: Session) -> None:
    headers = auth_headers("administrator")
    plaintext = headers["Authorization"].removeprefix("Bearer ")
    stored = db_session.scalars(select(ApiToken.token_hash)).all()
    assert hash_token(plaintext) in stored
    assert plaintext not in stored


def test_revoked_expired_and_inactive_are_rejected(
    client: TestClient, auth_headers: Headers, db_session: Session
) -> None:
    mutations: list[Callable[[ApiToken, User], None]] = [
        lambda t, u: setattr(t, "revoked_at", datetime.now(UTC)),
        lambda t, u: setattr(t, "expires_at", datetime.now(UTC) - timedelta(seconds=1)),
        lambda t, u: setattr(u, "is_active", False),
    ]
    for mutate in mutations:
        headers = auth_headers("administrator")
        assert client.get("/api/v1/me", headers=headers).status_code == 200
        token = db_session.scalars(
            select(ApiToken).where(ApiToken.token_hash == hash_token(headers["Authorization"][7:]))
        ).one()
        user = db_session.get(User, token.user_id)
        assert user is not None
        mutate(token, user)
        db_session.commit()
        assert client.get("/api/v1/me", headers=headers).status_code == 401


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/api/v1/institutions"),
        ("patch", "/api/v1/institutions/00000000-0000-4000-8000-000000000000"),
        ("post", "/api/v1/sources"),
        ("patch", "/api/v1/sources/00000000-0000-4000-8000-000000000000"),
        ("post", "/api/v1/sources/00000000-0000-4000-8000-000000000000/sync"),
    ],
)
@pytest.mark.parametrize("role", ["reviewer", "committee_member"])
def test_only_administrators_mutate_sources(
    client: TestClient, auth_headers: Headers, method: str, path: str, role: str
) -> None:
    resp = getattr(client, method)(path, headers=auth_headers(role), json={})
    assert resp.status_code == 403


@pytest.mark.parametrize("path", ["/api/v1/content-items", "/api/v1/triage", "/api/v1/sync-runs"])
def test_committee_members_cannot_see_operational_inventory(
    client: TestClient, auth_headers: Headers, path: str
) -> None:
    assert client.get(path, headers=auth_headers("committee_member")).status_code == 403
    assert client.get(path, headers=auth_headers("reviewer")).status_code == 200


def test_cli_creates_user_and_prints_token_once(
    client: TestClient, clean_db: object, db_session: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        cli_main(
            ["create-user", "--email", "Ops@Example.invalid", "--name", "Ops", "--role", "administrator"]
        )
        == 0
    )
    out = capsys.readouterr().out
    token = out.split("API token (shown once): ")[1].strip()
    resp = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.json()["email"] == "ops@example.invalid"
    actions = set(db_session.scalars(select(AuditEvent.action)).all())
    assert {"user.created", "api_token.issued"} <= actions

    assert cli_main(["revoke-token", "--email", "ops@example.invalid", "--name", "initial"]) == 0
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_roles_table_constrains_role_names(db_session: Session) -> None:
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        db_session.execute(text("INSERT INTO moi.roles(name) VALUES ('superuser')"))
    db_session.rollback()
