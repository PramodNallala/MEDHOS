"""Disaster-recovery planning and exercise contracts."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RecoveryPlanCreate(BaseModel):
    name: str = Field(min_length=5, max_length=160)
    scope: str = Field(min_length=10, max_length=3000)
    rpo_minutes: int = Field(ge=1, le=525600)
    rto_minutes: int = Field(ge=1, le=525600)
    backup_strategy: str = Field(min_length=10, max_length=3000)
    restore_procedure: str = Field(min_length=10, max_length=5000)
    next_exercise_at: datetime | None = None

    @field_validator("name", "scope", "backup_strategy", "restore_procedure")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        return " ".join(value.split())


class RecoveryPlanResponse(BaseModel):
    id: str
    name: str
    scope: str
    rpo_minutes: int
    rto_minutes: int
    backup_strategy: str
    restore_procedure: str
    status: str
    next_exercise_at: datetime | None
    created_at: datetime
    updated_at: datetime


class RecoveryPlanStatusUpdate(BaseModel):
    status: Literal["draft", "approved"]


class RecoveryExerciseCreate(BaseModel):
    exercise_type: Literal["tabletop", "backup_verification", "restore_drill"]
    outcome: Literal["planned", "passed", "failed", "partial"]
    summary: str = Field(min_length=10, max_length=4000)
    occurred_at: datetime

    @field_validator("summary")
    @classmethod
    def normalize_summary(cls, value: str) -> str:
        return " ".join(value.split())


class RecoveryExerciseResponse(BaseModel):
    id: str
    plan_id: str
    exercise_type: str
    outcome: str
    summary: str
    occurred_at: datetime
    created_at: datetime
