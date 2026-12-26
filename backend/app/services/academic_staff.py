"""Institution-scoped faculty and department leadership operations."""
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic_operations import FacultyAssignment, FacultyProfile, SectionMentorAssignment, Subject
from app.models.academics import AcademicYear, Department, Program, Section, Semester
from app.models.department_leadership import DepartmentHeadAssignment
from app.models.membership import InstitutionMembership
from app.models.user import User


class AcademicStaffError(Exception):
    pass


class AcademicStaffNotFound(AcademicStaffError):
    pass


class AcademicStaffConflict(AcademicStaffError):
    pass


async def list_faculty_profiles(session: AsyncSession, institution_id: UUID):
    return list((await session.scalars(
        select(FacultyProfile)
        .where(FacultyProfile.institution_id == institution_id)
        .order_by(FacultyProfile.employee_number.asc())
    )).all())


async def create_faculty_profile(
    session: AsyncSession, institution_id: UUID, *, user_id: UUID,
    employee_number: str, designation: str | None, specialization: str | None,
):
    membership = await session.scalar(select(InstitutionMembership).where(
        InstitutionMembership.institution_id == institution_id,
        InstitutionMembership.user_id == user_id,
        InstitutionMembership.status == "active",
        InstitutionMembership.role.in_(("faculty", "hod")),
    ))
    if membership is None:
        raise AcademicStaffNotFound("The user must have an active Faculty or HOD membership in this institution")
    user = await session.scalar(select(User).where(User.id == user_id, User.status == "active"))
    if user is None:
        raise AcademicStaffNotFound("Active MEDHOS user not found")
    existing = await session.scalar(select(FacultyProfile).where(
        FacultyProfile.institution_id == institution_id,
        FacultyProfile.user_id == user_id,
    ))
    if existing is not None:
        raise AcademicStaffConflict("This user already has a faculty profile in this institution")
    profile = FacultyProfile(
        institution_id=institution_id, user_id=user_id,
        employee_number=employee_number.strip().upper(),
        designation=designation.strip() if designation else None,
        specialization=specialization.strip() if specialization else None,
    )
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


async def assign_faculty_to_section(
    session: AsyncSession, institution_id: UUID, *,
    faculty_profile_id: UUID, subject_id: UUID, section_id: UUID,
    academic_year_id: UUID, assignment_role: str,
):
    profile = await session.scalar(select(FacultyProfile).where(
        FacultyProfile.id == faculty_profile_id,
        FacultyProfile.institution_id == institution_id,
        FacultyProfile.status == "active",
    ))
    subject = await session.scalar(select(Subject).where(
        Subject.id == subject_id,
        Subject.institution_id == institution_id,
    ))
    section = await session.scalar(
        select(Section).join(Semester, Section.semester_id == Semester.id)
        .join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(Section.id == section_id, Department.institution_id == institution_id)
    )
    year = await session.scalar(select(AcademicYear).where(
        AcademicYear.id == academic_year_id,
        AcademicYear.institution_id == institution_id,
    ))
    if not all((profile, subject, section, year)):
        raise AcademicStaffNotFound("Faculty, subject, section and academic year must all belong to this institution")
    existing = await session.scalar(select(FacultyAssignment).where(
        FacultyAssignment.faculty_profile_id == faculty_profile_id,
        FacultyAssignment.subject_id == subject_id,
        FacultyAssignment.section_id == section_id,
        FacultyAssignment.academic_year_id == academic_year_id,
    ))
    if existing is not None:
        raise AcademicStaffConflict("This faculty member is already assigned to this subject and section")
    assignment = FacultyAssignment(
        faculty_profile_id=faculty_profile_id, subject_id=subject_id,
        section_id=section_id, academic_year_id=academic_year_id,
        assignment_role=assignment_role,
    )
    session.add(assignment)
    await session.commit()
    await session.refresh(assignment)
    return assignment


async def list_faculty_assignments(session: AsyncSession, institution_id: UUID):
    statement = (
        select(FacultyAssignment)
        .join(FacultyProfile, FacultyAssignment.faculty_profile_id == FacultyProfile.id)
        .where(FacultyProfile.institution_id == institution_id)
        .order_by(FacultyAssignment.created_at.desc())
    )
    return list((await session.scalars(statement)).all())


async def assign_department_head(
    session: AsyncSession, institution_id: UUID, department_id: UUID, *,
    faculty_profile_id: UUID, assigned_by_user_id: UUID,
    starts_on: date, notes: str | None,
):
    department = await session.scalar(select(Department).where(
        Department.id == department_id,
        Department.institution_id == institution_id,
    ))
    if department is None:
        raise AcademicStaffNotFound("Department does not belong to this institution")
    profile = await session.scalar(
        select(FacultyProfile)
        .join(InstitutionMembership, (
            (InstitutionMembership.user_id == FacultyProfile.user_id)
            & (InstitutionMembership.institution_id == institution_id)
        ))
        .where(
            FacultyProfile.id == faculty_profile_id,
            FacultyProfile.institution_id == institution_id,
            FacultyProfile.status == "active",
            InstitutionMembership.status == "active",
            InstitutionMembership.role == "hod",
        )
    )
    if profile is None:
        raise AcademicStaffNotFound("Department head must be an active HOD member with a faculty profile in this institution")
    if starts_on > date.today():
        raise AcademicStaffConflict("A department head assignment cannot start in the future")
    active = await session.scalar(select(DepartmentHeadAssignment).where(
        DepartmentHeadAssignment.department_id == department_id,
        DepartmentHeadAssignment.ends_on.is_(None),
    ).with_for_update())
    if active is not None:
        raise AcademicStaffConflict("This department already has an active HOD assignment. End the existing assignment first.")
    assignment = DepartmentHeadAssignment(
        department_id=department_id, faculty_profile_id=faculty_profile_id,
        assigned_by_user_id=assigned_by_user_id, starts_on=starts_on, notes=notes,
    )
    session.add(assignment)
    await session.commit()
    await session.refresh(assignment)
    return assignment


