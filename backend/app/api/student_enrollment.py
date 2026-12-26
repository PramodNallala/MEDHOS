"""Institution administrator student enrollment API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_institution_role
from app.db.session import get_db_session
from app.models.membership import InstitutionMembership
from app.schemas.student_enrollment import (
    StudentEnrollmentBatch, StudentEnrollmentBatchResult, StudentEnrollmentRead,
)
from app.services.student_enrollment import (
    StudentEnrollmentConflict, StudentEnrollmentNotFound, enroll_students,
)

router = APIRouter(prefix="/institutions/{institution_id}/students", tags=["student-enrollment"])
ALLOWED_ROLES = ("institution_admin", "chairman", "principal")


@router.post("/enroll", response_model=StudentEnrollmentBatchResult, status_code=status.HTTP_201_CREATED)
async def enroll_student_batch(
    institution_id: UUID,
    payload: StudentEnrollmentBatch,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    try:
        enrollments = await enroll_students(
            session, institution_id, [item.model_dump(mode="python") for item in payload.students]
        )
    except StudentEnrollmentNotFound as exc:
        await session.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except StudentEnrollmentConflict as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Enrollment conflicts with an existing record") from exc

    return StudentEnrollmentBatchResult(
        created_count=len(enrollments), enrollments=enrollments
    )


@router.get("", response_model=list[StudentEnrollmentRead])
async def list_student_enrollments(
    institution_id: UUID,
    _membership: InstitutionMembership = Depends(require_institution_role(*ALLOWED_ROLES)),
    session: AsyncSession = Depends(get_db_session),
):
    from sqlalchemy import select
    from app.models.academics import StudentEnrollment

    return list((await session.scalars(
        select(StudentEnrollment)
        .where(StudentEnrollment.institution_id == institution_id)
        .order_by(StudentEnrollment.student_number.asc())
    )).all())
