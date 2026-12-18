"""Interim bearer-token authentication and backend role-based authorization.

Tokens are random, shown once, and stored only as SHA-256 hashes. This mechanism is a
placeholder for the Phase 4 identity decision (SSO/OIDC or local login, decision D4);
the authorization dependencies (`require_roles`) are designed to survive that change.
"""

import hashlib
import secrets
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.governance import ApiToken, Role, User, user_roles

TOKEN_PREFIX = "moi_"  # noqa: S105 - a public prefix, not a secret
_bearer = HTTPBearer(auto_error=False)


def generate_token() -> str:
    return TOKEN_PREFIX + secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    email: str
    display_name: str
    roles: frozenset[str] = field(default_factory=frozenset)

    def has_any(self, *roles: str) -> bool:
        return bool(self.roles.intersection(roles))


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> CurrentUser:
    if credentials is None or not credentials.credentials.startswith(TOKEN_PREFIX):
        raise _unauthorized()
    now = datetime.now(UTC)
    row = db.execute(
        select(ApiToken, User)
        .join(User, User.id == ApiToken.user_id)
        .where(ApiToken.token_hash == hash_token(credentials.credentials))
    ).one_or_none()
    if row is None:
        raise _unauthorized()
    token, user = row
    if (
        token.revoked_at is not None
        or (token.expires_at is not None and token.expires_at <= now)
        or not user.is_active
    ):
        raise _unauthorized()
    roles = db.execute(
        select(Role.name)
        .join(user_roles, user_roles.c.role_id == Role.id)
        .where(user_roles.c.user_id == user.id)
    ).scalars()
    token.last_used_at = now
    db.commit()
    return CurrentUser(id=user.id, email=user.email, display_name=user.display_name, roles=frozenset(roles))


def require_roles(*allowed: str) -> Callable[[CurrentUser], CurrentUser]:
    """Dependency factory: the caller must hold at least one of ``allowed`` roles."""

    def dependency(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if not user.has_any(*allowed):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user

    return dependency


AnyUser = Annotated[CurrentUser, Depends(get_current_user)]
Administrator = Annotated[CurrentUser, Depends(require_roles("administrator"))]
ReviewerOrAdmin = Annotated[CurrentUser, Depends(require_roles("administrator", "reviewer"))]
DbSession = Annotated[Session, Depends(get_db)]
