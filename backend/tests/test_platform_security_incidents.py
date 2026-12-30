from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.platform_security_incident import (
    PlatformSecurityIncidentCreate,
    PlatformSecurityIncidentResponse,
    PlatformSecurityIncidentUpdate,
)


def test_incident_create_normalizes_text_and_defaults_severity():
    payload = PlatformSecurityIncidentCreate(
        title="  Repeated login failures  ",
        summary="  Multiple failed sign-ins exceeded the monitoring threshold.  ",
    )
    assert payload.title == "Repeated login failures"
    assert payload.severity == "medium"


def test_incident_create_rejects_blank_or_invalid_severity():
    with pytest.raises(ValidationError):
        PlatformSecurityIncidentCreate(title="     ", summary="A sufficiently long summary")
    with pytest.raises(ValidationError):
        PlatformSecurityIncidentCreate(
            title="Suspicious access pattern",
            summary="A sufficiently long summary",
            severity="urgent",
        )


def test_incident_update_contract_supports_investigation_and_resolution():
    payload = PlatformSecurityIncidentUpdate(
        status="resolved",
        investigation_notes="Reviewed aggregate authentication telemetry.",
        resolution="Rotated affected credentials and reviewed access policy.",
    )
    assert payload.status == "resolved"
    assert payload.resolution.startswith("Rotated")


def test_incident_response_does_not_expose_admin_identifiers():
    result = PlatformSecurityIncidentResponse(
        id="incident-1",
        title="Repeated login failures",
        summary="Multiple failed sign-ins exceeded the monitoring threshold.",
        severity="high",
        status="investigating",
        investigation_notes=None,
        resolution=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    payload = result.model_dump()
    assert "created_by_user_id" not in payload
    assert "updated_by_user_id" not in payload
    assert "password" not in payload
