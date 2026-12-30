import pytest
from pydantic import ValidationError

from app.schemas.platform_security_evidence import PlatformSecurityEvidenceCreate


def test_security_evidence_accepts_valid_digest_and_normalizes_description():
    payload = PlatformSecurityEvidenceCreate(
        evidence_type="log_excerpt",
        description="  Authentication failure summary  ",
        source_reference="  monitoring/report-01  ",
        sha256_digest="A" * 64,
    )
    assert payload.description == "Authentication failure summary"
    assert payload.source_reference == "monitoring/report-01"
    assert payload.sha256_digest == "A" * 64


def test_security_evidence_rejects_invalid_digest():
    with pytest.raises(ValidationError):
        PlatformSecurityEvidenceCreate(
            evidence_type="other",
            description="A valid evidence description",
            sha256_digest="not-a-sha256",
        )


def test_security_evidence_rejects_unknown_type():
    with pytest.raises(ValidationError):
        PlatformSecurityEvidenceCreate(
            evidence_type="password_dump",
            description="A valid evidence description",
        )
