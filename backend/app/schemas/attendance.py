"""Faculty attendance session and roster submission contracts."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AttendanceSessionCreate(BaseModel):
    academic_year_id: UUID
    subject_id: UUID
    section_id: UUID
    session_date: date
    period_number: int = Field(ge=1, le=20)
    topic: str | None = Field(default=None, max_length=240)


class AttendanceRecordInput(BaseModel):
    student_enrollment_id: UUID
    status: Literal["present", "absent", "late", "excused"]


class AttendanceSubmission(BaseModel):
    records: list[AttendanceRecordInput] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def unique_students(self):
        ids = [item.student_enrollment_id for item in self.records]
        if len(ids) != len(set(ids)):
            raise ValueError("Each student can appear only once in an attendance submission")
        return self


class AttendanceSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    section_id: UUID
    subject_id: UUID
    faculty_profile_id: UUID
    session_date: date
    period_number: int
    topic: str | None
    status: str
    locked_at: datetime | None


class AttendanceSubmissionResult(BaseModel):
    session: AttendanceSessionRead
    record_count: int


class TeachingAssignmentRead(BaseModel):
    id: UUID
    academic_year_id: UUID
    academic_year_name: str
    subject_id: UUID
    subject_code: str
    subject_name: str
    section_id: UUID
    section_name: str
    assignment_role: str


class AttendanceRosterStudent(BaseModel):
    student_enrollment_id: UUID
    student_number: str
    full_name: str
