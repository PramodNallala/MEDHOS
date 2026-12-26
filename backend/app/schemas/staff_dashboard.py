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
    timetable_slots: list[DashboardTimetableSlot] = Field(default_factory=list)
