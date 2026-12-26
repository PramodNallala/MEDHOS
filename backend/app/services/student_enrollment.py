"""Institution-scoped student enrollment operations."""
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academics import (
    AcademicYear, Program, Section, Semester, StudentEnrollment, StudentProfile,
)
from app.models.institution import Institution
from app.models.membership import InstitutionMembership
from app.models.user import User


class StudentEnrollmentError(Exception):
    """Base enrollment error."""


class StudentEnrollmentNotFound(StudentEnrollmentError):
    pass


class StudentEnrollmentConflict(StudentEnrollmentError):
    pass


async def enroll_students(
    session: AsyncSession, institution_id: UUID, students: list[dict],
) -> list[StudentEnrollment]:
    """Enroll existing global accounts atomically; never create passwords or accounts."""
    institution = await session.scalar(select(Institution).where(
        Institution.id == institution_id, Institution.status == "active"
    ))
    if institution is None:
        raise StudentEnrollmentNotFound("Active institution not found")

    normalized_emails = [str(item["email"]).strip().lower() for item in students]
    users = list((await session.scalars(select(User).where(
        func.lower(User.email).in_(normalized_emails), User.status == "active"
    ))).all())
    users_by_email = {user.email.strip().lower(): user for user in users}
    missing = sorted(set(normalized_emails) - set(users_by_email))
    if missing:
        raise StudentEnrollmentNotFound(
            "MEDHOS accounts must exist before enrollment. Missing accounts: " + ", ".join(missing)
        )

    student_numbers = [item["student_number"].strip().upper() for item in students]
    existing_numbers = list((await session.scalars(select(StudentEnrollment.student_number).where(
        StudentEnrollment.institution_id == institution_id,
        StudentEnrollment.student_number.in_(student_numbers),
    ))).all())
    if existing_numbers:
        raise StudentEnrollmentConflict(
            "Student number already enrolled at this institution: " + ", ".join(existing_numbers)
        )

    profile_by_user: dict[UUID, StudentProfile] = {}
    existing_profiles = list((await session.scalars(select(StudentProfile).where(
        StudentProfile.user_id.in_([user.id for user in users])
    ))).all())
    profile_by_user.update({profile.user_id: profile for profile in existing_profiles})

    results: list[StudentEnrollment] = []
    for item in students:
        user = users_by_email[str(item["email"]).strip().lower()]
        if user.id not in profile_by_user:
            profile = StudentProfile(user_id=user.id, phone_number=item.get("phone_number"))
            session.add(profile)
            await session.flush()
            profile_by_user[user.id] = profile
        elif item.get("phone_number") and not profile_by_user[user.id].phone_number:
            profile_by_user[user.id].phone_number = item["phone_number"]

        already_enrolled = await session.scalar(select(StudentEnrollment.id).where(
            StudentEnrollment.institution_id == institution_id,
            StudentEnrollment.student_profile_id == profile_by_user[user.id].id,
        ))
        if already_enrolled:
            raise StudentEnrollmentConflict(
                f"{user.email} is already enrolled at this institution"
            )

        program = await session.scalar(
            select(Program).join(
                __import__("app.models.academics", fromlist=["Department"]).Department,
                Program.department_id == __import__("app.models.academics", fromlist=["Department"]).Department.id,
            ).where(
                Program.id == item["program_id"],
                __import__("app.models.academics", fromlist=["Department"]).Department.institution_id == institution_id,
            )
        )
        year = await session.scalar(select(AcademicYear).where(
            AcademicYear.id == item["academic_year_id"],
            AcademicYear.institution_id == institution_id,
        ))
        if program is None or year is None:
            raise StudentEnrollmentNotFound(
                "Program and academic year must belong to this institution"
            )

        section_id = item.get("section_id")
        if section_id:
            section = await session.scalar(
                select(Section).join(Semester, Section.semester_id == Semester.id).where(
                    Section.id == section_id,
                    Semester.program_id == program.id,
                    Semester.academic_year_id == year.id,
                )
            )
            if section is None:
                raise StudentEnrollmentNotFound(
                    "Section must belong to the selected program and academic year"
                )
            if section.capacity is not None:
                occupied = await session.scalar(select(func.count(StudentEnrollment.id)).where(
                    StudentEnrollment.section_id == section.id,
                    StudentEnrollment.enrollment_status == "active",
                ))
                if occupied >= section.capacity:
                    raise StudentEnrollmentConflict(f"Section {section.name} is at capacity")

        membership = await session.scalar(select(InstitutionMembership).where(
            InstitutionMembership.institution_id == institution_id,
            InstitutionMembership.user_id == user.id,
        ))
        if membership is None:
            session.add(InstitutionMembership(
                institution_id=institution_id, user_id=user.id, role="student", status="active"
            ))
        elif membership.status != "active":
            membership.status = "active"
            membership.role = "student"

        enrollment = StudentEnrollment(
            student_profile_id=profile_by_user[user.id].id,
            institution_id=institution_id,
            program_id=program.id,
            academic_year_id=year.id,
            section_id=section_id,
            student_number=item["student_number"].strip().upper(),
            enrollment_status="active",
        )
        session.add(enrollment)
        results.append(enrollment)

    await session.commit()
    for enrollment in results:
        await session.refresh(enrollment)
    return results
