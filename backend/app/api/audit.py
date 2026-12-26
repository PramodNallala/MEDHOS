"""Institution-scoped audit trail API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.services.audit import list_institution_audit_events
from app.schemas.audit import AuditEventResponse

router = APIRouter(prefix="/institutions/{institution_id}/audit-logs", tags=["audit"])


@router.get("", response_model=list[AuditEventResponse])
async def get_audit_events(
    institution_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    membership: InstitutionMembership = Depends(
        require_institution_role("chairman", "principal", "auditor")
    ),
    session: AsyncSession = Depends(get_db_session),
) -> list[AuditEventResponse]:
    if membership.institution_id != institution_id:
        raise HTTPException(status_code=403, detail="Institution access denied")
    events = await list_institution_audit_events(
        session, institution_id=institution_id, limit=limit, offset=offset
    )
    return [
        AuditEventResponse(
            id=str(event.id),
            institution_id=str(event.institution_id),
            actor_user_id=str(event.actor_user_id) if event.actor_user_id else None,
            action=event.action,
            resource_type=event.resource_type,
            resource_id=event.resource_id,
            event_metadata=event.event_metadata,
            created_at=event.created_at,
        )
        for event in events
    ]
