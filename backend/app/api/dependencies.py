"""Authentication and authorization dependencies."""
from collections.abc import Callable
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.models.institution import Institution
from app.models.user import User
from app.models.platform_security_event import PlatformSecurityEvent

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized
    try:
        user_id: UUID = decode_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized
    user = await session.scalar(select(User).where(User.id == user_id))
    if user is None or user.status != "active":
        raise unauthorized
    return user


async def require_platform_admin(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """Restrict platform-level actions to an explicitly configured email allowlist."""
    allowed_emails = settings.platform_admin_email_set
    if not allowed_emails or current_user.email.strip().lower() not in allowed_emails:
        session.add(PlatformSecurityEvent(
            actor_user_id=current_user.id,
            event_type="access_denied",
            outcome="failure",
            reason="Platform administrator permission required",
        ))
        await session.commit()
        raise HTTPException(status_code=403, detail="Platform administrator access required")
    return current_user


def require_institution_role(*allowed_roles: str) -> Callable:
    """Require an active membership and one of the normalized institution roles."""
    normalized_roles = {role.strip().lower() for role in allowed_roles if role.strip()}
    if not normalized_roles:
        raise ValueError("At least one institution role must be provided")

    async def dependency(
        institution_id: UUID,
        current_user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db_session),
    ) -> InstitutionMembership:
        membership = await session.scalar(
            select(InstitutionMembership)
            .join(Institution, Institution.id == InstitutionMembership.institution_id)
            .where(
                InstitutionMembership.institution_id == institution_id,
                InstitutionMembership.user_id == current_user.id,
                InstitutionMembership.status == "active",
                Institution.status == "active",
            )
        )
        if membership is None or membership.role.strip().lower() not in normalized_roles:
            session.add(PlatformSecurityEvent(
                actor_user_id=current_user.id,
                event_type="access_denied",
                outcome="failure",
                reason="Institution role permission required",
            ))
            await session.commit()
            raise HTTPException(status_code=403, detail="Insufficient institution permissions")
        return membership
    return dependency
