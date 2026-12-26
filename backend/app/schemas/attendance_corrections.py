"""Contracts for locked attendance correction requests and HOD review."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


AttendanceStatus = Literal["present", "absent", "late", "excused"]


class AttendanceCorrectionCreate(BaseModel):
    requested_status: AttendanceStatus
    reason: str = Field(min_length=10, max_length=1000)


class AttendanceCorrectionReview(BaseModel):
    decision: Literal["approved", "rejected"]
    review_note: str | None = Field(default=None, max_length=1000)


class AttendanceCorrectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    attendance_record_id: UUID
    requested_by_user_id: UUID
    reviewed_by_user_id: UUID | None
    previous_status: AttendanceStatus
    requested_status: AttendanceStatus
    reason: str
    review_note: str | None
    decision: Literal["pending", "approved", "rejected"]
    created_at: datetime
    reviewed_at: datetime | None


class PendingAttendanceCorrectionRead(AttendanceCorrectionRead):
    student_number: str
    section_name: str
    subject_code: str
    session_date: date
    period_number: int


class AttendanceRecordForCorrectionRead(BaseModel):
    attendance_record_id: UUID
    student_enrollment_id: UUID
    student_number: str
    full_name: str
    status: AttendanceStatus
