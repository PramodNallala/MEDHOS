"""Institution-admin academic structure API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.schemas.academic_structure import (
    AcademicYearCreate, AcademicYearRead, DepartmentCreate, DepartmentRead,
    ProgramCreate, ProgramRead, SectionCreate, SectionRead, SemesterCreate, SemesterRead,
    SubjectCreate, SubjectRead,
)
from app.services.academic_structure import (
    AcademicStructureNotFound, create_academic_year, create_department,
    create_program, create_section, create_semester, list_academic_years,
    list_departments, list_programs, list_sections, list_semesters,
    create_subject, list_subjects,
)

router = APIRouter(prefix="/institutions/{institution_id}/academic-structure", tags=["academic-structure"])
ALLOWED_ROLES = ("institution_admin", "chairman", "principal")


def _handle_not_found(exc: AcademicStructureNotFound):
    raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/departments", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
async def add_department(
    institution_id: UUID, payload: DepartmentCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_department(session, institution_id, name=payload.name, code=payload.code)
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Department code already exists") from exc


@router.get("/departments", response_model=list[DepartmentRead])
async def get_departments(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_departments(session, institution_id)
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)


@router.post("/programs", response_model=ProgramRead, status_code=status.HTTP_201_CREATED)
async def add_program(
    institution_id: UUID, payload: ProgramCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_program(
            session, institution_id, department_id=payload.department_id,
            name=payload.name, code=payload.code, duration_years=payload.duration_years,
        )
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Program code already exists") from exc


@router.get("/programs", response_model=list[ProgramRead])
async def get_programs(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_programs(session, institution_id)
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)


@router.post("/academic-years", response_model=AcademicYearRead, status_code=status.HTTP_201_CREATED)
async def add_academic_year(
    institution_id: UUID, payload: AcademicYearCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_academic_year(
            session, institution_id, name=payload.name,
            starts_on=payload.starts_on, ends_on=payload.ends_on,
        )
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Academic year name already exists") from exc


@router.get("/academic-years", response_model=list[AcademicYearRead])
async def get_academic_years(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_academic_years(session, institution_id)
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)


@router.post("/semesters", response_model=SemesterRead, status_code=status.HTTP_201_CREATED)
async def add_semester(
    institution_id: UUID, payload: SemesterCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_semester(
            session, institution_id, program_id=payload.program_id,
            academic_year_id=payload.academic_year_id,
            number=payload.number, name=payload.name,
        )
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Semester already exists") from exc


@router.get("/semesters", response_model=list[SemesterRead])
async def get_semesters(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_semesters(session, institution_id)
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)


@router.post("/sections", response_model=SectionRead, status_code=status.HTTP_201_CREATED)
async def add_section(
    institution_id: UUID, payload: SectionCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_section(
            session, institution_id, semester_id=payload.semester_id,
            name=payload.name, capacity=payload.capacity,
        )
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Section already exists") from exc


@router.get("/sections", response_model=list[SectionRead])
async def get_sections(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_sections(session, institution_id)
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)


@router.post("/subjects", response_model=SubjectRead, status_code=status.HTTP_201_CREATED)
async def add_subject(
    institution_id: UUID,
    payload: SubjectCreate,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_subject(
            session, institution_id, program_id=payload.program_id,
            code=payload.code, name=payload.name, credits=payload.credits,
            subject_type=payload.subject_type,
        )
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Subject code already exists in this institution") from exc


@router.get("/subjects", response_model=list[SubjectRead])
async def get_subjects(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_subjects(session, institution_id)
    except AcademicStructureNotFound as exc:
        _handle_not_found(exc)
