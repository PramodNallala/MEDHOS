"""Institution- and department-scoped attendance correction workflow."""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic_operations import (
    AttendanceCorrection, AttendanceRecord, AttendanceSession, FacultyProfile,
    Subject,
)
from app.models.academics import (
    Department, Program, Section, Semester, StudentEnrollment, StudentProfile,
)
from app.models.department_leadership import DepartmentHeadAssignment
from app.models.user import User
from app.services.audit import record_audit_event


class AttendanceCorrectionNotFound(Exception):
    pass


class AttendanceCorrectionConflict(Exception):
    pass


async def _active_faculty_profile(
    session: AsyncSession, institution_id: UUID, user_id: UUID,
) -> FacultyProfile:
    profile = await session.scalar(select(FacultyProfile).where(
        FacultyProfile.institution_id == institution_id,
        FacultyProfile.user_id == user_id,
        FacultyProfile.status == "active",
    ))
    if profile is None:
        raise AttendanceCorrectionNotFound("An active faculty profile is required")
    return profile


async def _hod_profile(
    session: AsyncSession, institution_id: UUID, user_id: UUID,
) -> FacultyProfile:
    profile = await _active_faculty_profile(session, institution_id, user_id)
    assignment = await session.scalar(
        select(DepartmentHeadAssignment.id)
        .join(Department, Department.id == DepartmentHeadAssignment.department_id)
        .where(
            Department.institution_id == institution_id,
            DepartmentHeadAssignment.faculty_profile_id == profile.id,
            DepartmentHeadAssignment.ends_on.is_(None),
        )
        .limit(1)
    )
    if assignment is None:
        raise AttendanceCorrectionNotFound("An active HOD assignment is required to review corrections")
    return profile


async def request_attendance_correction(
    session: AsyncSession,
    user: User,
    institution_id: UUID,
    attendance_record_id: UUID,
    *,
    requested_status: str,
    reason: str,
) -> AttendanceCorrection:
    profile = await _active_faculty_profile(session, institution_id, user.id)
    record = await session.scalar(
        select(AttendanceRecord)
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .where(
            AttendanceRecord.id == attendance_record_id,
            AttendanceSession.institution_id == institution_id,
            AttendanceSession.faculty_profile_id == profile.id,
        )
        .with_for_update()
    )
    if record is None:
        raise AttendanceCorrectionNotFound("Attendance record not found for your faculty account")
    attendance = await session.scalar(
        select(AttendanceSession).where(AttendanceSession.id == record.session_id)
    )
    if attendance is None or attendance.status != "locked":
        raise AttendanceCorrectionConflict("Corrections are available only for locked attendance sessions")
    if requested_status == record.status:
        raise AttendanceCorrectionConflict("The requested status is already recorded")
    pending = await session.scalar(select(AttendanceCorrection.id).where(
        AttendanceCorrection.attendance_record_id == record.id,
        AttendanceCorrection.decision == "pending",
    ).limit(1))
    if pending is not None:
        raise AttendanceCorrectionConflict("A pending correction request already exists for this attendance record")
    clean_reason = reason.strip()
    if len(clean_reason) < 10:
        raise AttendanceCorrectionConflict("Please provide a reason containing at least 10 characters")
    correction = AttendanceCorrection(
        attendance_record_id=record.id,
        requested_by_user_id=user.id,
        previous_status=record.status,
        requested_status=requested_status,
        reason=clean_reason,
        decision="pending",
    )
    session.add(correction)
    await session.flush()
    await record_audit_event(
        session, institution_id=institution_id, actor_user_id=user.id,
        action="attendance.correction_requested",
        resource_type="attendance_correction", resource_id=str(correction.id),
        metadata={
            "attendance_record_id": str(record.id),
            "previous_status": record.status,
            "requested_status": requested_status,
        },
    )
    await session.commit()
    await session.refresh(correction)
    return correction


async def list_pending_hod_corrections(
    session: AsyncSession, user: User, institution_id: UUID,
) -> list[dict]:
    profile = await _hod_profile(session, institution_id, user.id)
    rows = (await session.execute(
        select(
            AttendanceCorrection, StudentEnrollment.student_number,
            Section.name, Subject.code, AttendanceSession.session_date,
            AttendanceSession.period_number,
        )
        .join(AttendanceRecord, AttendanceRecord.id == AttendanceCorrection.attendance_record_id)
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .join(StudentEnrollment, StudentEnrollment.id == AttendanceRecord.student_enrollment_id)
        .join(Section, Section.id == AttendanceSession.section_id)
        .join(Semester, Semester.id == Section.semester_id)
        .join(Program, Program.id == Semester.program_id)
        .join(Department, Department.id == Program.department_id)
        .join(Subject, Subject.id == AttendanceSession.subject_id)
        .join(
            DepartmentHeadAssignment,
            DepartmentHeadAssignment.department_id == Department.id,
        )
        .where(
            AttendanceSession.institution_id == institution_id,
            Department.institution_id == institution_id,
            DepartmentHeadAssignment.faculty_profile_id == profile.id,
            DepartmentHeadAssignment.ends_on.is_(None),
            AttendanceCorrection.decision == "pending",
        )
        .order_by(AttendanceCorrection.created_at.asc(), AttendanceCorrection.id.asc())
    )).all()
    return [
        {
            "id": row[0].id,
            "attendance_record_id": row[0].attendance_record_id,
            "requested_by_user_id": row[0].requested_by_user_id,
            "reviewed_by_user_id": row[0].reviewed_by_user_id,
            "previous_status": row[0].previous_status,
            "requested_status": row[0].requested_status,
            "reason": row[0].reason,
            "review_note": row[0].review_note,
            "decision": row[0].decision,
            "created_at": row[0].created_at,
            "reviewed_at": row[0].reviewed_at,
            "student_number": row[1],
            "section_name": row[2],
            "subject_code": row[3],
            "session_date": row[4],
            "period_number": row[5],
        }
        for row in rows
    ]


