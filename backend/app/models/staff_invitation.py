"""Single-use, expiring invitations for institution staff roles."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, and_
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class StaffInvitation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "staff_invitations"
    __table_args__ = (
        Index(
            "uq_staff_invitation_pending_identity",
            "institution_id", "email", "role",
            unique=True,
            postgresql_where=and_(
                mapped_column("accepted_at").is_(None),
                mapped_column("revoked_at").is_(None),
            ),
        ),
    )

    institution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(40), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    invited_by_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
