"""Platform security risk indicators for administrators."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.db.session import get_db_session
from app.models.platform_security_event import PlatformSecurityEvent
from app.models.user import User
from app.schemas.platform_security_risk import PlatformSecurityRiskResponse

router = APIRouter(prefix="/platform/security-risk", tags=["platform-security"])
ALERT_THRESHOLD = 5


@router.get("", response_model=PlatformSecurityRiskResponse)
async def read_platform_security_risk(
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformSecurityRiskResponse:
    """Summarize failed sign-ins in rolling windows; never return user identifiers."""
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(hours=24)
    fifteen_minutes_ago = now - timedelta(minutes=15)
    base = select(PlatformSecurityEvent).where(
        PlatformSecurityEvent.event_type == "login",
        PlatformSecurityEvent.outcome == "failure",
        PlatformSecurityEvent.created_at >= day_ago,
    )
    failed_24h = await session.scalar(
        select(func.count()).select_from(base.subquery())
    )
    failed_15m = await session.scalar(
        select(func.count()).select_from(
            base.where(PlatformSecurityEvent.created_at >= fifteen_minutes_ago).subquery()
        )
    )
    unknown_24h = await session.scalar(
        select(func.count()).select_from(
            base.where(PlatformSecurityEvent.actor_user_id.is_(None)).subquery()
        )
    )
    latest = await session.scalar(
        select(func.max(PlatformSecurityEvent.created_at)).where(
            PlatformSecurityEvent.event_type == "login",
            PlatformSecurityEvent.outcome == "failure",
            PlatformSecurityEvent.created_at >= day_ago,
        )
    )
    count_15m = int(failed_15m or 0)
    return PlatformSecurityRiskResponse(
        failed_logins_24h=int(failed_24h or 0),
        failed_logins_15m=count_15m,
        unknown_account_failures_24h=int(unknown_24h or 0),
        alert_threshold=ALERT_THRESHOLD,
        alert_active=count_15m >= ALERT_THRESHOLD,
        latest_failure_at=latest,
    )
