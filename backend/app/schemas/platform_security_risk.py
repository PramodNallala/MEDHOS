"""Platform security risk summary response contracts."""

from datetime import datetime

from pydantic import BaseModel


class PlatformSecurityRiskResponse(BaseModel):
    """Aggregate failed-login indicators without exposing account identifiers."""

    failed_logins_24h: int
    failed_logins_15m: int
    unknown_account_failures_24h: int
    alert_threshold: int
    alert_active: bool
    latest_failure_at: datetime | None
