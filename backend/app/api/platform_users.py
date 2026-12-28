"""Platform administrator account governance endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.core.config import settings
from app.db.session import get_db_session
from app.models.user import User
from app.models.platform_security_event import PlatformSecurityEvent
from app.schemas.platform_user import PlatformUserResponse, PlatformUserStatusRequest

router = APIRouter(prefix="/platform/users", tags=["platform-user-governance"])


@router.get("", response_model=list[PlatformUserResponse])
async def list_platform_users(
    search: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status", pattern="^(active|suspended)$"),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[PlatformUserResponse]:
    """List minimal global account details for platform governance."""
    statement = select(User).order_by(User.created_at.desc(), User.id.desc())
    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(
            User.email.ilike(term) | User.full_name.ilike(term)
        )
    if status_filter:
        statement = statement.where(User.status == status_filter)
    users = (await session.scalars(statement.limit(limit).offset(offset))).all()
    return [
        PlatformUserResponse(
            id=str(user.id),
            email=user.email,
            full_name=user.full_name,
            status=user.status,
            created_at=user.created_at,
        )
        for user in users
    ]


@router.patch("/{user_id}/status", response_model=PlatformUserResponse)
async def update_platform_user_status(
    user_id: UUID,
    payload: PlatformUserStatusRequest,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformUserResponse:
    """Suspend or reactivate a global account with self-lockout safeguards."""
    target = await session.scalar(select(User).where(User.id == user_id).with_for_update())
    if target is None:
        raise HTTPException(status_code=404, detail="User account not found")
    if target.id == admin.id:
        raise HTTPException(status_code=409, detail="Administrators cannot change their own account status")
    if target.email.strip().lower() in settings.platform_admin_email_set:
        raise HTTPException(status_code=409, detail="Configured platform administrator accounts are protected")
    if target.status == payload.status:
        raise HTTPException(status_code=409, detail="Account already has the requested status")
    target.status = payload.status
    session.add(PlatformSecurityEvent(
        actor_user_id=admin.id,
        target_user_id=target.id,
        event_type="account_suspended" if payload.status == "suspended" else "account_reactivated",
        outcome="success",
        reason=payload.reason,
    ))
    await session.commit()
    await session.refresh(target)
    return PlatformUserResponse(
        id=str(target.id),
        email=target.email,
        full_name=target.full_name,
        status=target.status,
        created_at=target.created_at,
    )
