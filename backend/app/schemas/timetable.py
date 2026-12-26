"""Timetable slot contracts."""
from datetime import time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TimetableSlotCreate(BaseModel):
    academic_year_id: UUID
    section_id: UUID
    subject_id: UUID
    faculty_profile_id: UUID
    day_of_week: int = Field(ge=1, le=7)
    period_number: int = Field(ge=1, le=20)
    starts_at: time
    ends_at: time
    room_name: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("Timetable period end time must be after start time")
        if self.room_name is not None:
            self.room_name = self.room_name.strip() or None
        return self


class TimetableSlotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    academic_year_id: UUID
    section_id: UUID
    subject_id: UUID
    faculty_profile_id: UUID
    day_of_week: int
    period_number: int
    starts_at: time
    ends_at: time
    room_name: str | None
    status: str
