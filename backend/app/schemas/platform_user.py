"""Platform account governance contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class PlatformUserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    status: str
    created_at: datetime


class PlatformUserStatusRequest(BaseModel):
    status: Literal["active", "suspended"]
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 5:
            raise ValueError("A meaningful reason of at least five characters is required")
        return cleaned
