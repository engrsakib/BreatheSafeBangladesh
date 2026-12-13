from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditEvent, User


def add_audit_event(
    db: AsyncSession,
    actor: User,
    *,
    action: str,
    resource_type: str,
    resource_id: str | int | None = None,
    details: dict | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_user_id=actor.id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        details=details,
    )
    db.add(event)
    return event
