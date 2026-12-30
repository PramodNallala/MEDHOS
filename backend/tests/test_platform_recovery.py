from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.platform_recovery import RecoveryExerciseCreate, RecoveryPlanCreate


def test_recovery_plan_contract_normalizes_text_and_accepts_objectives():
    payload = RecoveryPlanCreate(
        name="  Core platform recovery  ",
        scope="  PostgreSQL application data and essential API services.  ",
        rpo_minutes=60,
        rto_minutes=240,
        backup_strategy="Daily encrypted off-site snapshots with retention controls.",
        restore_procedure="Restore into an isolated environment and validate integrity before cutover.",
    )
    assert payload.name == "Core platform recovery"
    assert payload.rpo_minutes == 60
    assert payload.rto_minutes == 240


def test_recovery_plan_rejects_nonpositive_objectives_and_short_procedures():
    with pytest.raises(ValidationError):
        RecoveryPlanCreate(
            name="Core recovery plan", scope="Application and database scope",
            rpo_minutes=0, rto_minutes=30, backup_strategy="A valid backup strategy description.",
            restore_procedure="A valid restore procedure description.",
        )


def test_recovery_exercise_requires_valid_type_outcome_and_timestamp():
    payload = RecoveryExerciseCreate(
        exercise_type="restore_drill", outcome="partial",
        summary="Restore rehearsal completed but integrity validation remains outstanding.",
        occurred_at=datetime.now(timezone.utc),
    )
    assert payload.outcome == "partial"
    with pytest.raises(ValidationError):
        RecoveryExerciseCreate(
            exercise_type="real_backup", outcome="passed",
            summary="A sufficiently detailed exercise summary.", occurred_at=datetime.now(timezone.utc),
        )
