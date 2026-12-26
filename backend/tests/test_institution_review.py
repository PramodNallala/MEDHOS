from pydantic import ValidationError
import pytest

from app.core.config import Settings
from app.schemas.institution import InstitutionReviewRequest


def test_platform_admin_allowlist_normalizes_and_ignores_empty_entries():
    settings = Settings(
        platform_admin_emails=" Ops@medhos.example, ,SECURITY@medhos.example "
    )
    assert settings.platform_admin_email_set == {
        "ops@medhos.example",
        "security@medhos.example",
    }


def test_empty_platform_admin_allowlist_disables_admins():
    settings = Settings(platform_admin_emails="")
    assert settings.platform_admin_email_set == set()


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_review_request_accepts_only_explicit_decisions(decision):
    request = InstitutionReviewRequest(decision=decision, reason="Verified official details")
    assert request.decision == decision
    assert request.reason == "Verified official details"


def test_review_request_rejects_unknown_decision():
    with pytest.raises(ValidationError):
        InstitutionReviewRequest(decision="activate", reason="Looks fine")


def test_review_request_requires_a_meaningful_reason():
    with pytest.raises(ValidationError):
        InstitutionReviewRequest(decision="approve", reason="  ")
