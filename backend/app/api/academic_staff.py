"""Institution-scoped faculty and department leadership API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.schemas.academic_staff import (
    DepartmentHeadCreate, DepartmentHeadRead, FacultyAssignmentCreate,
    FacultyAssignmentRead, FacultyProfileCreate, FacultyProfileRead,
    SectionMentorCreate, SectionMentorRead, EligibleFacultyUserRead,
)
from app.services.academic_staff import (
    AcademicStaffConflict, AcademicStaffNotFound, assign_department_head,
    assign_faculty_to_section, create_faculty_profile, end_department_head_assignment,
    get_department_head, list_faculty_assignments, list_faculty_profiles,
    assign_section_mentor, end_section_mentor_assignment, list_section_mentor_assignments,
    list_eligible_faculty_users,
)

router = APIRouter(prefix="/institutions/{institution_id}", tags=["academic-staff"])
MANAGEMENT_ROLES = ("institution_admin", "chairman", "principal")
ASSIGNMENT_ROLES = ("institution_admin", "chairman", "principal", "hod")


@router.get("/faculty", response_model=list[FacultyProfileRead])
async def get_faculty(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ASSIGNMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    return await list_faculty_profiles(session, institution_id)


@router.post("/faculty", response_model=FacultyProfileRead, status_code=status.HTTP_201_CREATED)
async def add_faculty_profile(
    institution_id: UUID,
    payload: FacultyProfileCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_faculty_profile(
            session, institution_id, user_id=payload.user_id,
            employee_number=payload.employee_number, designation=payload.designation,
            specialization=payload.specialization,
        )
    except AcademicStaffNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AcademicStaffConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Employee number is already in use in this institution") from exc


@router.get("/faculty-assignments", response_model=list[FacultyAssignmentRead])
async def get_faculty_assignments(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ASSIGNMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    return await list_faculty_assignments(session, institution_id)


@router.post("/faculty-assignments", response_model=FacultyAssignmentRead, status_code=status.HTTP_201_CREATED)
async def add_faculty_assignment(
    institution_id: UUID,
    payload: FacultyAssignmentCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*ASSIGNMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await assign_faculty_to_section(
            session, institution_id, faculty_profile_id=payload.faculty_profile_id,
            subject_id=payload.subject_id, section_id=payload.section_id,
            academic_year_id=payload.academic_year_id,
            assignment_role=payload.assignment_role,
        )
    except AcademicStaffNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AcademicStaffConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="This faculty assignment conflicts with an existing record") from exc


@router.post("/departments/{department_id}/head", response_model=DepartmentHeadRead, status_code=status.HTTP_201_CREATED)
async def set_department_head(
    institution_id: UUID,
    department_id: UUID,
    payload: DepartmentHeadCreate,
    membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await assign_department_head(
            session, institution_id, department_id,
            faculty_profile_id=payload.faculty_profile_id,
            assigned_by_user_id=membership.user_id,
            starts_on=payload.starts_on, notes=payload.notes,
        )
    except AcademicStaffNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AcademicStaffConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Another active HOD assignment already exists") from exc


@router.post("/departments/{department_id}/head/end", response_model=DepartmentHeadRead)
async def end_department_head(
    institution_id: UUID,
    department_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await end_department_head_assignment(session, institution_id, department_id)
    except AcademicStaffNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/departments/{department_id}/head", response_model=DepartmentHeadRead | None)
async def get_department_head_route(
    institution_id: UUID,
    department_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ASSIGNMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await get_department_head(session, institution_id, department_id)
    except AcademicStaffNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/section-mentor-assignments", response_model=list[SectionMentorRead])
async def get_section_mentor_assignments(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ASSIGNMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    return await list_section_mentor_assignments(session, institution_id)


@router.post("/sections/{section_id}/mentor-assignments", response_model=SectionMentorRead, status_code=status.HTTP_201_CREATED)
async def add_section_mentor_assignment(
    institution_id: UUID,
    section_id: UUID,
    payload: SectionMentorCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await assign_section_mentor(
            session, institution_id, section_id,
            faculty_profile_id=payload.faculty_profile_id,
            academic_year_id=payload.academic_year_id,
            assignment_role=payload.assignment_role,
            starts_on=payload.starts_on,
        )
    except AcademicStaffNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AcademicStaffConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="An active mentor or class-in-charge assignment already exists for this section and year") from exc


@router.post("/section-mentor-assignments/{assignment_id}/end", response_model=SectionMentorRead)
async def end_section_mentor(
    institution_id: UUID,
    assignment_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await end_section_mentor_assignment(session, institution_id, assignment_id)
    except AcademicStaffNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/eligible-faculty-users", response_model=list[EligibleFacultyUserRead])
async def get_eligible_faculty_users(
    institution_id: UUID,
    search: str | None = None,
    _membership: InstitutionMembership = Depends(require_institution_role(*MANAGEMENT_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    return await list_eligible_faculty_users(session, institution_id, search)
