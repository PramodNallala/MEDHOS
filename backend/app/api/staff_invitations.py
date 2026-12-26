"""Institution-scoped staff invitation endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_institution_role, require_platform_admin
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.models.user import User
from app.schemas.staff_invitation import (
    StaffInvitationAccept, StaffInvitationAccepted, StaffInvitationCreate,
    StaffInvitationCreated, StaffInvitationRead,
)
from app.services.staff_invitations import (
    StaffInvitationConflict, StaffInvitationNotFound, accept_staff_invitation,
    create_staff_invitation, list_staff_invitations, revoke_staff_invitation,
)

router = APIRouter(tags=["staff-invitations"])


@router.post(
    "/institutions/{institution_id}/staff-invitations",
    response_model=StaffInvitationCreated,
    status_code=status.HTTP_201_CREATED,
)
async def create_invitation(
    institution_id: UUID,
    payload: StaffInvitationCreate,
    membership: InstitutionMembership = Depends(
        require_institution_role("institution_admin", "chairman", "principal")
    ),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        invitation, token = await create_staff_invitation(
            session, institution_id, membership.user_id, membership.role,
            str(payload.email), payload.role,
        )
    except StaffInvitationNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except StaffInvitationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return StaffInvitationCreated.model_validate({
        **{name: getattr(invitation, name) for name in (
            "id", "institution_id", "email", "role", "expires_at", "accepted_at", "revoked_at"
        )},
        "invitation_token": token,
        "delivery_status": "manual_delivery_required",
    })


@router.get(
    "/institutions/{institution_id}/staff-invitations",
    response_model=list[StaffInvitationRead],
)
async def get_invitations(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(
        require_institution_role("institution_admin", "chairman", "principal")
    ),
    session: AsyncSession = Depends(get_db_session),
):
    return await list_staff_invitations(session, institution_id)


@router.post(
    "/institutions/{institution_id}/staff-invitations/{invitation_id}/revoke",
    response_model=StaffInvitationRead,
)
async def revoke_invitation(
    institution_id: UUID,
    invitation_id: UUID,
    _membership: InstitutionMembership = Depends(
        require_institution_role("institution_admin", "chairman", "principal")
    ),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await revoke_staff_invitation(session, institution_id, invitation_id)
    except StaffInvitationNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except StaffInvitationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post(
    "/staff-invitations/accept",
    response_model=StaffInvitationAccepted,
)
async def accept_invitation(
    payload: StaffInvitationAccept,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        institution_id, role = await accept_staff_invitation(session, payload.token, user)
    except StaffInvitationNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except StaffInvitationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return StaffInvitationAccepted(
        institution_id=institution_id, role=role, membership_status="active"
    )


@router.post(
    "/platform/institutions/{institution_id}/chairman-invitations",
    response_model=StaffInvitationCreated,
    status_code=status.HTTP_201_CREATED,
)
async def create_chairman_invitation(
    institution_id: UUID,
    payload: StaffInvitationCreate,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
):
    if payload.role != "principal":
        raise HTTPException(status_code=422, detail="Use the institution staff invitation route for faculty, HOD or principal roles")
    try:
        invitation, token = await create_staff_invitation(
            session, institution_id, admin.id, "chairman", str(payload.email), "principal"
        )
    except StaffInvitationNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except StaffInvitationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return StaffInvitationCreated.model_validate({
        **{name: getattr(invitation, name) for name in (
            "id", "institution_id", "email", "role", "expires_at", "accepted_at", "revoked_at"
        )},
        "invitation_token": token,
    })