async def end_department_head_assignment(
    session: AsyncSession, institution_id: UUID, department_id: UUID,
):
    department = await session.scalar(select(Department).where(
        Department.id == department_id,
        Department.institution_id == institution_id,
    ))
    if department is None:
        raise AcademicStaffNotFound("Department does not belong to this institution")
    assignment = await session.scalar(select(DepartmentHeadAssignment).where(
        DepartmentHeadAssignment.department_id == department_id,
        DepartmentHeadAssignment.ends_on.is_(None),
    ).with_for_update())
    if assignment is None:
        raise AcademicStaffNotFound("No active HOD assignment exists for this department")
    assignment.ends_on = date.today()
    await session.commit()
    await session.refresh(assignment)
    return assignment


async def get_department_head(
    session: AsyncSession, institution_id: UUID, department_id: UUID,
):
    department = await session.scalar(select(Department).where(
        Department.id == department_id,
        Department.institution_id == institution_id,
    ))
    if department is None:
        raise AcademicStaffNotFound("Department does not belong to this institution")
    return await session.scalar(select(DepartmentHeadAssignment).where(
        DepartmentHeadAssignment.department_id == department_id,
        DepartmentHeadAssignment.ends_on.is_(None),
    ))


async def assign_section_mentor(
    session: AsyncSession, institution_id: UUID, section_id: UUID, *,
    faculty_profile_id: UUID, academic_year_id: UUID,
    assignment_role: str, starts_on: date,
):
    profile = await session.scalar(select(FacultyProfile).where(
        FacultyProfile.id == faculty_profile_id,
        FacultyProfile.institution_id == institution_id,
        FacultyProfile.status == "active",
    ))
    section = await session.scalar(
        select(Section).join(Semester, Section.semester_id == Semester.id)
        .join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(Section.id == section_id, Department.institution_id == institution_id)
    )
    year = await session.scalar(select(AcademicYear).where(
        AcademicYear.id == academic_year_id,
        AcademicYear.institution_id == institution_id,
    ))
    if not all((profile, section, year)):
        raise AcademicStaffNotFound("Faculty profile, section and academic year must all belong to this institution")
    if starts_on > date.today():
        raise AcademicStaffConflict("A mentor assignment cannot start in the future")
    existing = await session.scalar(select(SectionMentorAssignment).where(
        SectionMentorAssignment.section_id == section_id,
        SectionMentorAssignment.academic_year_id == academic_year_id,
        SectionMentorAssignment.assignment_role == assignment_role,
        SectionMentorAssignment.ends_on.is_(None),
    ).with_for_update())
    if existing is not None:
        raise AcademicStaffConflict("An active assignment for this section, academic year and role already exists")
    assignment = SectionMentorAssignment(
        section_id=section_id, faculty_profile_id=faculty_profile_id,
        academic_year_id=academic_year_id, assignment_role=assignment_role,
        starts_on=starts_on,
    )
    session.add(assignment)
    await session.commit()
    await session.refresh(assignment)
    return assignment


async def list_section_mentor_assignments(
    session: AsyncSession, institution_id: UUID,
):
    statement = (
        select(SectionMentorAssignment)
        .join(Section, SectionMentorAssignment.section_id == Section.id)
        .join(Semester, Section.semester_id == Semester.id)
        .join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(Department.institution_id == institution_id)
        .order_by(SectionMentorAssignment.created_at.desc())
    )
    return list((await session.scalars(statement)).all())


async def end_section_mentor_assignment(
    session: AsyncSession, institution_id: UUID, assignment_id: UUID,
):
    assignment = await session.scalar(
        select(SectionMentorAssignment)
        .join(Section, SectionMentorAssignment.section_id == Section.id)
        .join(Semester, Section.semester_id == Semester.id)
        .join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(
            SectionMentorAssignment.id == assignment_id,
            Department.institution_id == institution_id,
            SectionMentorAssignment.ends_on.is_(None),
        ).with_for_update()
    )
    if assignment is None:
        raise AcademicStaffNotFound("Active mentor assignment not found")
    assignment.ends_on = date.today()
    await session.commit()
    await session.refresh(assignment)
    return assignment


async def list_eligible_faculty_users(
    session: AsyncSession, institution_id: UUID, search: str | None = None,
):
    statement = (
        select(User.id, User.email, User.full_name, InstitutionMembership.role)
        .join(InstitutionMembership, InstitutionMembership.user_id == User.id)
        .where(
            InstitutionMembership.institution_id == institution_id,
            InstitutionMembership.status == "active",
            InstitutionMembership.role.in_(("faculty", "hod")),
            User.status == "active",
        )
        .order_by(User.full_name.asc())
    )
    if search and search.strip():
        term = f"%{search.strip().lower()}%"
        statement = statement.where(
            User.email.ilike(term) | User.full_name.ilike(term)
        )
    rows = (await session.execute(statement)).all()
    return [
        {"user_id": user_id, "email": email, "full_name": full_name, "role": role}
        for user_id, email, full_name, role in rows
    ]
