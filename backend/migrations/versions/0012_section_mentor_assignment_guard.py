"""Enforce one active mentor or class-in-charge assignment per section/year."""
from alembic import op
import sqlalchemy as sa

revision = "0012_section_mentor_assignment_guard"
down_revision = "0011_faculty_assignment_year"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "uq_section_active_mentor_role",
        "section_mentor_assignments",
        ["section_id", "academic_year_id", "assignment_role"],
        unique=True,
        postgresql_where=sa.text("ends_on IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_section_active_mentor_role", table_name="section_mentor_assignments")
