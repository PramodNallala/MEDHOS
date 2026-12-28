"""Platform service health response contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ServiceHealthItem(BaseModel):
    status: Literal["healthy", "unavailable"]
    detail: str


class PlatformHealthResponse(BaseModel):
    status: Literal["healthy", "degraded"]
    checked_at: datetime
    services: dict[str, ServiceHealthItem]
