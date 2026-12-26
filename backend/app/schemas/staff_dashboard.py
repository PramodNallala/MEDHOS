"""Role-aware institution staff dashboard response contracts."""
from datetime import time

from pydantic import BaseModel, Field


class DashboardMetric(BaseModel):
    key: str
    label: str
    value: int
    description: str


class DashboardDepartment(BaseModel):
    id: str
    name: str
    code: str


class DashboardDepartmentInsight(BaseModel):
    department_id: str
    department_name: str
    department_code: str
    programs: int
    sections: int
    faculty: int
    active_students: int
    seat_capacity: int
    occupied_seats: int
    capacity_utilization_percent: float | None = None


class DashboardFacultySubjectInsight(BaseModel):
    subject_code: str
    subject_name: str
    section_name: str
    sessions_total: int
    sessions_locked: int
    sessions_draft: int
    records_marked: int
    present: int
    absent: int
    late: int
    excused: int


class DashboardPrincipalAcademicInsight(BaseModel):
    department_id: str
    department_name: str
    department_code: str
    examinations_total: int
    examinations_with_published_results: int
    published_result_records: int
    average_published_percentage: float | None = None


class DashboardTimetableSlot(BaseModel):
    day_of_week: int
    period_number: int
    starts_at: time
    ends_at: time
    room_name: str | None
    subject_code: str
    subject_name: str
    section_name: str


class StaffDashboardResponse(BaseModel):
    institution_id: str
    institution_name: str
    role: str
    scope_label: str
    metrics: list[DashboardMetric]
    departments: list[DashboardDepartment]
    department_insights: list[DashboardDepartmentInsight] = Field(default_factory=list)
    timetable_slots: list[DashboardTimetableSlot] = Field(default_factory=list)
    faculty_subject_insights: list[DashboardFacultySubjectInsight] = Field(default_factory=list)
    principal_academic_insights: list[DashboardPrincipalAcademicInsight] = Field(default_factory=list)
