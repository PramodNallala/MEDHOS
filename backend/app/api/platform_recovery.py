"""Platform-admin disaster recovery and continuity register."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.db.session import get_db_session
from app.models.platform_recovery import PlatformRecoveryExercise, PlatformRecoveryPlan
from app.models.user import User
from app.schemas.platform_recovery import (
    RecoveryExerciseCreate, RecoveryExerciseResponse, RecoveryPlanCreate,
    RecoveryPlanResponse, RecoveryPlanStatusUpdate,
)

router = APIRouter(prefix="/platform/recovery", tags=["platform-recovery"])


def serialize_plan(item: PlatformRecoveryPlan) -> RecoveryPlanResponse:
    return RecoveryPlanResponse(
        id=str(item.id), name=item.name, scope=item.scope, rpo_minutes=item.rpo_minutes,
        rto_minutes=item.rto_minutes, backup_strategy=item.backup_strategy,
        restore_procedure=item.restore_procedure, status=item.status,
        next_exercise_at=item.next_exercise_at, created_at=item.created_at, updated_at=item.updated_at,
    )


def serialize_exercise(item: PlatformRecoveryExercise) -> RecoveryExerciseResponse:
    return RecoveryExerciseResponse(
        id=str(item.id), plan_id=str(item.plan_id), exercise_type=item.exercise_type,
        outcome=item.outcome, summary=item.summary, occurred_at=item.occurred_at, created_at=item.created_at,
    )


@router.get("", response_model=list[RecoveryPlanResponse])
async def list_recovery_plans(
    limit: int = Query(default=50, ge=1, le=100),
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[RecoveryPlanResponse]:
    items = (await session.scalars(select(PlatformRecoveryPlan).order_by(PlatformRecoveryPlan.updated_at.desc()).limit(limit))).all()
    return [serialize_plan(item) for item in items]


@router.post("", response_model=RecoveryPlanResponse, status_code=201)
async def create_recovery_plan(
    payload: RecoveryPlanCreate,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> RecoveryPlanResponse:
    item = PlatformRecoveryPlan(**payload.model_dump(), created_by_user_id=admin.id, status="draft")
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return serialize_plan(item)


@router.patch("/{plan_id}", response_model=RecoveryPlanResponse)
async def update_recovery_plan(
    plan_id: str,
    payload: RecoveryPlanStatusUpdate,
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> RecoveryPlanResponse:
    try:
        parsed_id = UUID(plan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Recovery plan not found") from exc
    item = await session.get(PlatformRecoveryPlan, parsed_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Recovery plan not found")
    item.status = payload.status
    await session.commit()
    await session.refresh(item)
    return serialize_plan(item)


@router.get("/{plan_id}/exercises", response_model=list[RecoveryExerciseResponse])
async def list_recovery_exercises(
    plan_id: str,
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[RecoveryExerciseResponse]:
    try:
        parsed_id = UUID(plan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Recovery plan not found") from exc
    if await session.get(PlatformRecoveryPlan, parsed_id) is None:
        raise HTTPException(status_code=404, detail="Recovery plan not found")
    items = (await session.scalars(select(PlatformRecoveryExercise).where(PlatformRecoveryExercise.plan_id == parsed_id).order_by(PlatformRecoveryExercise.occurred_at.desc()))).all()
    return [serialize_exercise(item) for item in items]


@router.post("/{plan_id}/exercises", response_model=RecoveryExerciseResponse, status_code=201)
async def create_recovery_exercise(
    plan_id: str,
    payload: RecoveryExerciseCreate,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> RecoveryExerciseResponse:
    try:
        parsed_id = UUID(plan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Recovery plan not found") from exc
    if await session.get(PlatformRecoveryPlan, parsed_id) is None:
        raise HTTPException(status_code=404, detail="Recovery plan not found")
    item = PlatformRecoveryExercise(**payload.model_dump(), plan_id=parsed_id, recorded_by_user_id=admin.id)
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return serialize_exercise(item)
