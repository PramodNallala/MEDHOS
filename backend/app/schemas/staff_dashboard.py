"""Role-aware institution staff dashboard response contracts."""
from datetime import time\n\nfrom pydantic import BaseModel, Field


class DashboardMetric(BaseModel):
    key: str
    label: str
    value: int
    description: str


class DashboardDepartment(BaseModel):
    id: str
    name: str
    code: str


class DashboardTimetableSlot(BaseModel):\n    day_of_week: int\n    period_number: int\n    starts_at: time\n    ends_at: time\n    room_name: str | None\n    subject_code: str\n    subject_name: str\n    section_name: str\n\n\nclass StaffDashboardResponse(BaseModel):
    institution_id: str
    institution_name: str
    role: str
    scope_label: str
    metrics: list[DashboardMetric]
    departments: list[DashboardDepartment]
    timetable_slots: list[DashboardTimetableSlot] = Field(default_factory=list)
