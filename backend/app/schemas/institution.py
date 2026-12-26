"""Institution onboarding and public directory contracts."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, field_validator


class InstitutionRegistrationRequest(BaseModel):
    name: str = Field(min_length=3, max_length=200)
    slug: str = Field(min_length=3, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    city: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default="India", max_length=120)
    website: HttpUrl | None = None
    contact_email: EmailStr | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 3:
            raise ValueError("Institution name must contain at least three characters")
        return cleaned

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value: str) -> str:
        return value.strip().lower()


class InstitutionRegistrationResponse(BaseModel):
    id: str
    name: str
    slug: str
    status: str
    membership_status: str
    message: str


class InstitutionDirectoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    slug: str
    city: str | None
    state: str | None
    country: str | None
    logo_url: str | None


class InstitutionDirectoryResponse(BaseModel):
    items: list[InstitutionDirectoryItem]
    limit: int
    offset: int


class InstitutionReviewRequest(BaseModel):
    decision: Literal["approve", "reject"]
    reason: str = Field(min_length=5, max_length=1000)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 5:
            raise ValueError("A review reason of at least five characters is required")
        return cleaned


class InstitutionReviewResponse(BaseModel):
    id: str
    name: str
    status: str
    owner_membership_status: str
    message: str


class PlatformOverviewResponse(BaseModel):
    """Aggregate, non-identifying platform governance indicators."""

    institutions_total: int = Field(ge=0)
    institutions_active: int = Field(ge=0)
    institutions_pending: int = Field(ge=0)
    institutions_rejected: int = Field(ge=0)
    users_total: int = Field(ge=0)
    users_active: int = Field(ge=0)
    active_memberships: int = Field(ge=0)
