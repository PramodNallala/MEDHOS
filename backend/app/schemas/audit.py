"""Audit API response contracts."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AuditEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    institution_id: str
    actor_user_id: str | None
    action: str
    resource_type: str
    resource_id: str | None
    event_metadata: dict[str, Any]
    created_at: datetime


class PlatformAuditEventResponse(BaseModel):
    """Minimal platform audit feed; excludes actor identifiers and arbitrary metadata."""

    id: str
    institution_name: str
    action: str
    resource_type: str
    created_at: datetime


class PlatformSecurityEventResponse(BaseModel):
    """Sanitized authentication event for the platform security console."""

    id: str
    event_type: str
    outcome: str
    reason: str | None = None
    created_at: datetimeclass PlatformAuditEventResponse(BaseModel):
    """Minimal platform audit feed; excludes actor identifiers and arbitrary metadata."""

    id: str
    institution_name: str
    action: str
    resource_type: str
    reason: str | None = None
    created_at: datetime
