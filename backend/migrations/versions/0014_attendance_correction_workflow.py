"""Enforce one pending correction per attendance record and valid decisions."""
from alembic import op
import sqlalchemy as sa

revision = "0014_attendance_correction_workflow"
down_revision = "0013_timetable_slots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "uq_attendance_correction_pending_record",
        "attendance_corrections",
        ["attendance_record_id"],
        unique=True,
        postgresql_where=sa.text("decision = 'pending'"),
    )
    op.create_check_constraint(
        "ck_attendance_corrections_decision_valid",
        "attendance_corrections",
        "decision IN ('pending', 'approved', 'rejected')",
    )
    op.create_check_constraint(
        "ck_attendance_corrections_status_valid",
        "attendance_corrections",
        "previous_status IN ('present', 'absent', 'late', 'excused') "
        "AND requested_status IN ('present', 'absent', 'late', 'excused')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_attendance_corrections_status_valid", "attendance_corrections", type_="check")
    op.drop_constraint("ck_attendance_corrections_decision_valid", "attendance_corrections", type_="check")
    op.drop_index("uq_attendance_correction_pending_record", table_name="attendance_corrections")
