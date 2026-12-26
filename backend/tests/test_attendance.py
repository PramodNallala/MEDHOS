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


from app.schemas.attendance_corrections import (
    AttendanceCorrectionCreate,
    AttendanceCorrectionReview,
)


def test_correction_request_requires_a_meaningful_reason():
    with pytest.raises(ValidationError):
        AttendanceCorrectionCreate(
            requested_status="present",
            reason="too short",
        )


def test_correction_request_accepts_supported_status_and_reason():
    request = AttendanceCorrectionCreate(
        requested_status="late",
        reason="The student arrived before the attendance was finalized.",
    )
    assert request.requested_status == "late"


def test_correction_request_rejects_unsupported_status():
    with pytest.raises(ValidationError):
        AttendanceCorrectionCreate(
            requested_status="holiday",
            reason="The student record needs to be corrected.",
        )


def test_hod_review_only_accepts_approve_or_reject():
    assert AttendanceCorrectionReview(decision="approved").decision == "approved"
    assert AttendanceCorrectionReview(decision="rejected").decision == "rejected"
    with pytest.raises(ValidationError):
        AttendanceCorrectionReview(decision="pending")
