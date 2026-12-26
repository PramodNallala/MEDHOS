"""Department-level academic leadership assignments."""
import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DepartmentHeadAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "department_head_assignments"
    __table_args__ = (
        Index(
            "uq_department_active_head",
            "department_id",
            unique=True,
            postgresql_where=text("ends_on IS NULL"),
        ),
    )

    department_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    faculty_profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
