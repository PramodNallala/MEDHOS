"""Secure institution staff invitation lifecycle."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.institution import Institution
from app.models.membership import InstitutionMembership
from app.models.staff_invitation import StaffInvitation
from app.models.user import User


class StaffInvitationError(Exception):
    pass


class StaffInvitationNotFound(StaffInvitationError):
    pass


class StaffInvitationConflict(StaffInvitationError):
    pass


def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def can_invite_role(actor_role: str, target_role: str) -> bool:
    actor = actor_role.strip().lower()
    target = target_role.strip().lower()
    policy = {
        "chairman": {"faculty", "hod", "principal"},
        "principal": {"faculty", "hod"},
        "institution_admin": {"faculty", "hod", "principal"},
        "platform_admin": {"chairman"},
    }
    return target in policy.get(actor, set())


async def _create_invitation(
    session: AsyncSession,
    institution_id: UUID,
    actor_user_id: UUID,
    actor_role: str,
    email: str,
    role: str,
) -> tuple[StaffInvitation, str]:
    role = role.strip().lower()
    if not can_invite_role(actor_role, role):
        raise StaffInvitationConflict("Your administrator role cannot invite this staff role")
    institution = await session.scalar(select(Institution).where(
        Institution.id == institution_id, Institution.status == "active"
    ))
    if institution is None:
        raise StaffInvitationNotFound("Active institution not found")
    email = email.strip().lower()
    user = await session.scalar(select(User).where(User.email == email, User.status == "active"))
    if user is not None:
        membership = await session.scalar(select(InstitutionMembership).where(
            InstitutionMembership.institution_id == institution_id,
            InstitutionMembership.user_id == user.id,
        ))
        if membership is not None:
            raise StaffInvitationConflict("This user already has an institution membership; use the role-management workflow")
    pending = await session.scalar(select(StaffInvitation).where(
        StaffInvitation.institution_id == institution_id,
        StaffInvitation.email == email,
        StaffInvitation.role == role,
        StaffInvitation.accepted_at.is_(None),
        StaffInvitation.revoked_at.is_(None),
    ).with_for_update())
    if pending is not None:
        expires_at = pending.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at > datetime.now(timezone.utc):
            raise StaffInvitationConflict("A pending invitation already exists for this email and role")
        pending.revoked_at = datetime.now(timezone.utc)

    token = secrets.token_urlsafe(36)
    invitation = StaffInvitation(
        institution_id=institution_id,
        email=email,
        role=role,
        token_hash=hash_invitation_token(token),
        invited_by_user_id=actor_user_id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    session.add(invitation)
    await session.commit()
    await session.refresh(invitation)
    return invitation, token


async def create_staff_invitation(
    session: AsyncSession,
    institution_id: UUID,
    actor_user_id: UUID,
    actor_role: str,
    email: str,
    role: str,
) -> tuple[StaffInvitation, str]:
    return await _create_invitation(
        session, institution_id, actor_user_id, actor_role, email, role
    )


async def create_platform_chairman_invitation(
    session: AsyncSession,
    institution_id: UUID,
    actor_user_id: UUID,
    email: str,
) -> tuple[StaffInvitation, str]:
    return await _create_invitation(
        session, institution_id, actor_user_id, "platform_admin", email, "chairman"
    )


async def accept_staff_invitation(
    session: AsyncSession, token: str, user: User,
) -> tuple[UUID, str]:
    invitation = await session.scalar(select(StaffInvitation).where(
        StaffInvitation.token_hash == hash_invitation_token(token)
    ).with_for_update())
    now = datetime.now(timezone.utc)
    if invitation is None or invitation.revoked_at is not None or invitation.accepted_at is not None:
        raise StaffInvitationNotFound("Invitation is invalid, revoked, or already used")
    expires_at = invitation.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise StaffInvitationNotFound("Invitation has expired")
    if user.status != "active" or user.email.strip().lower() != invitation.email:
        raise StaffInvitationConflict("Sign in with the active MEDHOS account matching the invited email")
    institution = await session.scalar(select(Institution).where(
        Institution.id == invitation.institution_id, Institution.status == "active"
    ))
    if institution is None:
        raise StaffInvitationNotFound("The invited institution is no longer active")
    membership = await session.scalar(select(InstitutionMembership).where(
        InstitutionMembership.institution_id == invitation.institution_id,
        InstitutionMembership.user_id == user.id,
    ).with_for_update())
    if membership is not None:
        raise StaffInvitationConflict("An institution membership already exists; contact the institution administrator")
    session.add(InstitutionMembership(
        institution_id=invitation.institution_id,
        user_id=user.id,
        role=invitation.role,
        status="active",
    ))
    invitation.accepted_at = now
    await session.commit()
    return invitation.institution_id, invitation.role


async def list_staff_invitations(
    session: AsyncSession, institution_id: UUID,
) -> list[StaffInvitation]:
    return list((await session.scalars(
        select(StaffInvitation)
        .where(StaffInvitation.institution_id == institution_id)
        .order_by(StaffInvitation.created_at.desc())
    )).all())


async def revoke_staff_invitation(
    session: AsyncSession, institution_id: UUID, invitation_id: UUID,
) -> StaffInvitation:
    invitation = await session.scalar(select(StaffInvitation).where(
        StaffInvitation.id == invitation_id,
        StaffInvitation.institution_id == institution_id,
    ).with_for_update())
    if invitation is None:
        raise StaffInvitationNotFound("Invitation not found")
    if invitation.accepted_at is not None:
        raise StaffInvitationConflict("An accepted invitation cannot be revoked")
    if invitation.revoked_at is not None:
        raise StaffInvitationConflict("Invitation is already revoked")
    invitation.revoked_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(invitation)
    return invitation
