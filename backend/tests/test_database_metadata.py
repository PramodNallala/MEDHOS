from app.db.base import Base
from app import models  # noqa: F401


def test_initial_tenant_tables_are_registered() -> None:
    assert {"institutions", "users", "audit_logs"}.issubset(Base.metadata.tables)


def test_user_email_is_unique_per_institution() -> None:
    user_table = Base.metadata.tables["users"]
    constraints = [
        constraint
        for constraint in user_table.constraints
        if getattr(constraint, "name", None) == "uq_users_institution_email"
    ]
    assert len(constraints) == 1
