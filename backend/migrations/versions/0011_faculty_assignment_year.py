"""Scope faculty teaching assignments to an academic year."""
from alembic import op

revision = "0011_faculty_assignment_year"
down_revision = "0010_department_leadership"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("uq_faculty_subject_section", "faculty_assignments", type_="unique")
    op.create_unique_constraint(
        "uq_faculty_subject_section_year",
        "faculty_assignments",
        ["faculty_profile_id", "subject_id", "section_id", "academic_year_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_faculty_subject_section_year", "faculty_assignments", type_="unique")
    op.create_unique_constraint(
        "uq_faculty_subject_section",
        "faculty_assignments",
        ["faculty_profile_id", "subject_id", "section_id"],
    )