async def review_attendance_correction(
    session: AsyncSession,
    user: User,
    institution_id: UUID,
    correction_id: UUID,
    *,
    decision: str,
    review_note: str | None,
) -> AttendanceCorrection:
    profile = await _hod_profile(session, institution_id, user.id)
    correction = await session.scalar(
        select(AttendanceCorrection)
        .where(AttendanceCorrection.id == correction_id)
        .with_for_update()
    )
    if correction is None:
        raise AttendanceCorrectionNotFound("Attendance correction request not found")
    record = await session.scalar(
        select(AttendanceRecord)
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .where(
            AttendanceRecord.id == correction.attendance_record_id,
            AttendanceSession.institution_id == institution_id,
        )
        .with_for_update()
    )
    if record is None:
        raise AttendanceCorrectionNotFound("Attendance record is outside this institution")
    department_id = await session.scalar(
        select(Department.id)
        .join(Program, Program.department_id == Department.id)
        .join(Semester, Semester.program_id == Program.id)
        .join(Section, Section.semester_id == Semester.id)
        .join(AttendanceSession, AttendanceSession.section_id == Section.id)
        .where(
            AttendanceSession.id == record.session_id,
            Department.institution_id == institution_id,
        )
    )
    authorized = await session.scalar(select(DepartmentHeadAssignment.id).where(
        DepartmentHeadAssignment.department_id == department_id,
        DepartmentHeadAssignment.faculty_profile_id == profile.id,
        DepartmentHeadAssignment.ends_on.is_(None),
    )) if department_id else None
    if authorized is None:
        raise AttendanceCorrectionNotFound("This correction is outside your active HOD department scope")
    if correction.requested_by_user_id == user.id:
        raise AttendanceCorrectionConflict("You cannot review your own correction request")
    if correction.decision != "pending":
        raise AttendanceCorrectionConflict("This correction request has already been reviewed")
    if record.status != correction.previous_status:
        raise AttendanceCorrectionConflict("The attendance record changed after this request; manual review is required")
    if decision not in {"approved", "rejected"}:
        raise AttendanceCorrectionConflict("Decision must be approved or rejected")

    if decision == "approved":
        record.status = correction.requested_status
    correction.decision = decision
    correction.reviewed_by_user_id = user.id
    correction.reviewed_at = datetime.now(timezone.utc)
    correction.review_note = review_note.strip() if review_note and review_note.strip() else None
    await record_audit_event(
        session, institution_id=institution_id, actor_user_id=user.id,
        action=f"attendance.correction_{decision}",
        resource_type="attendance_correction", resource_id=str(correction.id),
        metadata={
            "attendance_record_id": str(record.id),
            "previous_status": correction.previous_status,
            "requested_status": correction.requested_status,
        },
    )
    await session.commit()
    await session.refresh(correction)
    return correction


async def list_my_session_records(
    session: AsyncSession, user: User, institution_id: UUID, session_id: UUID,
) -> list[dict]:
    profile = await _active_faculty_profile(session, institution_id, user.id)
    attendance = await session.scalar(select(AttendanceSession).where(
        AttendanceSession.id == session_id,
        AttendanceSession.institution_id == institution_id,
        AttendanceSession.faculty_profile_id == profile.id,
        AttendanceSession.status == "locked",
    ))
    if attendance is None:
        raise AttendanceCorrectionNotFound("Locked attendance session not found for your faculty account")
    rows = (await session.execute(
        select(
            AttendanceRecord.id, AttendanceRecord.student_enrollment_id,
            StudentEnrollment.student_number, User.full_name, AttendanceRecord.status,
        )
        .join(StudentEnrollment, StudentEnrollment.id == AttendanceRecord.student_enrollment_id)
        .join(StudentProfile, StudentProfile.id == StudentEnrollment.student_profile_id)
        .join(User, User.id == StudentProfile.user_id)
        .where(AttendanceRecord.session_id == attendance.id)
        .order_by(StudentEnrollment.student_number.asc())
    )).all()
    return [
        {
            "attendance_record_id": row[0],
            "student_enrollment_id": row[1],
            "student_number": row[2],
            "full_name": row[3],
            "status": row[4],
        }
        for row in rows
    ]
