"""Faculty correction requests and department-scoped HOD review API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.models.user import User
from app.schemas.attendance_corrections import (
    AttendanceCorrectionCreate, AttendanceCorrectionRead, AttendanceRecordForCorrectionRead,
    AttendanceCorrectionReview, PendingAttendanceCorrectionRead,
)
from app.services.attendance_corrections import (
    AttendanceCorrectionConflict, AttendanceCorrectionNotFound,
    list_my_session_records, list_pending_hod_corrections, request_attendance_correction,
    review_attendance_correction,
)

router = APIRouter(prefix="/institutions/{institution_id}/attendance", tags=["attendance-corrections"])



@router.get("/sessions/{session_id}/records", response_model=list[AttendanceRecordForCorrectionRead])
async def get_my_locked_session_records(
    institution_id: UUID,
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role("faculty", "hod")),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_my_session_records(session, current_user, institution_id, session_id)
    except AttendanceCorrectionNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/records/{attendance_record_id}/corrections", response_model=AttendanceCorrectionRead, status_code=201)
async def create_correction_request(
    institution_id: UUID,
    attendance_record_id: UUID,
    payload: AttendanceCorrectionCreate,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role("faculty", "hod")),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await request_attendance_correction(
            session, current_user, institution_id, attendance_record_id,
            requested_status=payload.requested_status,
            reason=payload.reason,
        )
    except AttendanceCorrectionNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AttendanceCorrectionConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="A pending correction request already exists for this attendance record") from exc


@router.get("/corrections/pending", response_model=list[PendingAttendanceCorrectionRead])
async def get_pending_corrections(
    institution_id: UUID,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role("hod")),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_pending_hod_corrections(session, current_user, institution_id)
    except AttendanceCorrectionNotFound as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/corrections/{correction_id}/review", response_model=AttendanceCorrectionRead)
async def review_correction(
    institution_id: UUID,
    correction_id: UUID,
    payload: AttendanceCorrectionReview,
    current_user: User = Depends(get_current_user),
    _membership: InstitutionMembership = Depends(require_institution_role("hod")),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await review_attendance_correction(
            session, current_user, institution_id, correction_id,
            decision=payload.decision, review_note=payload.review_note,
        )
    except AttendanceCorrectionNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AttendanceCorrectionConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
