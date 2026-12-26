"""Role-aware, institution-scoped staff dashboard aggregates."""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic_operations import (
    AttendanceRecord, AttendanceSession, Examination, ExaminationResult, FacultyAssignment, FacultyProfile, Subject, TimetableSlot,
)
from app.models.academics import (
    Department, Program, Section, Semester, StudentEnrollment,
)
from app.models.department_leadership import DepartmentHeadAssignment
from app.models.institution import Institution
from app.models.membership import InstitutionMembership
from app.models.user import User


async def _count(session: AsyncSession, statement) -> int:
    return int((await session.scalar(statement)) or 0)


def _metric(key: str, label: str, value: int, description: str) -> dict:
    return {"key": key, "label": label, "value": value, "description": description}


def _chairman_portfolio_metrics(metrics: list[dict]) -> list[dict]:
    """Present institution aggregates as strategic portfolio indicators without inventing data."""
    values = {metric["key"]: metric["value"] for metric in metrics}
    descriptions = {
        "departments": ("Institution portfolio", "Academic departments in the institution's current portfolio."),
        "students": ("Learner community", "Active student enrollments across the institution."),
        "faculty": ("Faculty capacity", "Active faculty profiles across the institution."),
        "programs": ("Academic offerings", "Programs configured across institution departments."),
        "sections": ("Academic delivery units", "Configured sections across academic programs."),
        "attendance": ("Attendance activity", "Attendance sessions recorded across the institution."),
        "examinations": ("Assessment coverage", "Examinations configured across the institution."),
        "published_results": ("Published outcomes", "Student result records explicitly published by authorized evaluators."),
    }
    order = ("departments", "students", "faculty", "programs", "sections", "attendance", "examinations", "published_results")
    return [
        _metric(key, descriptions[key][0], values[key], descriptions[key][1])
        for key in order if key in values
    ]


