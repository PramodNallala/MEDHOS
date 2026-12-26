"""Institution-scoped timetable API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.schemas.timetable import TimetableSlotCreate, TimetableSlotRead
from app.services.timetable import (
    TimetableConflict, TimetableNotFound, cancel_timetable_slot,
    create_timetable_slot, list_timetable_slots,
)

router = APIRouter(prefix="/institutions/{institution_id}/timetable", tags=["timetable"])
MANAGEMENT_ROLES = ("institution_admin", "chairman", "principal")
READ_ROLES = (*MANAGEMENT_ROLES, "hod", "faculty")


@router.get("/slots", response_model=list[TimetableSlotRead])
async def get_timetable_slots(
    institution_id: UUID,
    academic_year_id: UUID | None = None,
    section_id: UUID | None = None,
    faculty_profile_id: UUID | None = None,
    _membership: InstitutionMembership = Depends(require_institution_role(*READ_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    return await list_timetable_slots(
        session, institution_id,
        academic_year_id=academic_year_id,
        section_id=section_id,
        faculty_profile_id=faculty_profile_id,
    )


@router.post("/slots", response_model=TimetableSlotRead, status_code=status.HTTP_201_CREATED)
async def add_timetable_slot(
    institution_id: UUID,
    payload: TimetableSlotCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_timetable_slot(
            session, institution_id,
            academic_year_id=payload.academic_year_id,
            section_id=payload.section_id,
            subject_id=payload.subject_id,
            faculty_profile_id=payload.faculty_profile_id,
            day_of_week=payload.day_of_week,
            period_number=payload.period_number,
            starts_at=payload.starts_at,
            ends_at=payload.ends_at,
            room_name=payload.room_name,
        )
    except TimetableNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TimetableConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="The timetable slot conflicts with an existing section, faculty or room allocation") from exc


@router.post("/slots/{slot_id}/cancel", response_model=TimetableSlotRead)
async def cancel_timetable_slot_route(
    institution_id: UUID,
    slot_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await cancel_timetable_slot(session, institution_id, slot_id)
    except TimetableNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
