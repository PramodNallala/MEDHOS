from datetime import datetime, timezone

from app.schemas.audit import PlatformSecurityEventResponse


def test_platform_security_event_response_is_sanitized():
    event = PlatformSecurityEventResponse(
        id="event-1",
        event_type="login",
        outcome="failure",
        created_at=datetime.now(timezone.utc),
    )
    payload = event.model_dump()
    assert payload["event_type"] == "login"
    assert payload["outcome"] == "failure"
    assert "actor_user_id" not in payload
    assert "email" not in payload
    assert "ip_address" not in payload
    assert "metadata" not in payload


def test_platform_security_event_response_requires_outcome():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        PlatformSecurityEventResponse(
            id="event-1",
            event_type="login",
            created_at=datetime.now(timezone.utc),
        )
