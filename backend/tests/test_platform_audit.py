from datetime import datetime, timezone

from app.schemas.audit import PlatformAuditEventResponse


def test_platform_audit_event_response_exposes_minimal_summary_only():
    event = PlatformAuditEventResponse(
        id="event-1",
        institution_name="Example University",
        action="attendance_session_locked",
        resource_type="attendance_session",
        created_at=datetime.now(timezone.utc),
    )
    assert event.institution_name == "Example University"
    assert event.action == "attendance_session_locked"
    assert "actor_user_id" not in event.model_dump()
    assert "event_metadata" not in event.model_dump()


def test_platform_audit_event_response_requires_event_identity():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        PlatformAuditEventResponse(
            institution_name="Example University",
            action="reviewed",
            resource_type="institution",
            created_at=datetime.now(timezone.utc),
        )


def test_platform_audit_event_exposes_governance_reason_without_raw_metadata():
    event = PlatformAuditEventResponse(
        id="event-2",
        institution_name="Example University",
        action="institution.suspended",
        resource_type="institution",
        reason="Temporary compliance review",
        created_at=datetime.now(timezone.utc),
    )
    payload = event.model_dump()
    assert payload["reason"] == "Temporary compliance review"
    assert "event_metadata" not in payload
    assert "actor_user_id" not in payload
