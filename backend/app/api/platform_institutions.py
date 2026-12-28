"""Platform-wide institution lifecycle governance."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.db.session import get_db_session
from app.models.institution import Institution
from app.models.membership import InstitutionMembership
from app.models.user import User
from app.schemas.platform_institution import (
    PlatformInstitutionResponse,
    PlatformInstitutionStatusRequest,
)
from app.services.audit import record_audit_event

router = APIRouter(prefix="/platform/institutions", tags=["platform-institution-governance"])


@router.get("", response_model=list[PlatformInstitutionResponse])
async def list_platform_institutions(
    search: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(
        default=None, alias="status",
        pattern="^(active|pending_review|rejected|suspended)$",
    ),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[PlatformInstitutionResponse]:
    """List institution directory and active membership totals without student data."""
    membership_counts = (
        select(
            InstitutionMembership.institution_id.label("institution_id"),
            func.count(InstitutionMembership.id).label("active_memberships"),
        )
        .where(InstitutionMembership.status == "active")
        .group_by(InstitutionMembership.institution_id)
        .subquery()
    )
    statement = (
        select(Institution, func.coalesce(membership_counts.c.active_memberships, 0))
        .outerjoin(
            membership_counts,
            membership_counts.c.institution_id == Institution.id,
        )
        .order_by(Institution.created_at.desc(), Institution.id.desc())
    )
    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(
            Institution.name.ilike(term)
            | Institution.slug.ilike(term)
            | Institution.city.ilike(term)
        )
    if status_filter:
        statement = statement.where(Institution.status == status_filter)
    rows = (await session.execute(statement.limit(limit).offset(offset))).all()
    return [
        PlatformInstitutionResponse(
            id=str(institution.id),
            name=institution.name,
            slug=institution.slug,
            status=institution.status,
            city=institution.city,
            state=institution.state,
            country=institution.country,
            created_at=institution.created_at,
            active_memberships=int(active_memberships or 0),
        )
        for institution, active_memberships in rows
    ]


@router.patch("/{institution_id}/status", response_model=PlatformInstitutionResponse)
async def update_platform_institution_status(
    institution_id: UUID,
    payload: PlatformInstitutionStatusRequest,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformInstitutionResponse:
    """Suspend or reactivate an approved institution, preserving its memberships."""
    institution = await session.scalar(
        select(Institution).where(Institution.id == institution_id).with_for_update()
    )
    if institution is None:
        raise HTTPException(status_code=404, detail="Institution not found")
    if institution.status not in {"active", "suspended"}:
        raise HTTPException(
            status_code=409,
            detail="Only approved active or suspended institutions can change lifecycle status",
        )
    if institution.status == payload.status:
        raise HTTPException(status_code=409, detail="Institution already has the requested status")

    previous_status = institution.status
    institution.status = payload.status
    await record_audit_event(
        session,
        institution_id=institution.id,
        actor_user_id=admin.id,
        action="institution.suspended" if payload.status == "suspended" else "institution.reactivated",
        resource_type="institution",
        resource_id=str(institution.id),
        metadata={"reason": payload.reason, "previous_status": previous_status},
    )
    await session.commit()
    await session.refresh(institution)
    active_memberships = await session.scalar(
        select(func.count(InstitutionMembership.id)).where(
            InstitutionMembership.institution_id == institution.id,
            InstitutionMembership.status == "active",
        )
    )
    return PlatformInstitutionResponse(
        id=str(institution.id),
        name=institution.name,
        slug=institution.slug,
        status=institution.status,
        city=institution.city,
        state=institution.state,
        country=institution.country,
        created_at=institution.created_at,
        active_memberships=int(active_memberships or 0),
    )
