import pytest
from pydantic import ValidationError

from app.services.staff_dashboard import _chairman_portfolio_metrics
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


def test_chairman_portfolio_metrics_reframe_only_real_institution_aggregates():
    from app.services.staff_dashboard import _chairman_portfolio_metrics

    source = [
        {"key": "departments", "label": "Departments", "value": 4, "description": "raw"},
        {"key": "programs", "label": "Programs", "value": 7, "description": "raw"},
        {"key": "sections", "label": "Sections", "value": 18, "description": "raw"},
        {"key": "faculty", "label": "Faculty profiles", "value": 42, "description": "raw"},
        {"key": "students", "label": "Active students", "value": 860, "description": "raw"},
        {"key": "attendance", "label": "Attendance sessions", "value": 1200, "description": "raw"},
        {"key": "timetable", "label": "Scheduled periods", "value": 95, "description": "raw"},
    ]

    result = _chairman_portfolio_metrics(source)

    assert [metric["key"] for metric in result] == [
        "departments", "students", "faculty", "programs", "sections", "attendance"
    ]
    assert [metric["value"] for metric in result] == [4, 860, 42, 7, 18, 1200]
    assert result[0]["label"] == "Institution portfolio"
    assert all(metric["description"] != "raw" for metric in result)



def test_hod_department_intelligence_exposes_capacity_and_scope_counts():
    dashboard = StaffDashboardResponse(
        institution_id="11111111-1111-4111-8111-111111111111",
        institution_name="MEDHOS Demo University",
        role="hod",
        scope_label="My department(s)",
        metrics=[],
        departments=[],
        department_insights=[{
            "department_id": "22222222-2222-4222-8222-222222222222",
            "department_name": "Computer Science",
            "department_code": "CSE",
            "programs": 2,
            "sections": 8,
            "faculty": 18,
            "active_students": 320,
            "seat_capacity": 400,
            "occupied_seats": 310,
            "capacity_utilization_percent": 77.5,
        }],
    )

    insight = dashboard.department_insights[0]
    assert insight.department_code == "CSE"
    assert insight.active_students == 320
    assert insight.capacity_utilization_percent == 77.5


def test_hod_department_intelligence_allows_unknown_capacity_utilization():
    dashboard = StaffDashboardResponse(
        institution_id="11111111-1111-4111-8111-111111111111",
        institution_name="MEDHOS Demo University",
        role="hod",
        scope_label="My department(s)",
        metrics=[],
        departments=[],
        department_insights=[{
            "department_id": "22222222-2222-4222-8222-222222222222",
            "department_name": "Computer Science",
            "department_code": "CSE",
            "programs": 1,
            "sections": 2,
            "faculty": 0,
            "active_students": 0,
            "seat_capacity": 0,
            "occupied_seats": 0,
            "capacity_utilization_percent": None,
        }],
    )

    assert dashboard.department_insights[0].capacity_utilization_percent is None



def test_faculty_subject_intelligence_validates_session_and_attendance_breakdown():
    dashboard = StaffDashboardResponse(
        institution_id="11111111-1111-4111-8111-111111111111",
        institution_name="MEDHOS Demo University",
        role="faculty",
        scope_label="My teaching responsibilities",
        metrics=[],
        departments=[],
        faculty_subject_insights=[{
            "subject_code": "CS401",
            "subject_name": "Compiler Design",
            "section_name": "CSE-C",
            "sessions_total": 12,
            "sessions_locked": 10,
            "sessions_draft": 2,
            "records_marked": 620,
            "present": 560,
            "absent": 40,
            "late": 12,
            "excused": 8,
        }],
    )

    insight = dashboard.faculty_subject_insights[0]
    assert insight.subject_code == "CS401"
    assert insight.sessions_locked + insight.sessions_draft == insight.sessions_total
    assert insight.present + insight.absent + insight.late + insight.excused == insight.records_marked



def test_principal_academic_intelligence_validates_published_results_only_metrics():
    dashboard = StaffDashboardResponse(
        institution_id="11111111-1111-4111-8111-111111111111",
        institution_name="MEDHOS Demo University",
        role="principal",
        scope_label="Institution-wide operational oversight",
        metrics=[],
        departments=[],
        principal_academic_insights=[{
            "department_id": "22222222-2222-4222-8222-222222222222",
            "department_name": "Computer Science",
            "department_code": "CSE",
            "examinations_total": 8,
            "examinations_with_published_results": 6,
            "published_result_records": 480,
            "average_published_percentage": 68.42,
        }],
    )

    insight = dashboard.principal_academic_insights[0]
    assert insight.examinations_total == 8
    assert insight.examinations_with_published_results == 6
    assert insight.published_result_records == 480
    assert insight.average_published_percentage == 68.42


def test_principal_academic_intelligence_allows_no_published_results():
    dashboard = StaffDashboardResponse(
        institution_id="11111111-1111-4111-8111-111111111111",
        institution_name="MEDHOS Demo University",
        role="principal",
        scope_label="Institution-wide operational oversight",
        metrics=[],
        departments=[],
        principal_academic_insights=[{
            "department_id": "22222222-2222-4222-8222-222222222222",
            "department_name": "Computer Science",
            "department_code": "CSE",
            "examinations_total": 2,
            "examinations_with_published_results": 0,
            "published_result_records": 0,
            "average_published_percentage": None,
        }],
    )

    assert dashboard.principal_academic_insights[0].average_published_percentage is None



def test_chairman_portfolio_metrics_include_verified_assessment_coverage():
    metrics = _chairman_portfolio_metrics([
        {"key": "departments", "label": "Departments", "value": 4, "description": "raw"},
        {"key": "students", "label": "Students", "value": 860, "description": "raw"},
        {"key": "faculty", "label": "Faculty", "value": 42, "description": "raw"},
        {"key": "programs", "label": "Programs", "value": 7, "description": "raw"},
        {"key": "sections", "label": "Sections", "value": 18, "description": "raw"},
        {"key": "attendance", "label": "Attendance", "value": 1200, "description": "raw"},
        {"key": "examinations", "label": "Examinations", "value": 36, "description": "raw"},
        {"key": "published_results", "label": "Published results", "value": 860, "description": "raw"},
    ])

    by_key = {item["key"]: item for item in metrics}
    assert by_key["examinations"]["value"] == 36
    assert by_key["published_results"]["value"] == 860
    assert by_key["published_results"]["label"] == "Published outcomes"
