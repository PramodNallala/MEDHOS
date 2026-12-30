from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api import dependencies


@pytest.mark.asyncio
async def test_non_admin_platform_access_is_recorded(monkeypatch):
    user = SimpleNamespace(id=uuid4(), email="staff@example.edu")
    session = SimpleNamespace(add=AsyncMock(), commit=AsyncMock())
    monkeypatch.setattr(dependencies.settings, "platform_admin_email_set", {"admin@example.edu"})

    with pytest.raises(HTTPException) as error:
        await dependencies.require_platform_admin(current_user=user, session=session)

    assert error.value.status_code == 403
    session.add.assert_called_once()
    event = session.add.call_args.args[0]
    assert event.actor_user_id == user.id
    assert event.event_type == "access_denied"
    assert event.outcome == "failure"
    assert event.reason == "Platform administrator permission required"
    session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_missing_institution_role_is_recorded():
    user = SimpleNamespace(id=uuid4())
    institution_id = uuid4()
    session = SimpleNamespace(scalar=AsyncMock(return_value=None), add=AsyncMock(), commit=AsyncMock())
    dependency = dependencies.require_institution_role("hod")

    with pytest.raises(HTTPException) as error:
        await dependency(institution_id=institution_id, current_user=user, session=session)

    assert error.value.status_code == 403
    session.add.assert_called_once()
    event = session.add.call_args.args[0]
    assert event.actor_user_id == user.id
    assert event.event_type == "access_denied"
    assert event.reason == "Institution role permission required"
    session.commit.assert_awaited_once()
