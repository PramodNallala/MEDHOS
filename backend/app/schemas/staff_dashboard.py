"""Role-aware institution staff dashboard response contracts."""
from pydantic import BaseModel


class DashboardMetric(BaseModel):
    key: str
    label: str
    value: int
    description: str


class DashboardDepartment(BaseModel):
    id: str
    name: str
    code: str


class StaffDashboardResponse(BaseModel):
    institution_id: str
    institution_name: str
    role: str
    scope_label: str
    metrics: list[DashboardMetric]
    departments: list[DashboardDepartment]
