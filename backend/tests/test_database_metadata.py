from app.db.base import Base
from app import models  # noqa: F401


def test_initial_tenant_tables_are_registered() -> None:
    assert {"institutions", "users", "audit_logs"}.issubset(Base.metadata.tables)


def test_global_user_email_is_unique() -> None:
    user_table = Base.metadata.tables["users"]
    email_column = user_table.c.email
    assert email_column.unique is True
    assert email_column.index is True
    assert "institution_id" not in user_table.c


def test_institution_onboarding_columns_are_registered() -> None:
    institution_table = Base.metadata.tables["institutions"]
    expected = {"city", "state", "country", "website", "contact_email", "logo_url", "branding"}
    assert expected.issubset(institution_table.c.keys())
