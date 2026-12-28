import pytest
from pydantic import ValidationError

from app.schemas.platform_institution import PlatformInstitutionStatusRequest


def test_platform_institution_status_accepts_lifecycle_states():
    assert PlatformInstitutionStatusRequest(
        status="suspended", reason="Temporary compliance review"
    ).status == "suspended"
    assert PlatformInstitutionStatusRequest(
        status="active", reason="Compliance review completed"
    ).status == "active"


def test_platform_institution_status_rejects_pending_review_transition():
    with pytest.raises(ValidationError):
        PlatformInstitutionStatusRequest(
            status="pending_review", reason="Approve this institution"
        )


def test_platform_institution_status_requires_meaningful_reason():
    with pytest.raises(ValidationError):
        PlatformInstitutionStatusRequest(status="suspended", reason="   ")
