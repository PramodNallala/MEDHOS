"""Platform institution governance contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class PlatformInstitutionResponse(BaseModel):
    id: str
    name: str
    slug: str
    status: str
    city: str | None
    state: str | None
    country: str | None
    created_at: datetime
    active_memberships: int = Field(ge=0)


class PlatformInstitutionStatusRequest(BaseModel):
    status: Literal["active", "suspended"]
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 5:
            raise ValueError("A meaningful reason of at least five characters is required")
        return cleaned
