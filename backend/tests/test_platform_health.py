from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.platform_health import PlatformHealthResponse, ServiceHealthItem


def test_platform_health_response_reports_api_and_database():
    response = PlatformHealthResponse(
        status="healthy",
        checked_at=datetime.now(timezone.utc),
        services={
            "api": ServiceHealthItem(status="healthy", detail="Responded."),
            "database": ServiceHealthItem(status="healthy", detail="SELECT 1 succeeded."),
        },
    )
    assert response.status == "healthy"
    assert set(response.services) == {"api", "database"}


def test_platform_health_response_supports_degraded_database():
    response = PlatformHealthResponse(
        status="degraded",
        checked_at=datetime.now(timezone.utc),
        services={
            "api": ServiceHealthItem(status="healthy", detail="Responded."),
            "database": ServiceHealthItem(status="unavailable", detail="Check failed."),
        },
    )
    assert response.status == "degraded"
    assert response.services["database"].status == "unavailable"


def test_service_health_rejects_unknown_status():
    with pytest.raises(ValidationError):
        ServiceHealthItem(status="offline", detail="Unknown")
