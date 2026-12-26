"""Institution-scoped timetable scheduling and clash detection."""
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic_operations import FacultyAssignment, FacultyProfile, TimetableSlot
from app.models.academics import AcademicYear, Department, Program, Section, Semester
from app.models.academic_operations import Subject


class TimetableNotFound(Exception):
    pass


class TimetableConflict(Exception):
    pass


async def create_timetable_slot(
    session: AsyncSession,
    institution_id: UUID,
    *,
    academic_year_id: UUID,
    section_id: UUID,
    subject_id: UUID,
    faculty_profile_id: UUID,
    day_of_week: int,
    period_number: int,
    starts_at,
    ends_at,
    room_name: str | None,
):
    year = await session.scalar(select(AcademicYear).where(
        AcademicYear.id == academic_year_id,
        AcademicYear.institution_id == institution_id,
    ))
    section_context = await session.execute(
        select(Section.id, Semester.academic_year_id, Program.id)
        .join(Semester, Section.semester_id == Semester.id)
        .join(Program, Semester.program_id == Program.id)
        .join(Department, Program.department_id == Department.id)
        .where(Section.id == section_id, Department.institution_id == institution_id)
    )
    section_row = section_context.one_or_none()
    subject = await session.scalar(select(Subject).where(
        Subject.id == subject_id,
        Subject.institution_id == institution_id,
    ))
    faculty = await session.scalar(select(FacultyProfile).where(
        FacultyProfile.id == faculty_profile_id,
        FacultyProfile.institution_id == institution_id,
        FacultyProfile.status == "active",
    ))
    if year is None or section_row is None or subject is None or faculty is None:
        raise TimetableNotFound("Academic year, section, subject and faculty must all belong to this institution")
    _, section_year_id, section_program_id = section_row
    if section_year_id != academic_year_id:
        raise TimetableConflict("The selected section is not part of the selected academic year")
    if subject.program_id != section_program_id:
        raise TimetableConflict("The selected subject does not belong to the section's program")
    assignment = await session.scalar(select(FacultyAssignment).where(
        FacultyAssignment.faculty_profile_id == faculty_profile_id,
        FacultyAssignment.subject_id == subject_id,
        FacultyAssignment.section_id == section_id,
        FacultyAssignment.academic_year_id == academic_year_id,
    ))
    if assignment is None:
        raise TimetableConflict("Assign this faculty member to the subject and section before scheduling a period")

    overlap = and_(
        TimetableSlot.institution_id == institution_id,
        TimetableSlot.academic_year_id == academic_year_id,
        TimetableSlot.day_of_week == day_of_week,
        TimetableSlot.status == "scheduled",
        TimetableSlot.starts_at < ends_at,
        TimetableSlot.ends_at > starts_at,
    )
    faculty_clash = await session.scalar(select(TimetableSlot.id).where(
        overlap, TimetableSlot.faculty_profile_id == faculty_profile_id,
    ).with_for_update())
    if faculty_clash is not None:
        raise TimetableConflict("This faculty member already has a class during the selected time")
    section_clash = await session.scalar(select(TimetableSlot.id).where(
        overlap, TimetableSlot.section_id == section_id,
    ).with_for_update())
    if section_clash is not None:
        raise TimetableConflict("This section already has a class during the selected time")
    if room_name:
        room_clash = await session.scalar(select(TimetableSlot.id).where(
            overlap, TimetableSlot.room_name == room_name,
        ).with_for_update())
        if room_clash is not None:
            raise TimetableConflict("This room is already booked during the selected time")

    slot = TimetableSlot(
        institution_id=institution_id,
        academic_year_id=academic_year_id,
        section_id=section_id,
        subject_id=subject_id,
        faculty_profile_id=faculty_profile_id,
        day_of_week=day_of_week,
        period_number=period_number,
        starts_at=starts_at,
        ends_at=ends_at,
        room_name=room_name,
        status="scheduled",
    )
    session.add(slot)
    await session.commit()
    await session.refresh(slot)
    return slot


async def list_timetable_slots(
    session: AsyncSession,
    institution_id: UUID,
    *,
    academic_year_id: UUID | None = None,
    section_id: UUID | None = None,
    faculty_profile_id: UUID | None = None,
):
    statement = select(TimetableSlot).where(TimetableSlot.institution_id == institution_id)
    if academic_year_id:
        statement = statement.where(TimetableSlot.academic_year_id == academic_year_id)
    if section_id:
        statement = statement.where(TimetableSlot.section_id == section_id)
    if faculty_profile_id:
        statement = statement.where(TimetableSlot.faculty_profile_id == faculty_profile_id)
    statement = statement.order_by(
        TimetableSlot.day_of_week.asc(),
        TimetableSlot.period_number.asc(),
        TimetableSlot.starts_at.asc(),
    )
    return list((await session.scalars(statement)).all())


async def cancel_timetable_slot(
    session: AsyncSession, institution_id: UUID, slot_id: UUID,
):
    slot = await session.scalar(select(TimetableSlot).where(
        TimetableSlot.id == slot_id,
        TimetableSlot.institution_id == institution_id,
        TimetableSlot.status == "scheduled",
    ).with_for_update())
    if slot is None:
        raise TimetableNotFound("Scheduled timetable slot not found")
    slot.status = "cancelled"
    await session.commit()
    await session.refresh(slot)
    return slot
