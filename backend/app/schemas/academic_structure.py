"""Institution-scoped academic structure request and response schemas."""
from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9_-]+$")


class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    name: str
    code: str
    status: str


class ProgramCreate(BaseModel):
    department_id: UUID
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9_-]+$")
    duration_years: int = Field(ge=1, le=10)


class ProgramRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    department_id: UUID
    name: str
    code: str
    duration_years: int
    status: str


class AcademicYearCreate(BaseModel):
    name: str = Field(min_length=4, max_length=30)
    starts_on: date
    ends_on: date

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.ends_on <= self.starts_on:
            raise ValueError("Academic year end date must be after its start date")
        return self


class AcademicYearRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    name: str
    starts_on: date
    ends_on: date
    status: str


class SemesterCreate(BaseModel):
    program_id: UUID
    academic_year_id: UUID
    number: int = Field(ge=1, le=20)
    name: str = Field(min_length=2, max_length=80)


class SemesterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    program_id: UUID
    academic_year_id: UUID
    number: int
    name: str


class SectionCreate(BaseModel):
    semester_id: UUID
    name: str = Field(min_length=1, max_length=40)
    capacity: int | None = Field(default=None, ge=1, le=10000)


class SectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    semester_id: UUID
    name: str
    capacity: int | None


from decimal import Decimal
from pydantic import Field


class SubjectCreate(BaseModel):
    program_id: UUID
    code: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=180)
    credits: Decimal = Field(ge=Decimal("0"), le=Decimal("99.9"), max_digits=4, decimal_places=1)
    subject_type: str = "theory"

    @model_validator(mode="after")
    def validate_subject_type(self):
        self.subject_type = self.subject_type.strip().lower()
        if self.subject_type not in {"theory", "practical", "lab", "project", "elective"}:
            raise ValueError("Unsupported subject type")
        return self


class SubjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    program_id: UUID
    code: str
    name: str
    credits: Decimal
    subject_type: str
