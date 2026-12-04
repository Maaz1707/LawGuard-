from __future__ import annotations

from sqlalchemy.orm import Session

from services.api.models import AuditEvent


def record_audit(
    db: Session, request_id: str, action: str, resource_type: str,
    actor_id: str | None = None, resource_id: str | None = None,
    outcome: str = "success", details: dict | None = None,
) -> None:
    safe_details = {key: value for key, value in (details or {}).items() if key not in {"narrative", "password", "token", "text"}}
    db.add(AuditEvent(
        actor_id=actor_id, request_id=request_id, action=action,
        resource_type=resource_type, resource_id=resource_id,
        outcome=outcome, details=safe_details,
    ))
