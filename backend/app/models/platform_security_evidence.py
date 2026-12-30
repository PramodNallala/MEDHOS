"""Immutable evidence metadata attached to platform security incidents."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class PlatformSecurityEvidence(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "platform_security_evidence"

    incident_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("platform_security_incidents.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    evidence_type: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sha256_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recorded_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
