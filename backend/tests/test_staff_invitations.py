from app.schemas.staff_invitation import StaffInvitationCreate
from app.services.staff_invitations import can_invite_role, hash_invitation_token


def test_invitation_tokens_are_hashed_deterministically():
    token = "a-long-random-token-value-that-is-not-stored"
    digest = hash_invitation_token(token)
    assert len(digest) == 64
    assert digest != token
    assert hash_invitation_token(token) == digest


def test_invitation_role_policy_prevents_privilege_escalation():
    assert can_invite_role("chairman", "principal")
    assert can_invite_role("principal", "hod")
    assert can_invite_role("institution_admin", "faculty")
    assert not can_invite_role("faculty", "principal")
    assert not can_invite_role("hod", "faculty")
    assert not can_invite_role("principal", "chairman")
    assert not can_invite_role("chairman", "chairman")


def test_invitation_request_normalizes_email_and_role():
    payload = StaffInvitationCreate(email=" STAFF@Example.com ", role=" HOD ")
    assert str(payload.email) == "staff@example.com"
    assert payload.role == "hod"


def test_invitation_request_rejects_chairman_self_assignment():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        StaffInvitationCreate(email="new@example.com", role="chairman")
