"""Create platform security incident case records."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0017_platform_security_incidents"
down_revision = "0016_platform_account_event_details"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_security_incidents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=24), server_default="open", nullable=False),
        sa.Column("investigation_notes", sa.Text(), nullable=True),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_platform_security_incidents_severity", "platform_security_incidents", ["severity"])
    op.create_index("ix_platform_security_incidents_status", "platform_security_incidents", ["status"])


def downgrade() -> None:
    op.drop_index("ix_platform_security_incidents_status", table_name="platform_security_incidents")
    op.drop_index("ix_platform_security_incidents_severity", table_name="platform_security_incidents")
    op.drop_table("platform_security_incidents")
