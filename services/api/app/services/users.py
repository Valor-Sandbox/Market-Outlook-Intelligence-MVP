"""User and token administration (used by the CLI; no HTTP endpoint before Phase 4)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import generate_token, hash_token
from app.models.enums import ROLE_NAMES
from app.models.governance import ApiToken, Role, User, user_roles
from app.services import audit


def create_user(db: Session, *, email: str, display_name: str, roles: list[str]) -> User:
    unknown = set(roles) - set(ROLE_NAMES)
    if unknown:
        raise ValueError(f"Unknown roles: {sorted(unknown)}")
    if not roles:
        raise ValueError("At least one role is required")
    user = User(email=email.strip().lower(), display_name=display_name.strip())
    db.add(user)
    db.flush()
    role_ids = db.execute(select(Role.id).where(Role.name.in_(roles))).scalars().all()
    db.execute(user_roles.insert(), [{"user_id": user.id, "role_id": rid} for rid in role_ids])
    audit.record(
        db, actor_id=None, action="user.created", entity_type="user", entity_id=user.id,
        details={"roles": sorted(roles), "via": "cli"},
    )  # fmt: skip
    return user


def issue_token(db: Session, *, user: User, name: str, expires_at: datetime | None = None) -> str:
    """Create a token and return its plaintext. The plaintext is never stored."""
    plaintext = generate_token()
    token = ApiToken(user_id=user.id, name=name, token_hash=hash_token(plaintext), expires_at=expires_at)
    db.add(token)
    db.flush()
    audit.record(
        db, actor_id=None, action="api_token.issued", entity_type="api_token", entity_id=token.id,
        details={"user_id": str(user.id), "name": name, "via": "cli"},
    )  # fmt: skip
    return plaintext
