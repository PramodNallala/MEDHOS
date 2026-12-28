"""Create platform authentication security events."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0015_platform_security_events"
down_revision = "0014_attendance_correction_workflow"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_security_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("outcome", sa.String(length=24), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.func.now(), nullable=False,
        ),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_platform_security_events"),
        sa.CheckConstraint(
            "outcome IN ('success', 'failure')",
            name="ck_platform_security_events_outcome_valid",
        ),
    )
    op.create_index(
        "ix_platform_security_events_actor_user_id",
        "platform_security_events", ["actor_user_id"],
    )
    op.create_index(
        "ix_platform_security_events_event_type",
        "platform_security_events", ["event_type"],
    )
    op.create_index(
        "ix_platform_security_events_created_at",
        "platform_security_events", ["created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_platform_security_events_created_at", table_name="platform_security_events")
    op.drop_index("ix_platform_security_events_event_type", table_name="platform_security_events")
    op.drop_index("ix_platform_security_events_actor_user_id", table_name="platform_security_events")
    op.drop_table("platform_security_events")
