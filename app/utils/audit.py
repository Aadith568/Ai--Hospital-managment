from flask import request
from flask_login import current_user

from extensions import db
from app.models import AuditLog


def log_audit(action: str, entity: str, entity_id: int | None = None, details: str | None = None) -> None:
    """Record an auditable user action in the audit_logs table."""
    user_id = current_user.id if getattr(current_user, "is_authenticated", False) else None
    ip_address = request.remote_addr if request else None
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity=entity,
        entity_id=entity_id,
        ip_address=ip_address,
        details=details,
    )
    db.session.add(entry)