async def get_staff_dashboard(
    session: AsyncSession, user: User, institution_id: UUID, membership: InstitutionMembership,
) -> dict:
    institution = await session.scalar(select(Institution).where(
        Institution.id == institution_id, Institution.status == "active",
    ))
    if institution is None:
        raise HTTPException(status_code=404, detail="Active institution not found")

    role = membership.role.strip().lower()
    metrics: list[dict] = []
    departments: list[dict] = []
    department_insights: list[dict] = []
    timetable_slots: list[dict] = []
    faculty_subject_insights: list[dict] = []
    principal_academic_insights: list[dict] = []
    scope_label = "Institution-wide"

    if role == "faculty":
        scope_label = "My teaching responsibilities"
        profile = await session.scalar(select(FacultyProfile).where(
            FacultyProfile.institution_id == institution_id,
            FacultyProfile.user_id == user.id,
            FacultyProfile.status == "active",
        ))
        if profile is None:
            raise HTTPException(status_code=404, detail="Faculty profile is not configured for this institution")
        assignments = await _count(session, select(func.count(FacultyAssignment.id)).where(
            FacultyAssignment.faculty_profile_id == profile.id,
        ))
        sections = await _count(session, select(func.count(func.distinct(FacultyAssignment.section_id))).where(
            FacultyAssignment.faculty_profile_id == profile.id,
        ))
        periods = await _count(session, select(func.count(TimetableSlot.id)).where(
            TimetableSlot.institution_id == institution_id,
            TimetableSlot.faculty_profile_id == profile.id,
            TimetableSlot.status == "scheduled",
        ))
        attendance_sessions = await _count(session, select(func.count(AttendanceSession.id)).where(
            AttendanceSession.institution_id == institution_id,
            AttendanceSession.faculty_profile_id == profile.id,
        ))
        subject_rows = (await session.execute(
            select(
                Subject.code.label("subject_code"),
                Subject.name.label("subject_name"),
                Section.name.label("section_name"),
                func.count(func.distinct(AttendanceSession.id)).label("sessions_total"),
                func.count(func.distinct(case((AttendanceSession.status == "locked", AttendanceSession.id)))).label("sessions_locked"),
                func.count(func.distinct(case((AttendanceSession.status == "draft", AttendanceSession.id)))).label("sessions_draft"),
                func.count(AttendanceRecord.id).label("records_marked"),
                func.coalesce(func.sum(case((AttendanceRecord.status == "present", 1), else_=0)), 0).label("present"),
                func.coalesce(func.sum(case((AttendanceRecord.status == "absent", 1), else_=0)), 0).label("absent"),
                func.coalesce(func.sum(case((AttendanceRecord.status == "late", 1), else_=0)), 0).label("late"),
                func.coalesce(func.sum(case((AttendanceRecord.status == "excused", 1), else_=0)), 0).label("excused"),
            )
            .join(Subject, Subject.id == AttendanceSession.subject_id)
            .join(Section, Section.id == AttendanceSession.section_id)
            .outerjoin(AttendanceRecord, AttendanceRecord.session_id == AttendanceSession.id)
            .where(
                AttendanceSession.institution_id == institution_id,
                AttendanceSession.faculty_profile_id == profile.id,
            )
            .group_by(Subject.code, Subject.name, Section.name)
            .order_by(Subject.code, Section.name)
        )).all()
        faculty_subject_insights = [
            {
                "subject_code": row.subject_code,
                "subject_name": row.subject_name,
                "section_name": row.section_name,
                "sessions_total": int(row.sessions_total or 0),
                "sessions_locked": int(row.sessions_locked or 0),
                "sessions_draft": int(row.sessions_draft or 0),
                "records_marked": int(row.records_marked or 0),
                "present": int(row.present or 0),
                "absent": int(row.absent or 0),
                "late": int(row.late or 0),
                "excused": int(row.excused or 0),
            }
            for row in subject_rows
        ]
        slot_rows = (await session.execute(
            select(
                TimetableSlot.day_of_week, TimetableSlot.period_number,
                TimetableSlot.starts_at, TimetableSlot.ends_at, TimetableSlot.room_name,
                Subject.code.label("subject_code"), Subject.name.label("subject_name"), Section.name.label("section_name"),
            )
            .join(Subject, Subject.id == TimetableSlot.subject_id)
            .join(Section, Section.id == TimetableSlot.section_id)
            .where(
                TimetableSlot.institution_id == institution_id,
                TimetableSlot.faculty_profile_id == profile.id,
                TimetableSlot.status == "scheduled",
            )
            .order_by(TimetableSlot.day_of_week, TimetableSlot.starts_at)
        )).all()
        timetable_slots = [
            {
                "day_of_week": row.day_of_week,
                "period_number": row.period_number,
                "starts_at": row.starts_at,
                "ends_at": row.ends_at,
                "room_name": row.room_name,
                "subject_code": row.subject_code,
                "subject_name": row.subject_name,
                "section_name": row.section_name,
            }
            for row in slot_rows
        ]
        metrics = [
            _metric("subjects", "Teaching assignments", assignments, "Subject and section allocations across academic years."),
            _metric("sections", "Assigned sections", sections, "Distinct sections in your teaching allocation."),
            _metric("periods", "Scheduled periods", periods, "Active timetable periods assigned to you."),
            _metric("attendance_sessions", "Attendance sessions", attendance_sessions, "Attendance sessions recorded by you."),
        ]

    elif role == "hod":
        scope_label = "My department(s)"
        rows = (await session.execute(
            select(Department.id, Department.name, Department.code)
            .join(DepartmentHeadAssignment, DepartmentHeadAssignment.department_id == Department.id)
            .join(FacultyProfile, FacultyProfile.id == DepartmentHeadAssignment.faculty_profile_id)
            .where(
                Department.institution_id == institution_id,
                DepartmentHeadAssignment.ends_on.is_(None),
                FacultyProfile.user_id == user.id,
                FacultyProfile.institution_id == institution_id,
                FacultyProfile.status == "active",
            )
            .order_by(Department.name.asc())
        )).all()
        departments = [{"id": str(row.id), "name": row.name, "code": row.code} for row in rows]
        department_ids = [row.id for row in rows]
        for department in rows:
            department_filter = Department.id == department.id
            program_count = await _count(session, select(func.count(Program.id)).where(department_filter))
            section_count = await _count(session, select(func.count(Section.id))
                .join(Semester, Semester.id == Section.semester_id)
                .join(Program, Program.id == Semester.program_id)
                .where(department_filter))
            faculty_count = await _count(session, select(func.count(func.distinct(FacultyProfile.id)))
                .join(FacultyAssignment, FacultyAssignment.faculty_profile_id == FacultyProfile.id)
                .join(Section, Section.id == FacultyAssignment.section_id)
                .join(Semester, Semester.id == Section.semester_id)
                .join(Program, Program.id == Semester.program_id)
                .where(
                    department_filter,
                    FacultyProfile.institution_id == institution_id,
                    FacultyProfile.status == "active",
                ))
            student_count = await _count(session, select(func.count(StudentEnrollment.id))
                .join(Program, Program.id == StudentEnrollment.program_id)
                .where(
                    department_filter,
                    StudentEnrollment.institution_id == institution_id,
                    StudentEnrollment.enrollment_status == "active",
                ))
            seat_capacity = int((await session.scalar(
                select(func.coalesce(func.sum(Section.capacity), 0))
                .join(Semester, Semester.id == Section.semester_id)
                .join(Program, Program.id == Semester.program_id)
                .where(department_filter)
            )) or 0)
            occupied_seats = await _count(session, select(func.count(StudentEnrollment.id))
                .join(Program, Program.id == StudentEnrollment.program_id)
                .where(
                    department_filter,
                    StudentEnrollment.institution_id == institution_id,
                    StudentEnrollment.enrollment_status == "active",
                    StudentEnrollment.section_id.is_not(None),
                ))
            department_insights.append({
                "department_id": str(department.id),
                "department_name": department.name,
                "department_code": department.code,
                "programs": program_count,
                "sections": section_count,
                "faculty": faculty_count,
                "active_students": student_count,
                "seat_capacity": seat_capacity,
                "occupied_seats": occupied_seats,
                "capacity_utilization_percent": round(occupied_seats / seat_capacity * 100, 1) if seat_capacity > 0 else None,
            })
        if department_ids:
            department_filter = Department.id.in_(department_ids)
            programs = await _count(session, select(func.count(Program.id)).join(
                Department, Department.id == Program.department_id,
            ).where(department_filter))
            sections = await _count(session, select(func.count(Section.id))
                .join(Semester, Semester.id == Section.semester_id)
                .join(Program, Program.id == Semester.program_id)
                .join(Department, Department.id == Program.department_id)
                .where(department_filter))
            students = await _count(session, select(func.count(StudentEnrollment.id))
                .join(Program, Program.id == StudentEnrollment.program_id)
                .join(Department, Department.id == Program.department_id)
                .where(
                    department_filter,
                    StudentEnrollment.institution_id == institution_id,
                    StudentEnrollment.enrollment_status == "active",
                ))
            faculty = await _count(session, select(func.count(func.distinct(FacultyProfile.id)))
                .join(FacultyAssignment, FacultyAssignment.faculty_profile_id == FacultyProfile.id)
                .join(Section, Section.id == FacultyAssignment.section_id)
                .join(Semester, Semester.id == Section.semester_id)
                .join(Program, Program.id == Semester.program_id)
                .join(Department, Department.id == Program.department_id)
                .where(department_filter, FacultyProfile.institution_id == institution_id))
        else:
            programs = sections = students = faculty = 0
        metrics = [
            _metric("departments", "Led departments", len(departments), "Departments with your active HOD assignment."),
            _metric("programs", "Academic programs", programs, "Programs in your department scope."),
            _metric("sections", "Sections", sections, "Sections across your department programs."),
            _metric("faculty", "Teaching faculty", faculty, "Faculty with teaching assignments in your departments."),
            _metric("students", "Active students", students, "Students with active enrollments in your departments."),
        ]

    elif role in {"principal", "chairman", "institution_admin"}:
        scope_label = "Strategic institution portfolio" if role == "chairman" else "Institution-wide operational oversight"
        departments = [
            {"id": str(row.id), "name": row.name, "code": row.code}
            for row in (await session.scalars(
                select(Department).where(Department.institution_id == institution_id)
                .order_by(Department.name.asc())
            )).all()
        ]
        department_count = len(departments)
        programs = await _count(session, select(func.count(Program.id)
            .join(Department, Department.id == Program.department_id)
            .where(Department.institution_id == institution_id))
        )
        sections = await _count(session, select(func.count(Section.id)
            .join(Semester, Semester.id == Section.semester_id)
            .join(Program, Program.id == Semester.program_id)
            .join(Department, Department.id == Program.department_id)
            .where(Department.institution_id == institution_id))
        )
        students = await _count(session, select(func.count(StudentEnrollment.id)).where(
            StudentEnrollment.institution_id == institution_id,
            StudentEnrollment.enrollment_status == "active",
        ))
        faculty = await _count(session, select(func.count(FacultyProfile.id)).where(
            FacultyProfile.institution_id == institution_id,
            FacultyProfile.status == "active",
        ))
        timetable = await _count(session, select(func.count(TimetableSlot.id)).where(
            TimetableSlot.institution_id == institution_id,
            TimetableSlot.status == "scheduled",
        ))
        attendance = await _count(session, select(func.count(AttendanceSession.id)).where(
            AttendanceSession.institution_id == institution_id,
        ))
        metrics = [
            _metric("departments", "Departments", department_count, "Academic departments registered."),
            _metric("programs", "Programs", programs, "Programs across all departments."),
            _metric("sections", "Sections", sections, "Configured academic sections."),
            _metric("faculty", "Faculty profiles", faculty, "Active faculty profiles."),
            _metric("students", "Active students", students, "Active student enrollments."),
            _metric("timetable", "Scheduled periods", timetable, "Active timetable periods."),
            _metric("attendance", "Attendance sessions", attendance, "Attendance sessions recorded."),
        ]
        if role in {"principal", "chairman"}:
            academic_rows = (await session.execute(
                select(
                    Department.id.label("department_id"),
                    Department.name.label("department_name"),
                    Department.code.label("department_code"),
                    func.count(func.distinct(Examination.id)).label("examinations_total"),
                    func.count(func.distinct(case(
                        (ExaminationResult.published.is_(True), Examination.id),
                    ))).label("examinations_with_published_results"),
                    func.count(case(
                        (ExaminationResult.published.is_(True), ExaminationResult.id),
                    )).label("published_result_records"),
                    func.avg(case(
                        (
                            ExaminationResult.published.is_(True),
                            ExaminationResult.marks_obtained / Examination.maximum_marks * 100,
                        ),
                        else_=None,
                    )).label("average_published_percentage"),
                )
                .join(Program, Program.department_id == Department.id)
                .join(Subject, Subject.program_id == Program.id)
                .outerjoin(Examination, Examination.subject_id == Subject.id)
                .outerjoin(ExaminationResult, ExaminationResult.examination_id == Examination.id)
                .where(Department.institution_id == institution_id)
                .group_by(Department.id, Department.name, Department.code)
                .order_by(Department.name.asc())
            )).all()
            principal_academic_insights = [
                {
                    "department_id": str(row.department_id),
                    "department_name": row.department_name,
                    "department_code": row.department_code,
                    "examinations_total": int(row.examinations_total or 0),
                    "examinations_with_published_results": int(row.examinations_with_published_results or 0),
                    "published_result_records": int(row.published_result_records or 0),
                    "average_published_percentage": (
                        round(float(row.average_published_percentage), 2)
                        if row.average_published_percentage is not None else None
                    ),
                }
                for row in academic_rows
            ]
            metrics.extend([
                _metric(
                    "examinations",
                    "Examinations scheduled",
                    sum(item["examinations_total"] for item in principal_academic_insights),
                    "Examination records configured across institution departments.",
                ),
                _metric(
                    "published_results",
                    "Published result records",
                    sum(item["published_result_records"] for item in principal_academic_insights),
                    "Student result records explicitly published by authorized evaluators.",
                ),
            ])
        if role == "chairman":
            metrics = _chairman_portfolio_metrics(metrics)
    else:
        raise HTTPException(status_code=403, detail="This role does not have a staff dashboard")

    return {
        "institution_id": str(institution.id),
        "institution_name": institution.name,
        "role": role,
        "scope_label": scope_label,
        "metrics": metrics,
        "departments": departments,
        "department_insights": department_insights,
        "timetable_slots": timetable_slots,
        "faculty_subject_insights": faculty_subject_insights,
        "principal_academic_insights": principal_academic_insights,
    }
