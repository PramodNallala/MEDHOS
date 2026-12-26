"""Student enrollment request and response schemas."""
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class StudentEnrollmentItem(BaseModel):
    email: EmailStr
    student_number: str = Field(min_length=1, max_length=50)
    program_id: UUID
    academic_year_id: UUID
    section_id: UUID | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    phone_number: str | None = Field(default=None, max_length=30)

    @field_validator("student_number")
    @classmethod
    def normalize_student_number(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Student number cannot be blank")
        return value


class StudentEnrollmentBatch(BaseModel):
    students: list[StudentEnrollmentItem] = Field(min_length=1, max_length=500)

    @field_validator("students")
    @classmethod
    def unique_emails_and_numbers(cls, value):
        emails = [str(item.email).strip().lower() for item in value]
        numbers = [item.student_number for item in value]
        if len(set(emails)) != len(emails):
            raise ValueError("A student email appears more than once in this batch")
        if len(set(numbers)) != len(numbers):
            raise ValueError("A student number appears more than once in this batch")
        return value


class StudentEnrollmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    student_profile_id: UUID
    program_id: UUID
    academic_year_id: UUID
    section_id: UUID | None
    student_number: str
    enrollment_status: str


class StudentEnrollmentBatchResult(BaseModel):
    created_count: int
    enrollments: list[StudentEnrollmentRead]
