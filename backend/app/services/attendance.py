"""Faculty-owned attendance session lifecycle and roster locking."""
from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic_operations import (
    AttendanceRecord, AttendanceSession, FacultyAssignment, FacultyProfile, Subject,
)
from app.models.academics import (
    AcademicYear, Department, Program, Section, Semester, StudentEnrollment, StudentProfile,
)
from app.models.user import User
from app.services.audit import record_audit_event


class AttendanceNotFound(Exception):
    pass


class AttendanceConflict(Exception):
    pass


async def _faculty_profile(
    session: AsyncSession, institution_id: UUID, user_id: UUID,
) -> FacultyProfile:
    profile = await session.scalar(select(FacultyProfile).where(
        FacultyProfile.institution_id == institution_id,
        FacultyProfile.user_id == user_id,
        FacultyProfile.status == "active",
    ))
    if profile is None:
        raise AttendanceNotFound("An active faculty profile is required for attendance operations")
    return profile


async def create_attendance_session(
    session: AsyncSession,
    user: User,
    institution_id: UUID,
    *,
    academic_year_id: UUID,
    subject_id: UUID,
    section_id: UUID,
    session_date: date,
    period_number: int,
    topic: str | None,
):
    if session_date > date.today():
        raise AttendanceConflict("Attendance cannot be marked for a future date")
    profile = await _faculty_profile(session, institution_id, user.id)
    year = await session.scalar(select(AcademicYear).where(
        AcademicYear.id == academic_year_id,
        AcademicYear.institution_id == institution_id,
    ))
    section_row = (await session.execute(
        select(Section.id, Semester.academic_year_id, Program.id)
        .join(Semester, Semester.id == Section.semester_id)
        .join(Program, Program.id == Semester.program_id)
        .join(Department, Department.id == Program.department_id)
        .where(Section.id == section_id, Department.institution_id == institution_id)
    )).one_or_none()
    subject = await session.scalar(select(Subject).where(
        Subject.id == subject_id,
        Subject.institution_id == institution_id,
    ))
    if year is None or section_row is None or subject is None:
        raise AttendanceNotFound("Academic year, subject and section must belong to this institution")
    _, section_year_id, section_program_id = section_row
    if section_year_id != academic_year_id:
        raise AttendanceConflict("The section does not belong to the selected academic year")
    if subject.program_id != section_program_id:
        raise AttendanceConflict("The subject does not belong to the selected section's program")
    assignment = await session.scalar(select(FacultyAssignment).where(
        FacultyAssignment.faculty_profile_id == profile.id,
        FacultyAssignment.subject_id == subject_id,
        FacultyAssignment.section_id == section_id,
        FacultyAssignment.academic_year_id == academic_year_id,
    ))
    if assignment is None:
        raise AttendanceConflict("You are not assigned to teach this subject in this section and academic year")
    attendance = AttendanceSession(
        institution_id=institution_id,
        section_id=section_id,
        subject_id=subject_id,
        faculty_profile_id=profile.id,
        session_date=session_date,
        period_number=period_number,
        topic=topic.strip() if topic and topic.strip() else None,
        status="draft",
    )
    session.add(attendance)
    await session.flush()
    await record_audit_event(
        session, institution_id=institution_id, actor_user_id=user.id,
        action="attendance.session_created", resource_type="attendance_session",
        resource_id=str(attendance.id),
        metadata={"section_id": str(section_id), "subject_id": str(subject_id), "session_date": session_date.isoformat(), "period_number": period_number},
    )
    await session.commit()
    await session.refresh(attendance)
    return attendance


async def submit_attendance_roster(
    session: AsyncSession,
    user: User,
    institution_id: UUID,
    session_id: UUID,
    records: list[dict],
):
    profile = await _faculty_profile(session, institution_id, user.id)
    attendance = await session.scalar(select(AttendanceSession).where(
        AttendanceSession.id == session_id,
        AttendanceSession.institution_id == institution_id,
        AttendanceSession.faculty_profile_id == profile.id,
    ).with_for_update())
    if attendance is None:
        raise AttendanceNotFound("Attendance session not found for your faculty account")
    if attendance.status != "draft":
        raise AttendanceConflict("This attendance session is already locked and cannot be edited")
    section_year_id = await session.scalar(
        select(Semester.academic_year_id)
        .join(Section, Section.semester_id == Semester.id)
        .where(Section.id == attendance.section_id)
    )
    if section_year_id is None:
        raise AttendanceConflict("The attendance section has no academic-year mapping")
    expected_ids = set((await session.scalars(select(StudentEnrollment.id).where(
        StudentEnrollment.institution_id == institution_id,
        StudentEnrollment.academic_year_id == section_year_id,
        StudentEnrollment.section_id == attendance.section_id,
        StudentEnrollment.enrollment_status == "active",
    ))).all())
    submitted_ids = {item["student_enrollment_id"] for item in records}
    if not expected_ids:
        raise AttendanceConflict("No active student roster exists for this section")
    if submitted_ids != expected_ids:
        missing = len(expected_ids - submitted_ids)
        extra = len(submitted_ids - expected_ids)
        raise AttendanceConflict(
            f"Attendance must include every active student exactly once (missing: {missing}, invalid: {extra})"
        )
    now = datetime.now(timezone.utc)
    session.add_all([
        AttendanceRecord(
            session_id=attendance.id,
            student_enrollment_id=item["student_enrollment_id"],
            status=item["status"],
            marked_by_user_id=user.id,
            marked_at=now,
        )
        for item in records
    ])
    attendance.status = "locked"
    attendance.locked_at = now
    await record_audit_event(
        session, institution_id=institution_id, actor_user_id=user.id,
        action="attendance.roster_locked", resource_type="attendance_session",
        resource_id=str(attendance.id), metadata={"record_count": len(records)},
    )
    await session.commit()
    await session.refresh(attendance)
    return attendance, len(records)


