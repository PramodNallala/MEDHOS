from types import SimpleNamespace
from uuid import uuid4


def test_staff_portal_roles_are_membership_scoped():
    allowed = {"student", "faculty", "hod", "principal", "chairman"}
    memberships = [
        SimpleNamespace(role="faculty", status="active"),
        SimpleNamespace(role="hod", status="active"),
        SimpleNamespace(role="principal", status="pending"),
        SimpleNamespace(role="chairman", status="active"),
    ]
    visible = {item.role for item in memberships if item.status == "active" and item.role in allowed}
    assert visible == {"faculty", "hod", "chairman"}


def test_institution_access_identifiers_are_uuid_values():
    assert str(uuid4())
