"""Contracts for secure staff invitations."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


INVITABLE_STAFF_ROLES = {"faculty", "hod", "principal"}


class StaffInvitationCreate(BaseModel):
    email: EmailStr
    role: str = Field(min_length=1, max_length=40)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        role = value.strip().lower()
        if role not in INVITABLE_STAFF_ROLES:
            raise ValueError("Role must be faculty, hod, or principal. Chairman access is provisioned separately by a platform administrator.")
        return role


class PlatformChairmanInvitationCreate(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class StaffInvitationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    institution_id: UUID
    email: str
    role: str
    expires_at: datetime
    accepted_at: datetime | None
    revoked_at: datetime | None


class StaffInvitationCreated(StaffInvitationRead):
    invitation_token: str
    delivery_status: str = "manual_delivery_required"


class StaffInvitationAccept(BaseModel):
    token: str = Field(min_length=32, max_length=200)


class StaffInvitationAccepted(BaseModel):
    institution_id: UUID
    role: str
    membership_status: str