async def list_my_attendance_sessions(
    session: AsyncSession, user: User, institution_id: UUID,
):
    profile = await _faculty_profile(session, institution_id, user.id)
    return list((await session.scalars(
        select(AttendanceSession)
        .where(
            AttendanceSession.institution_id == institution_id,
            AttendanceSession.faculty_profile_id == profile.id,
        )
        .order_by(AttendanceSession.session_date.desc(), AttendanceSession.period_number.desc())
    )).all())


async def list_my_teaching_assignments(
    session: AsyncSession, user: User, institution_id: UUID,
):
    profile = await _faculty_profile(session, institution_id, user.id)
    rows = (await session.execute(
        select(
            FacultyAssignment.id,
            AcademicYear.id,
            AcademicYear.name,
            Subject.id,
            Subject.code,
            Subject.name,
            Section.id,
            Section.name,
            FacultyAssignment.assignment_role,
        )
        .join(AcademicYear, AcademicYear.id == FacultyAssignment.academic_year_id)
        .join(Subject, Subject.id == FacultyAssignment.subject_id)
        .join(Section, Section.id == FacultyAssignment.section_id)
        .where(FacultyAssignment.faculty_profile_id == profile.id)
        .order_by(AcademicYear.starts_on.desc(), Subject.code, Section.name)
    )).all()
    return [
        {
            "id": row[0],
            "academic_year_id": row[1],
            "academic_year_name": row[2],
            "subject_id": row[3],
            "subject_code": row[4],
            "subject_name": row[5],
            "section_id": row[6],
            "section_name": row[7],
            "assignment_role": row[8],
        }
        for row in rows
    ]


async def get_assigned_section_roster(
    session: AsyncSession, user: User, institution_id: UUID, *,
    academic_year_id: UUID, subject_id: UUID, section_id: UUID,
):
    profile = await _faculty_profile(session, institution_id, user.id)
    assignment = await session.scalar(select(FacultyAssignment).where(
        FacultyAssignment.faculty_profile_id == profile.id,
        FacultyAssignment.academic_year_id == academic_year_id,
        FacultyAssignment.subject_id == subject_id,
        FacultyAssignment.section_id == section_id,
    ))
    if assignment is None:
        raise AttendanceNotFound("You are not assigned to this subject and section")
    rows = (await session.execute(
        select(StudentEnrollment.id, StudentEnrollment.student_number, User.full_name)
        .join(StudentProfile, StudentProfile.id == StudentEnrollment.student_profile_id)
        .join(User, User.id == StudentProfile.user_id)
        .where(
            StudentEnrollment.institution_id == institution_id,
            StudentEnrollment.academic_year_id == academic_year_id,
            StudentEnrollment.section_id == section_id,
            StudentEnrollment.enrollment_status == "active",
            User.status == "active",
        )
        .order_by(StudentEnrollment.student_number.asc())
    )).all()
    return [
        {"student_enrollment_id": row[0], "student_number": row[1], "full_name": row[2]}
        for row in rows
    ]


async def cancel_draft_attendance_session(
    session: AsyncSession, user: User, institution_id: UUID, session_id: UUID,
):
    profile = await _faculty_profile(session, institution_id, user.id)
    attendance = await session.scalar(select(AttendanceSession).where(
        AttendanceSession.id == session_id,
        AttendanceSession.institution_id == institution_id,
        AttendanceSession.faculty_profile_id == profile.id,
    ).with_for_update())
    if attendance is None:
        raise AttendanceNotFound("Attendance session not found for your faculty account")
    if attendance.status != "draft":
        raise AttendanceConflict("Only a draft attendance session can be cancelled")
    attendance.status = "cancelled"
    await record_audit_event(
        session, institution_id=institution_id, actor_user_id=user.id,
        action="attendance.draft_cancelled", resource_type="attendance_session",
        resource_id=str(attendance.id),
    )
    await session.commit()
    await session.refresh(attendance)
    return attendance
