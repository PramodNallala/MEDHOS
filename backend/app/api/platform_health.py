"""Authenticated platform operations and service health API."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.platform_health import PlatformHealthResponse, ServiceHealthItem

router = APIRouter(prefix="/platform/health", tags=["platform-operations"])


@router.get("", response_model=PlatformHealthResponse)
async def get_platform_health(
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformHealthResponse:
    """Probe the API request path and database with a lightweight read-only query."""
    services = {
        "api": ServiceHealthItem(
            status="healthy",
            detail="The authenticated health endpoint responded successfully.",
        )
    }
    try:
        await session.execute(text("SELECT 1"))
        services["database"] = ServiceHealthItem(
            status="healthy",
            detail="Database connectivity check succeeded.",
        )
    except SQLAlchemyError:
        services["database"] = ServiceHealthItem(
            status="unavailable",
            detail="Database connectivity check failed.",
        )
    overall = (
        "healthy"
        if all(service.status == "healthy" for service in services.values())
        else "degraded"
    )
    return PlatformHealthResponse(
        status=overall,
        checked_at=datetime.now(timezone.utc),
        services=services,
    )
