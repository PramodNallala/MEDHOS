from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.platform_user import PlatformUserResponse, PlatformUserStatusRequest


def test_platform_user_response_contains_only_governance_fields():
    user = PlatformUserResponse(
        id="user-1",
        email="student@example.edu",
        full_name="Example Student",
        status="active",
        created_at=datetime.now(timezone.utc),
    )
    payload = user.model_dump()
    assert payload["status"] == "active"
    assert "password_hash" not in payload
    assert "password" not in payload
    assert "phone" not in payload


def test_platform_user_status_requires_a_reason():
    with pytest.raises(ValidationError):
        PlatformUserStatusRequest(status="suspended", reason="no")


def test_platform_user_status_only_allows_active_or_suspended():
    with pytest.raises(ValidationError):
        PlatformUserStatusRequest(status="deleted", reason="Policy violation")


def test_platform_user_status_request_preserves_audit_reason():
    request = PlatformUserStatusRequest(
        status="suspended",
        reason="Repeated abuse of platform access policy",
    )
    assert request.reason.startswith("Repeated abuse")


def test_platform_user_status_request_rejects_blank_reason():
    with pytest.raises(ValidationError):
        PlatformUserStatusRequest(status="active", reason="     ")
