"""Institution-scoped academic structure operations."""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academics import (
    AcademicYear, Department, Program, Section, Semester,
)
from app.models.institution import Institution
from app.models.academic_operations import Subject


class AcademicStructureError(Exception):
    """Base error for invalid academic structure operations."""


class AcademicStructureNotFound(AcademicStructureError):
    pass


class AcademicStructureConflict(AcademicStructureError):
    pass


async def _active_institution(session: AsyncSession, institution_id: UUID) -> Institution:
    institution = await session.scalar(
        select(Institution).where(
            Institution.id == institution_id, Institution.status == "active"
        )
    )
    if institution is None:
        raise AcademicStructureNotFound("Active institution not found")
    return institution


async def create_department(session: AsyncSession, institution_id: UUID, *, name: str, code: str):
    await _active_institution(session, institution_id)
    department = Department(
        institution_id=institution_id, name=name.strip(), code=code.strip().upper()
    )
    session.add(department)
    await session.commit()
    await session.refresh(department)
    return department


async def list_departments(session: AsyncSession, institution_id: UUID):
    await _active_institution(session, institution_id)
    return list((await session.scalars(
        select(Department).where(Department.institution_id == institution_id)
        .order_by(Department.name.asc())
    )).all())


async def create_program(
    session: AsyncSession, institution_id: UUID, *, department_id: UUID,
    name: str, code: str, duration_years: int,
):
    await _active_institution(session, institution_id)
    department = await session.scalar(select(Department).where(
        Department.id == department_id, Department.institution_id == institution_id
    ))
    if department is None:
        raise AcademicStructureNotFound("Department does not belong to this institution")
    program = Program(
        department_id=department_id, name=name.strip(), code=code.strip().upper(),
        duration_years=duration_years,
    )
    session.add(program)
    await session.commit()
    await session.refresh(program)
    return program


async def list_programs(session: AsyncSession, institution_id: UUID):
    await _active_institution(session, institution_id)
    statement = (
        select(Program).join(Department, Program.department_id == Department.id)
        .where(Department.institution_id == institution_id)
        .order_by(Program.name.asc())
    )
    return list((await session.scalars(statement)).all())


async def create_academic_year(
    session: AsyncSession, institution_id: UUID, *, name: str,
    starts_on, ends_on,
):
    await _active_institution(session, institution_id)
    year = AcademicYear(
        institution_id=institution_id, name=name.strip(),
        starts_on=starts_on, ends_on=ends_on,
    )
    session.add(year)
    await session.commit()
    await session.refresh(year)
    return year


async def list_academic_years(session: AsyncSession, institution_id: UUID):
    await _active_institution(session, institution_id)
    return list((await session.scalars(
        select(AcademicYear).where(AcademicYear.institution_id == institution_id)
        .order_by(AcademicYear.starts_on.desc())
    )).all())


async def create_semester(
    session: AsyncSession, institution_id: UUID, *, program_id: UUID,
    academic_year_id: UUID, number: int, name: str,
):
    await _active_institution(session, institution_id)
    program = await session.scalar(
        select(Program).join(Department, Program.department_id == Department.id)
        .where(Program.id == program_id, Department.institution_id == institution_id)
    )
    year = await session.scalar(select(AcademicYear).where(
        AcademicYear.id == academic_year_id,
        AcademicYear.institution_id == institution_id,
    ))
    if program is None or year is None:
        raise AcademicStructureNotFound(
            "Program and academic year must both belong to this institution"
        )
    semester = Semester(
        program_id=program_id, academic_year_id=academic_year_id,
        number=number, name=name.strip(),
    )
    session.add(semester)
    await session.commit()
    await session.refresh(semester)
    return semester


async def list_semesters(session: AsyncSession, institution_id: UUID):
    await _active_institution(session, institution_id)
    statement = (
        select(Semester).join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(Department.institution_id == institution_id)
        .order_by(Semester.number.asc())
    )
    return list((await session.scalars(statement)).all())


async def create_section(
    session: AsyncSession, institution_id: UUID, *, semester_id: UUID,
    name: str, capacity: int | None,
):
    await _active_institution(session, institution_id)
    semester = await session.scalar(
        select(Semester).join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(
            Semester.id == semester_id,
            Department.institution_id == institution_id,
        )
    )
    if semester is None:
        raise AcademicStructureNotFound("Semester does not belong to this institution")
    section = Section(semester_id=semester_id, name=name.strip(), capacity=capacity)
    session.add(section)
    await session.commit()
    await session.refresh(section)
    return section


async def list_sections(session: AsyncSession, institution_id: UUID):
    await _active_institution(session, institution_id)
    statement = (
        select(Section).join(Semester, Section.semester_id == Semester.id)
        .join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(Department.institution_id == institution_id)
        .order_by(Section.name.asc())
    )
    return list((await session.scalars(statement)).all())


async def create_subject(
    session: AsyncSession, institution_id: UUID, *, program_id: UUID,
    code: str, name: str, credits, subject_type: str,
):
    await _active_institution(session, institution_id)
    program = await session.scalar(
        select(Program).join(Department, Program.department_id == Department.id)
        .where(Program.id == program_id, Department.institution_id == institution_id)
    )
    if program is None:
        raise AcademicStructureNotFound("Program does not belong to this institution")
    subject = Subject(
        institution_id=institution_id, program_id=program_id,
        code=code.strip().upper(), name=name.strip(),
        credits=credits, subject_type=subject_type,
    )
    session.add(subject)
    await session.commit()
    await session.refresh(subject)
    return subject


async def list_subjects(session: AsyncSession, institution_id: UUID):
    await _active_institution(session, institution_id)
    return list((await session.scalars(
        select(Subject).where(Subject.institution_id == institution_id)
        .order_by(Subject.code.asc())
    )).all())
