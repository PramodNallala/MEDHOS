from datetime import datetime, timezone

from app.schemas.platform_security_risk import PlatformSecurityRiskResponse


def test_platform_security_risk_response_reports_aggregate_only():
    result = PlatformSecurityRiskResponse(
        failed_logins_24h=9,
        failed_logins_15m=5,
        unknown_account_failures_24h=2,
        alert_threshold=5,
        alert_active=True,
        latest_failure_at=datetime.now(timezone.utc),
    )
    payload = result.model_dump()
    assert payload["alert_active"] is True
    assert payload["failed_logins_15m"] == 5
    assert "actor_user_id" not in payload
    assert "email" not in payload
    assert "ip_address" not in payload


def test_platform_security_risk_response_allows_no_recent_failures():
    result = PlatformSecurityRiskResponse(
        failed_logins_24h=0,
        failed_logins_15m=0,
        unknown_account_failures_24h=0,
        alert_threshold=5,
        alert_active=False,
        latest_failure_at=None,
    )
    assert result.latest_failure_at is None
    assert result.alert_active is False
