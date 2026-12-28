import pytest
from fastapi import HTTPException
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


from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from app.api import platform_institutions
from app.schemas.platform_institution import PlatformInstitutionResponse


def test_platform_institution_response_is_a_minimal_directory_contract():
    item = PlatformInstitutionResponse(
        id=str(uuid4()),
        name="Example Institute",
        slug="example-institute",
        status="active",
        city="Hyderabad",
        state="Telangana",
        country="India",
        created_at=datetime.now(timezone.utc),
        active_memberships=125,
    )
    payload = item.model_dump()
    assert payload["active_memberships"] == 125
    assert "student_records" not in payload
    assert "billing_details" not in payload


@pytest.mark.asyncio
async def test_platform_institution_directory_returns_active_membership_totals():
    institution = SimpleNamespace(
        id=uuid4(),
        name="Example Institute",
        slug="example-institute",
        status="active",
        city="Hyderabad",
        state="Telangana",
        country="India",
        created_at=datetime.now(timezone.utc),
    )
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [(institution, 12)]))
    )
    result = await platform_institutions.list_platform_institutions(
        search="Example", status_filter="active", limit=10, offset=0,
        _admin=SimpleNamespace(id=uuid4()), session=session,
    )
    assert len(result) == 1
    assert result[0].active_memberships == 12
    assert result[0].name == "Example Institute"


@pytest.mark.asyncio
async def test_institution_suspension_preserves_memberships_and_records_reason(monkeypatch):
    institution = SimpleNamespace(
        id=uuid4(),
        name="Example Institute",
        slug="example-institute",
        status="active",
        city="Hyderabad",
        state="Telangana",
        country="India",
        created_at=datetime.now(timezone.utc),
    )
    admin = SimpleNamespace(id=uuid4())
    session = SimpleNamespace(
        scalar=AsyncMock(side_effect=[institution, 4]),
        commit=AsyncMock(),
        refresh=AsyncMock(),
    )
    audit_writer = AsyncMock()
    monkeypatch.setattr(platform_institutions, "record_audit_event", audit_writer)

    result = await platform_institutions.update_platform_institution_status(
        institution_id=institution.id,
        payload=PlatformInstitutionStatusRequest(
            status="suspended", reason="Temporary compliance review"
        ),
        admin=admin,
        session=session,
    )

    assert result.status == "suspended"
    assert result.active_memberships == 4
    assert institution.status == "suspended"
    session.commit.assert_awaited_once()
    audit_writer.assert_awaited_once()
    assert audit_writer.await_args.kwargs["action"] == "institution.suspended"
    assert audit_writer.await_args.kwargs["metadata"]["reason"] == "Temporary compliance review"


@pytest.mark.asyncio
async def test_institution_status_update_rejects_pending_institution(monkeypatch):
    institution = SimpleNamespace(id=uuid4(), status="pending_review")
    session = SimpleNamespace(
        scalar=AsyncMock(return_value=institution),
        commit=AsyncMock(),
    )
    with pytest.raises(HTTPException) as error:
        await platform_institutions.update_platform_institution_status(
            institution_id=institution.id,
            payload=PlatformInstitutionStatusRequest(
                status="suspended", reason="Compliance review"
            ),
            admin=SimpleNamespace(id=uuid4()),
            session=session,
        )
    assert getattr(error.value, "status_code", None) == 409
    session.commit.assert_not_awaited()
