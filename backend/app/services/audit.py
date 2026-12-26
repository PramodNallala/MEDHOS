"""Institution-scoped audit event writer and reader."""
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


SENSITIVE_METADATA_KEYS = {
    "password", "password_hash", "token", "access_token", "refresh_token",
    "authorization", "secret", "secret_key", "api_key",
}


def sanitize_audit_metadata(value: dict[str, Any] | None) -> dict[str, Any]:
    """Remove credential-like fields before persisting audit metadata."""
    if not value:
        return {}
    cleaned: dict[str, Any] = {}
    for key, item in value.items():
        normalized = key.lower().replace("-", "_")
        if normalized in SENSITIVE_METADATA_KEYS:
            continue
        if isinstance(item, dict):
            cleaned[key] = sanitize_audit_metadata(item)
        elif isinstance(item, list):
            cleaned[key] = [
                sanitize_audit_metadata(entry) if isinstance(entry, dict) else entry
                for entry in item
            ]
        elif isinstance(item, (str, int, float, bool)) or item is None:
            cleaned[key] = item
        else:
            cleaned[key] = str(item)
    return cleaned


async def record_audit_event(
    session: AsyncSession,
    *,
    institution_id: UUID,
    actor_user_id: UUID | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    if not action.strip() or len(action) > 100:
        raise ValueError("Audit action must contain 1–100 characters")
    if not resource_type.strip() or len(resource_type) > 100:
        raise ValueError("Resource type must contain 1–100 characters")
    event = AuditLog(
        institution_id=institution_id,
        actor_user_id=actor_user_id,
        action=action.strip(),
        resource_type=resource_type.strip(),
        resource_id=resource_id,
        event_metadata=sanitize_audit_metadata(metadata),
    )
    session.add(event)
    await session.flush()
    return event


async def list_institution_audit_events(
    session: AsyncSession, *, institution_id: UUID, limit: int = 50, offset: int = 0
) -> list[AuditLog]:
    if not 1 <= limit <= 100 or offset < 0:
        raise ValueError("Invalid pagination")
    statement = (
        select(AuditLog)
        .where(AuditLog.institution_id == institution_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list((await session.scalars(statement)).all())
