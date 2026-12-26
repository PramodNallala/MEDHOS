"""Role-aware institution staff dashboard API."""
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.models.user import User
from app.schemas.staff_dashboard import StaffDashboardResponse
from app.services.staff_dashboard import get_staff_dashboard

router = APIRouter(prefix="/institutions/{institution_id}/staff", tags=["staff dashboard"])
STAFF_ROLES = ("faculty", "hod", "principal", "chairman", "institution_admin")


@router.get("/me/dashboard", response_model=StaffDashboardResponse)
async def read_my_staff_dashboard(
    institution_id: UUID,
    current_user: User = Depends(get_current_user),
    membership: InstitutionMembership = Depends(require_institution_role(*STAFF_ROLES)),
    session: AsyncSession = Depends(get_db_session),
) -> StaffDashboardResponse:
    """Return dashboard aggregates limited to the caller's verified institution role."""
    return await get_staff_dashboard(session, current_user, institution_id, membership)
