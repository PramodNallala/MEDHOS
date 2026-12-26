from app.schemas.institution import PlatformOverviewResponse


def test_platform_overview_contract_exposes_only_non_negative_aggregate_counts():
    overview = PlatformOverviewResponse(
        institutions_total=12,
        institutions_active=8,
        institutions_pending=3,
        institutions_rejected=1,
        users_total=420,
        users_active=398,
        active_memberships=510,
    )
    assert overview.institutions_total == 12
    assert overview.institutions_active + overview.institutions_pending + overview.institutions_rejected == 12
    assert overview.users_active <= overview.users_total
    assert overview.active_memberships == 510


def test_platform_overview_contract_rejects_negative_counts():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        PlatformOverviewResponse(
            institutions_total=-1,
            institutions_active=0,
            institutions_pending=0,
            institutions_rejected=0,
            users_total=0,
            users_active=0,
            active_memberships=0,
        )
