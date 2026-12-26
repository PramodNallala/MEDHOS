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
