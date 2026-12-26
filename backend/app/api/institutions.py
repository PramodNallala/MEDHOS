"""Institution registration, discovery and platform review endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_platform_admin
from app.db.session import get_db_session
from app.models.user import User
from app.models.institution import Institution
from app.models.membership import InstitutionMembership
from app.schemas.institution import (
    InstitutionDirectoryItem,
    InstitutionDirectoryResponse,
    InstitutionRegistrationRequest,
    InstitutionRegistrationResponse,
    InstitutionReviewRequest,
    InstitutionReviewResponse,
    PlatformOverviewResponse,
)
from app.services.institutions import (
    discover_active_institutions,
    list_pending_institutions,
    register_institution,
    review_institution,
)

router = APIRouter(prefix="/institutions", tags=["institutions"])


@router.get("", response_model=InstitutionDirectoryResponse)
async def list_institutions(
    search: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> InstitutionDirectoryResponse:
    institutions = await discover_active_institutions(
        session, search=search, limit=limit, offset=offset
    )
    return InstitutionDirectoryResponse(
        items=[
            InstitutionDirectoryItem(
                id=str(item.id), name=item.name, slug=item.slug, city=item.city,
                state=item.state, country=item.country, logo_url=item.logo_url,
            )
            for item in institutions
        ],
        limit=limit,
        offset=offset,
    )


@router.post(
    "/register",
    response_model=InstitutionRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: InstitutionRegistrationRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> InstitutionRegistrationResponse:
    try:
        institution, membership = await register_institution(
            session, owner=current_user, name=payload.name, slug=payload.slug,
            city=payload.city, state=payload.state, country=payload.country,
            website=str(payload.website) if payload.website else None,
            contact_email=str(payload.contact_email) if payload.contact_email else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=409, detail="This institution URL is already registered"
        ) from exc

    return InstitutionRegistrationResponse(
        id=str(institution.id), name=institution.name, slug=institution.slug,
        status=institution.status, membership_status=membership.status,
        message="Registration submitted. MEDHOS platform review is required before activation.",
    )


@router.get("/pending-review", response_model=list[InstitutionDirectoryItem])
async def pending_review_queue(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _reviewer: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[InstitutionDirectoryItem]:
    institutions = await list_pending_institutions(session, limit=limit, offset=offset)
    return [
        InstitutionDirectoryItem(
            id=str(item.id), name=item.name, slug=item.slug, city=item.city,
            state=item.state, country=item.country, logo_url=item.logo_url,
        )
        for item in institutions
    ]


@router.post(
    "/{institution_id}/review",
    response_model=InstitutionReviewResponse,
)
async def review(
    institution_id: UUID,
    payload: InstitutionReviewRequest,
    reviewer: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> InstitutionReviewResponse:
    try:
        institution, membership = await review_institution(
            session,
            institution_id=institution_id,
            reviewer=reviewer,
            decision=payload.decision,
            reason=payload.reason,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return InstitutionReviewResponse(
        id=str(institution.id),
        name=institution.name,
        status=institution.status,
        owner_membership_status=membership.status,
        message=(
            "Institution approved. Its initial administrator membership is now active."
            if payload.decision == "approve"
            else "Institution registration rejected. Its pending administrator membership was rejected."
        ),
    )



@router.get("/platform-overview", response_model=PlatformOverviewResponse)
async def platform_overview(
    _reviewer: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformOverviewResponse:
    """Return global platform counts; never expose institution-level private records."""
    institution_counts = (await session.execute(
        select(
            func.count(Institution.id).label("institutions_total"),
            func.count(case((Institution.status == "active", Institution.id))).label("institutions_active"),
            func.count(case((Institution.status == "pending_review", Institution.id))).label("institutions_pending"),
            func.count(case((Institution.status == "rejected", Institution.id))).label("institutions_rejected"),
        )
    )).one()
    user_counts = (await session.execute(
        select(
            func.count(User.id).label("users_total"),
            func.count(case((User.status == "active", User.id))).label("users_active"),
        )
    )).one()
    membership_counts = (await session.execute(
        select(func.count(InstitutionMembership.id)).where(
            InstitutionMembership.status == "active"
        )
    )).scalar_one()
    return PlatformOverviewResponse(
        institutions_total=int(institution_counts.institutions_total or 0),
        institutions_active=int(institution_counts.institutions_active or 0),
        institutions_pending=int(institution_counts.institutions_pending or 0),
        institutions_rejected=int(institution_counts.institutions_rejected or 0),
        users_total=int(user_counts.users_total or 0),
        users_active=int(user_counts.users_active or 0),
        active_memberships=int(membership_counts or 0),
    )
