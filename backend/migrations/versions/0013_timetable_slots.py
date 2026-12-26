"""Create institution-scoped timetable slots with clash-prevention indexes."""
from alembic import op
import sqlalchemy as sa

revision = "0013_timetable_slots"
down_revision = "0012_section_mentor_assignment_guard"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "timetable_slots",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("section_id", sa.Uuid(), sa.ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("faculty_profile_id", sa.Uuid(), sa.ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("day_of_week", sa.Integer(), nullable=False),
        sa.Column("period_number", sa.Integer(), nullable=False),
        sa.Column("starts_at", sa.Time(), nullable=False),
        sa.Column("ends_at", sa.Time(), nullable=False),
        sa.Column("room_name", sa.String(80)),
        sa.Column("status", sa.String(20), nullable=False, server_default="scheduled"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("day_of_week BETWEEN 1 AND 7", name="ck_timetable_slots_timetable_day_of_week_valid"),
        sa.CheckConstraint("period_number > 0", name="ck_timetable_slots_timetable_period_number_positive"),
        sa.CheckConstraint("ends_at > starts_at", name="ck_timetable_slots_timetable_time_range_valid"),
    )
    for col in ("institution_id", "academic_year_id", "section_id", "subject_id", "faculty_profile_id"):
        op.create_index(f"ix_timetable_slots_{col}", "timetable_slots", [col])
    op.create_index(
        "uq_timetable_section_slot_active", "timetable_slots",
        ["section_id", "academic_year_id", "day_of_week", "period_number"],
        unique=True, postgresql_where=sa.text("status = 'scheduled'"),
    )
    op.create_index(
        "uq_timetable_faculty_slot_active", "timetable_slots",
        ["faculty_profile_id", "academic_year_id", "day_of_week", "period_number"],
        unique=True, postgresql_where=sa.text("status = 'scheduled'"),
    )
    op.create_index(
        "uq_timetable_room_slot_active", "timetable_slots",
        ["institution_id", "room_name", "academic_year_id", "day_of_week", "period_number"],
        unique=True, postgresql_where=sa.text("status = 'scheduled' AND room_name IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_table("timetable_slots")
