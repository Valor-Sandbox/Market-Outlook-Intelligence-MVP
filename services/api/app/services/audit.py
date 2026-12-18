"""Business/security audit trail. Callers commit together with the audited change."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.context import request_id_var
from app.models.governance import AuditEvent


def record(
    db: Session,
    *,
    actor_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None,
    details: dict[str, Any] | None = None,
) -> AuditEvent:
    payload = dict(details or {})
    if (rid := request_id_var.get()) is not None:
        payload.setdefault("request_id", rid)
    event = AuditEvent(
        actor_user_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=payload,
    )
    db.add(event)
    return event
