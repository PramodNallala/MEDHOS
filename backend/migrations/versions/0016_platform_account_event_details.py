"""Add account governance targets and reasons to platform events."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0016_platform_account_event_details"
down_revision = "0015_platform_security_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "platform_security_events",
        sa.Column("target_user_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "platform_security_events",
        sa.Column("reason", sa.String(length=500), nullable=True),
    )
    op.create_foreign_key(
        "fk_platform_security_events_target_user_id_users",
        "platform_security_events",
        "users",
        ["target_user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_platform_security_events_target_user_id",
        "platform_security_events",
        ["target_user_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_platform_security_events_target_user_id",
        table_name="platform_security_events",
    )
    op.drop_constraint(
        "fk_platform_security_events_target_user_id_users",
        "platform_security_events",
        type_="foreignkey",
    )
    op.drop_column("platform_security_events", "reason")
    op.drop_column("platform_security_events", "target_user_id")
