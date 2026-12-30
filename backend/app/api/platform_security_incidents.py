"""Platform administrator security incident investigation API."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.db.session import get_db_session
from app.models.platform_security_incident import PlatformSecurityIncident
from app.models.user import User
from app.schemas.platform_security_incident import (
    PlatformSecurityIncidentCreate,
    PlatformSecurityIncidentResponse,
    PlatformSecurityIncidentUpdate,
)

router = APIRouter(prefix="/platform/security-incidents", tags=["platform-security"])


def serialize_incident(item: PlatformSecurityIncident) -> PlatformSecurityIncidentResponse:
    return PlatformSecurityIncidentResponse(
        id=str(item.id), title=item.title, summary=item.summary,
        severity=item.severity, status=item.status,
        investigation_notes=item.investigation_notes, resolution=item.resolution,
        created_at=item.created_at, updated_at=item.updated_at,
    )


@router.get("", response_model=list[PlatformSecurityIncidentResponse])
async def list_incidents(
    status: str | None = Query(default=None, pattern="^(open|investigating|resolved)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[PlatformSecurityIncidentResponse]:
    query = select(PlatformSecurityIncident).order_by(
        PlatformSecurityIncident.updated_at.desc(), PlatformSecurityIncident.id.desc()
    )
    if status:
        query = query.where(PlatformSecurityIncident.status == status)
    items = (await session.scalars(query.limit(limit).offset(offset))).all()
    return [serialize_incident(item) for item in items]


@router.post("", response_model=PlatformSecurityIncidentResponse, status_code=201)
async def create_incident(
    payload: PlatformSecurityIncidentCreate,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformSecurityIncidentResponse:
    item = PlatformSecurityIncident(
        title=payload.title, summary=payload.summary, severity=payload.severity,
        status="open", created_by_user_id=admin.id, updated_by_user_id=admin.id,
    )
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return serialize_incident(item)


@router.patch("/{incident_id}", response_model=PlatformSecurityIncidentResponse)
async def update_incident(
    incident_id: str,
    payload: PlatformSecurityIncidentUpdate,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformSecurityIncidentResponse:
    from uuid import UUID
    try:
        parsed_id = UUID(incident_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Incident not found") from exc
    item = await session.scalar(
        select(PlatformSecurityIncident).where(PlatformSecurityIncident.id == parsed_id).with_for_update()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("status") == "resolved" and not (
        changes.get("resolution") or item.resolution
    ):
        raise HTTPException(status_code=422, detail="A resolution note is required before resolving an incident")
    if changes.get("status") != "resolved" and item.status == "resolved" and "status" in changes:
        if changes["status"] in {"open", "investigating"}:
            item.resolution = None
    for key, value in changes.items():
        setattr(item, key, value)
    item.updated_by_user_id = admin.id
    await session.commit()
    await session.refresh(item)
    return serialize_incident(item)
