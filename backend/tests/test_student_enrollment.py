import pytest
from pydantic import ValidationError

from app.schemas.student_enrollment import StudentEnrollmentBatch, StudentEnrollmentItem


def test_enrollment_item_normalizes_student_number():
    item = StudentEnrollmentItem(
        email="student@example.com",
        student_number=" cse-001 ",
        program_id="00000000-0000-0000-0000-000000000001",
        academic_year_id="00000000-0000-0000-0000-000000000002",
    )
    assert item.student_number == "CSE-001"


def test_enrollment_batch_rejects_duplicate_email():
    base = {
        "student_number": "CSE-001",
        "program_id": "00000000-0000-0000-0000-000000000001",
        "academic_year_id": "00000000-0000-0000-0000-000000000002",
    }
    with pytest.raises(ValidationError):
        StudentEnrollmentBatch(students=[
            {**base, "email": "same@example.com"},
            {**base, "email": "SAME@example.com", "student_number": "CSE-002"},
        ])


def test_enrollment_batch_rejects_duplicate_roll_numbers():
    base = {
        "program_id": "00000000-0000-0000-0000-000000000001",
        "academic_year_id": "00000000-0000-0000-0000-000000000002",
    }
    with pytest.raises(ValidationError):
        StudentEnrollmentBatch(students=[
            {**base, "email": "one@example.com", "student_number": "CSE-001"},
            {**base, "email": "two@example.com", "student_number": "cse-001"},
        ])


def test_enrollment_batch_limit_is_500():
    with pytest.raises(ValidationError):
        StudentEnrollmentBatch(students=[
            {
                "email": f"s{i}@example.com",
                "student_number": f"CSE-{i}",
                "program_id": "00000000-0000-0000-0000-000000000001",
                "academic_year_id": "00000000-0000-0000-0000-000000000002",
            } for i in range(501)
        ])
