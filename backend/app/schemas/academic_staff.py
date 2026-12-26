"""Faculty directory, teaching assignments and department leadership contracts."""
from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FacultyProfileCreate(BaseModel):
    user_id: UUID
    employee_number: str = Field(min_length=1, max_length=50)
    designation: str | None = Field(default=None, max_length=100)
    specialization: str | None = Field(default=None, max_length=160)

    @field_validator("employee_number")
    @classmethod
    def normalize_employee_number(cls, value: str) -> str:
        return value.strip().upper()


class FacultyProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    user_id: UUID
    employee_number: str
    designation: str | None
    specialization: str | None
    status: str


class FacultyAssignmentCreate(BaseModel):
    faculty_profile_id: UUID
    subject_id: UUID
    section_id: UUID
    academic_year_id: UUID
    assignment_role: str = Field(default="subject_faculty", max_length=30)

    @field_validator("assignment_role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        role = value.strip().lower()
        if role not in {"subject_faculty", "lab_faculty", "class_in_charge"}:
            raise ValueError("Unsupported faculty assignment role")
        return role


class FacultyAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    faculty_profile_id: UUID
    subject_id: UUID
    section_id: UUID
    academic_year_id: UUID
    assignment_role: str


class SectionMentorCreate(BaseModel):
    faculty_profile_id: UUID
    academic_year_id: UUID
    assignment_role: str = "mentor"
    starts_on: date

    @field_validator("assignment_role")
    @classmethod
    def validate_assignment_role(cls, value: str) -> str:
        role = value.strip().lower()
        if role not in {"mentor", "class_in_charge"}:
            raise ValueError("Role must be mentor or class_in_charge")
        return role


class SectionMentorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    section_id: UUID
    faculty_profile_id: UUID
    academic_year_id: UUID
    assignment_role: str
    starts_on: date
    ends_on: date | None


class DepartmentHeadCreate(BaseModel):
    faculty_profile_id: UUID
    starts_on: date
    notes: str | None = Field(default=None, max_length=500)


class DepartmentHeadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    department_id: UUID
    faculty_profile_id: UUID
    assigned_by_user_id: UUID
    starts_on: date
    ends_on: date | None
    notes: str | None


class EligibleFacultyUserRead(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    role: str
