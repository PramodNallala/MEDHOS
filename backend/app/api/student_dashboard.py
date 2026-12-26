"""Authenticated student self-service academic dashboard."""
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.student_dashboard import StudentDashboardResponse
from app.services.student_dashboard import get_student_dashboard

router = APIRouter(prefix="/students", tags=["student dashboard"])


@router.get("/me/dashboard", response_model=StudentDashboardResponse)
async def read_my_dashboard(
    institution_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> StudentDashboardResponse:
    """Return only the signed-in user's active enrollment data for one institution."""
    return await get_student_dashboard(session, current_user, institution_id)
