"""Faculty attendance session and roster API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.models.user import User
from app.schemas.attendance import (
    AttendanceSessionCreate, AttendanceSessionRead, AttendanceSubmission,
    AttendanceSubmissionResult, TeachingAssignmentRead, AttendanceRosterStudent,
)
from app.services.attendance import (
    AttendanceConflict, AttendanceNotFound, create_attendance_session,
    list_my_attendance_sessions, submit_attendance_roster,
    list_my_teaching_assignments, get_assigned_section_roster, cancel_draft_attendance_session,
)

router = APIRouter(prefix="/institutions/{institution_id}/attendance", tags=["attendance"])
ATTENDANCE_ROLES = ("faculty", "hod")


@router.get("/teaching-assignments", response_model=list[TeachingAssignmentRead])
async def get_my_teaching_assignments(
    institution_id: UUID,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role(*ATTENDANCE_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_my_teaching_assignments(session, current_user, institution_id)
    except AttendanceNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/sections/{section_id}/roster", response_model=list[AttendanceRosterStudent])
async def get_my_assigned_roster(
    institution_id: UUID,
    section_id: UUID,
    subject_id: UUID,
    academic_year_id: UUID,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role(*ATTENDANCE_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await get_assigned_section_roster(
            session, current_user, institution_id,
            academic_year_id=academic_year_id,
            subject_id=subject_id,
            section_id=section_id,
        )
    except AttendanceNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/sessions", response_model=list[AttendanceSessionRead])
async def get_my_attendance_sessions(
    institution_id: UUID,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role(*ATTENDANCE_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_my_attendance_sessions(session, current_user, institution_id)
    except AttendanceNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/sessions", response_model=AttendanceSessionRead, status_code=status.HTTP_201_CREATED)
async def create_session(
    institution_id: UUID,
    payload: AttendanceSessionCreate,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role(*ATTENDANCE_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_attendance_session(
            session, current_user, institution_id,
            academic_year_id=payload.academic_year_id,
            subject_id=payload.subject_id,
            section_id=payload.section_id,
            session_date=payload.session_date,
            period_number=payload.period_number,
            topic=payload.topic,
        )
    except AttendanceNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AttendanceConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="An attendance session already exists for this section, subject, date and period") from exc


@router.post("/sessions/{session_id}/cancel", response_model=AttendanceSessionRead)
async def cancel_draft_session(
    institution_id: UUID,
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role(*ATTENDANCE_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await cancel_draft_attendance_session(session, current_user, institution_id, session_id)
    except AttendanceNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AttendanceConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/submit", response_model=AttendanceSubmissionResult)
async def submit_session_attendance(
    institution_id: UUID,
    session_id: UUID,
    payload: AttendanceSubmission,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role(*ATTENDANCE_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        attendance, count = await submit_attendance_roster(
            session, current_user, institution_id, session_id,
            [item.model_dump() for item in payload.records],
        )
        return {"session": attendance, "record_count": count}
    except AttendanceNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AttendanceConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Attendance records conflict with an existing submission") from exc
