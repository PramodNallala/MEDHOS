"""Add disaster recovery plans and exercise register."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0019_platform_recovery_register"
down_revision = "0018_platform_security_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_recovery_plans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("rpo_minutes", sa.Integer(), nullable=False),
        sa.Column("rto_minutes", sa.Integer(), nullable=False),
        sa.Column("backup_strategy", sa.Text(), nullable=False),
        sa.Column("restore_procedure", sa.Text(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="draft"),
        sa.Column("next_exercise_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_platform_recovery_plans_status", "platform_recovery_plans", ["status"])
    op.create_table(
        "platform_recovery_exercises",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("plan_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("exercise_type", sa.String(32), nullable=False),
        sa.Column("outcome", sa.String(16), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["platform_recovery_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_platform_recovery_exercises_plan_id", "platform_recovery_exercises", ["plan_id"])


def downgrade() -> None:
    op.drop_index("ix_platform_recovery_exercises_plan_id", table_name="platform_recovery_exercises")
    op.drop_table("platform_recovery_exercises")
    op.drop_index("ix_platform_recovery_plans_status", table_name="platform_recovery_plans")
    op.drop_table("platform_recovery_plans")
