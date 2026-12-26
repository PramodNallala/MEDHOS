"""Create institution-scoped department head assignment history."""
from alembic import op
import sqlalchemy as sa

revision = "0010_department_leadership"
down_revision = "0009_staff_invitations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "department_head_assignments",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("faculty_profile_id", sa.Uuid(), sa.ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_department_head_assignments_department_id", "department_head_assignments", ["department_id"])
    op.create_index("ix_department_head_assignments_faculty_profile_id", "department_head_assignments", ["faculty_profile_id"])
    op.create_index(
        "uq_department_active_head",
        "department_head_assignments",
        ["department_id"],
        unique=True,
        postgresql_where=sa.text("ends_on IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_department_active_head", table_name="department_head_assignments")
    op.drop_index("ix_department_head_assignments_faculty_profile_id", table_name="department_head_assignments")
    op.drop_index("ix_department_head_assignments_department_id", table_name="department_head_assignments")
    op.drop_table("department_head_assignments")
