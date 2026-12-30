"""Platform security incident contracts."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class PlatformSecurityIncidentCreate(BaseModel):
    title: str = Field(min_length=5, max_length=160)
    summary: str = Field(min_length=10, max_length=4000)
    severity: Literal["low", "medium", "high", "critical"] = "medium"

    @field_validator("title", "summary")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Text cannot be blank")
        return cleaned


class PlatformSecurityIncidentUpdate(BaseModel):
    severity: Literal["low", "medium", "high", "critical"] | None = None
    status: Literal["open", "investigating", "resolved"] | None = None
    investigation_notes: str | None = Field(default=None, min_length=3, max_length=8000)
    resolution: str | None = Field(default=None, min_length=5, max_length=4000)

    @field_validator("investigation_notes", "resolution")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        return " ".join(value.split()) if value is not None else None


class PlatformSecurityIncidentResponse(BaseModel):
    id: str
    title: str
    summary: str
    severity: str
    status: str
    investigation_notes: str | None
    resolution: str | None
    created_at: datetime
    updated_at: datetime
