"""Security evidence metadata contracts."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class PlatformSecurityEvidenceCreate(BaseModel):
    evidence_type: Literal["audit_record", "log_excerpt", "screenshot_reference", "configuration", "other"]
    description: str = Field(min_length=8, max_length=2000)
    source_reference: str | None = Field(default=None, max_length=500)
    sha256_digest: str | None = Field(default=None, pattern="^[a-fA-F0-9]{64}$")

    @field_validator("description", "source_reference")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return " ".join(value.split()) if value is not None else None


class PlatformSecurityEvidenceResponse(BaseModel):
    id: str
    incident_id: str
    evidence_type: str
    description: str
    source_reference: str | None
    sha256_digest: str | None
    created_at: datetime
