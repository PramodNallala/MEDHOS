import pytest
from pydantic import ValidationError

from app.schemas.attendance import AttendanceSubmission


def test_attendance_submission_rejects_duplicate_students():
    student_id = "11111111-1111-4111-8111-111111111111"
    with pytest.raises(ValidationError, match="Each student can appear only once"):
        AttendanceSubmission(records=[
            {"student_enrollment_id": student_id, "status": "present"},
            {"student_enrollment_id": student_id, "status": "absent"},
        ])


def test_attendance_submission_accepts_only_supported_statuses():
    with pytest.raises(ValidationError):
        AttendanceSubmission(records=[{
            "student_enrollment_id": "11111111-1111-4111-8111-111111111111",
            "status": "unknown",
        }])


def test_attendance_submission_requires_at_least_one_student():
    with pytest.raises(ValidationError):
        AttendanceSubmission(records=[])
