import pytest
from pydantic import ValidationError

from app.schemas.staff_dashboard import (
    DashboardDepartment, DashboardMetric, StaffDashboardResponse,
)


def test_staff_dashboard_response_accepts_role_scoped_metrics():
    dashboard = StaffDashboardResponse(
        institution_id="11111111-1111-4111-8111-111111111111",
        institution_name="MEDHOS Demo University",
        role="hod",
        scope_label="My department(s)",
        metrics=[
            DashboardMetric(
                key="students",
                label="Active students",
                value=120,
                description="Students with active enrollments in your departments.",
            )
        ],
        departments=[
            DashboardDepartment(
                id="22222222-2222-4222-8222-222222222222",
                name="Computer Science",
                code="CSE",
            )
        ],
    )
    assert dashboard.role == "hod"
    assert dashboard.metrics[0].value == 120
    assert dashboard.departments[0].code == "CSE"


def test_staff_dashboard_rejects_non_numeric_metric_values():
    with pytest.raises(ValidationError):
        StaffDashboardResponse(
            institution_id="11111111-1111-4111-8111-111111111111",
            institution_name="MEDHOS Demo University",
            role="faculty",
            scope_label="My teaching responsibilities",
            metrics=[{"key": "subjects", "label": "Teaching assignments", "value": "many", "description": "bad"}],
            departments=[],
        )


def test_staff_dashboard_includes_faculty_timetable_slots():
    from datetime import time

    dashboard = StaffDashboardResponse(
        institution_id="11111111-1111-4111-8111-111111111111",
        institution_name="MEDHOS Demo University",
        role="faculty",
        scope_label="My teaching responsibilities",
        metrics=[],
        departments=[],
        timetable_slots=[{
            "day_of_week": 1,
            "period_number": 2,
            "starts_at": time(10, 0),
            "ends_at": time(10, 50),
            "room_name": "C-201",
            "subject_code": "CS401",
            "subject_name": "Compiler Design",
            "section_name": "CSE-C",
        }],
    )
    assert dashboard.timetable_slots[0].subject_code == "CS401"
    assert dashboard.timetable_slots[0].starts_at == time(10, 0)
