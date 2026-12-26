from datetime import date

import pytest
from pydantic import ValidationError

from app.schemas.academic_structure import (
    AcademicYearCreate, DepartmentCreate, ProgramCreate, SectionCreate, SemesterCreate,
)


def test_department_code_is_normalized_in_service_contract():
    payload = DepartmentCreate(name="Computer Science", code="cse")
    assert payload.name == "Computer Science"
    assert payload.code == "cse"


def test_program_duration_is_bounded():
    with pytest.raises(ValidationError):
        ProgramCreate(
            department_id="00000000-0000-0000-0000-000000000001",
            name="B.Tech CSE", code="CSE", duration_years=0,
        )


def test_academic_year_requires_end_after_start():
    with pytest.raises(ValidationError):
        AcademicYearCreate(
            name="2026-27", starts_on=date(2026, 6, 1), ends_on=date(2026, 5, 31)
        )


def test_academic_year_accepts_valid_dates():
    payload = AcademicYearCreate(
        name="2026-27", starts_on=date(2026, 6, 1), ends_on=date(2027, 5, 31)
    )
    assert payload.ends_on > payload.starts_on


def test_semester_number_is_bounded():
    with pytest.raises(ValidationError):
        SemesterCreate(
            program_id="00000000-0000-0000-0000-000000000001",
            academic_year_id="00000000-0000-0000-0000-000000000002",
            number=0, name="Semester 0",
        )


def test_section_capacity_must_be_positive():
    with pytest.raises(ValidationError):
        SectionCreate(
            semester_id="00000000-0000-0000-0000-000000000001",
            name="CSE-A", capacity=0,
        )
