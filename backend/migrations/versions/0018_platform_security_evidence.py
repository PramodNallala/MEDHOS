"""Add evidence metadata to security incident cases."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0018_platform_security_evidence"
down_revision = "0017_platform_security_incidents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_security_evidence",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_type", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source_reference", sa.String(length=500), nullable=True),
        sa.Column("sha256_digest", sa.String(length=64), nullable=True),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["incident_id"], ["platform_security_incidents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_platform_security_evidence_incident_id", "platform_security_evidence", ["incident_id"])


def downgrade() -> None:
    op.drop_index("ix_platform_security_evidence_incident_id", table_name="platform_security_evidence")
    op.drop_table("platform_security_evidence")
