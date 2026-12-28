"""Platform-level security event monitoring API."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.db.session import get_db_session
from app.models.platform_security_event import PlatformSecurityEvent
from app.models.user import User
from app.schemas.audit import PlatformSecurityEventResponse

router = APIRouter(prefix="/platform/security-events", tags=["platform-security"])


@router.get("", response_model=list[PlatformSecurityEventResponse])
async def list_platform_security_events(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[PlatformSecurityEventResponse]:
    """Return minimal authentication telemetry to platform administrators."""
    events = (await session.scalars(
        select(PlatformSecurityEvent)
        .order_by(PlatformSecurityEvent.created_at.desc(), PlatformSecurityEvent.id.desc())
        .limit(limit)
        .offset(offset)
    )).all()
    return [
        PlatformSecurityEventResponse(
            id=str(event.id),
            event_type=event.event_type,
            outcome=event.outcome,
            reason=event.reason,
            created_at=event.created_at,
        )
        for event in events
    ]
