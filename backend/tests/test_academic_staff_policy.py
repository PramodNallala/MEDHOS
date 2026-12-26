from app.schemas.academic_staff import FacultyAssignmentCreate, FacultyProfileCreate


def test_employee_number_is_normalized():
    payload = FacultyProfileCreate(
        user_id="11111111-1111-4111-8111-111111111111",
        employee_number="  fac-009 ",
    )
    assert payload.employee_number == "FAC-009"


def test_faculty_assignment_role_is_limited_to_supported_values():
    import pytest
    from pydantic import ValidationError

    valid = FacultyAssignmentCreate(
        faculty_profile_id="11111111-1111-4111-8111-111111111111",
        subject_id="22222222-2222-4222-8222-222222222222",
        section_id="33333333-3333-4333-8333-333333333333",
        academic_year_id="44444444-4444-4444-8444-444444444444",
        assignment_role="LAB_FACULTY",
    )
    assert valid.assignment_role == "lab_faculty"
    with pytest.raises(ValidationError):
        FacultyAssignmentCreate(
            faculty_profile_id="11111111-1111-4111-8111-111111111111",
            subject_id="22222222-2222-4222-8222-222222222222",
            section_id="33333333-3333-4333-8333-333333333333",
            academic_year_id="44444444-4444-4444-8444-444444444444",
            assignment_role="chairman",
        )


def test_section_mentor_roles_are_restricted():
    import pytest
    from pydantic import ValidationError
    from app.schemas.academic_staff import SectionMentorCreate

    base = {
        "faculty_profile_id": "11111111-1111-4111-8111-111111111111",
        "academic_year_id": "22222222-2222-4222-8222-222222222222",
        "starts_on": "2026-07-01",
    }
    assert SectionMentorCreate(**base, assignment_role="CLASS_IN_CHARGE").assignment_role == "class_in_charge"
    with pytest.raises(ValidationError):
        SectionMentorCreate(**base, assignment_role="chairman")


def test_subject_catalog_restricts_subject_types_and_preserves_decimal_credits():
    import pytest
    from decimal import Decimal
    from pydantic import ValidationError
    from app.schemas.academic_structure import SubjectCreate

    payload = SubjectCreate(
        program_id="11111111-1111-4111-8111-111111111111",
        code="CS401",
        name="Compiler Design",
        credits="3.5",
        subject_type="THEORY",
    )
    assert payload.credits == Decimal("3.5")
    assert payload.subject_type == "theory"
    with pytest.raises(ValidationError):
        SubjectCreate(
            program_id="11111111-1111-4111-8111-111111111111",
            code="CS402",
            name="Invalid Subject",
            credits="3.0",
            subject_type="chairman",
        )
