"""Platform account governance contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class PlatformUserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    status: str
    created_at: datetime


class PlatformUserStatusRequest(BaseModel):
    status: Literal["active", "suspended"]
    reason: str = Field(min_length=5, max_length=500)
