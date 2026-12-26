"""Faculty, attendance, examination and result foundations; normalize academic dates."""

from alembic import op
import sqlalchemy as sa

revision = "0003_academic_ops"
down_revision = "0002_global_academics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("academic_years", "starts_on", type_=sa.Date(), postgresql_using="starts_on::date")
    op.alter_column("academic_years", "ends_on", type_=sa.Date(), postgresql_using="ends_on::date")
    op.alter_column("student_profiles", "date_of_birth", type_=sa.Date(), postgresql_using="date_of_birth::date")

    op.create_table(
        "faculty_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("employee_number", sa.String(50), nullable=False),
        sa.Column("designation", sa.String(100)),
        sa.Column("specialization", sa.String(160)),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "user_id", name="uq_faculty_institution_user"),
        sa.UniqueConstraint("institution_id", "employee_number", name="uq_faculty_employee_number"),
    )
    op.create_index("ix_faculty_profiles_institution_id", "faculty_profiles", ["institution_id"])
    op.create_index("ix_faculty_profiles_user_id", "faculty_profiles", ["user_id"])

    op.create_table(
        "subjects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("program_id", sa.Uuid(), sa.ForeignKey("programs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("credits", sa.Numeric(4, 1), nullable=False, server_default="0"),
        sa.Column("subject_type", sa.String(30), nullable=False, server_default="theory"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "code", name="uq_subject_institution_code"),
    )
    op.create_index("ix_subjects_institution_id", "subjects", ["institution_id"])
    op.create_index("ix_subjects_program_id", "subjects", ["program_id"])

    op.create_table(
        "faculty_assignments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("faculty_profile_id", sa.Uuid(), sa.ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("section_id", sa.Uuid(), sa.ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assignment_role", sa.String(30), nullable=False, server_default="subject_faculty"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("faculty_profile_id", "subject_id", "section_id", name="uq_faculty_subject_section"),
    )
    for col in ("faculty_profile_id", "subject_id", "section_id", "academic_year_id"):
        op.create_index(f"ix_faculty_assignments_{col}", "faculty_assignments", [col])

    op.create_table(
        "section_mentor_assignments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("section_id", sa.Uuid(), sa.ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("faculty_profile_id", sa.Uuid(), sa.ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assignment_role", sa.String(30), nullable=False, server_default="mentor"),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    for col in ("section_id", "faculty_profile_id", "academic_year_id"):
        op.create_index(f"ix_section_mentor_assignments_{col}", "section_mentor_assignments", [col])

    op.create_table(
        "attendance_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("section_id", sa.Uuid(), sa.ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("faculty_profile_id", sa.Uuid(), sa.ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("period_number", sa.Integer(), nullable=False),
        sa.Column("topic", sa.String(240)),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("locked_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("section_id", "subject_id", "session_date", "period_number", name="uq_attendance_section_subject_slot"),
        sa.CheckConstraint("period_number > 0", name="ck_attendance_sessions_period_number_positive"),
    )
    for col in ("institution_id", "section_id", "subject_id", "faculty_profile_id", "session_date"):
        op.create_index(f"ix_attendance_sessions_{col}", "attendance_sessions", [col])

    op.create_table(
        "attendance_records",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("attendance_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_enrollment_id", sa.Uuid(), sa.ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("marked_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("marked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("session_id", "student_enrollment_id", name="uq_attendance_session_student"),
        sa.CheckConstraint("status IN ('present', 'absent', 'late', 'excused')", name="ck_attendance_records_attendance_status_valid"),
    )
    op.create_index("ix_attendance_records_session_id", "attendance_records", ["session_id"])
    op.create_index("ix_attendance_records_student_enrollment_id", "attendance_records", ["student_enrollment_id"])

    op.create_table(
        "attendance_corrections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("attendance_record_id", sa.Uuid(), sa.ForeignKey("attendance_records.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("requested_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("reviewed_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT")),
        sa.Column("previous_status", sa.String(16), nullable=False),
        sa.Column("requested_status", sa.String(16), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("review_note", sa.Text()),
        sa.Column("decision", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_attendance_corrections_attendance_record_id", "attendance_corrections", ["attendance_record_id"])

    op.create_table(
        "examinations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("section_id", sa.Uuid(), sa.ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("exam_type", sa.String(40), nullable=False),
        sa.Column("exam_date", sa.Date(), nullable=False),
        sa.Column("maximum_marks", sa.Numeric(8, 2), nullable=False),
        sa.Column("weight_percent", sa.Numeric(5, 2), nullable=False, server_default="100"),
        sa.Column("status", sa.String(24), nullable=False, server_default="scheduled"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("maximum_marks > 0", name="ck_examinations_maximum_marks_positive"),
    )
    for col in ("institution_id", "subject_id", "section_id", "academic_year_id"):
        op.create_index(f"ix_examinations_{col}", "examinations", [col])

    op.create_table(
        "examination_results",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("examination_id", sa.Uuid(), sa.ForeignKey("examinations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("student_enrollment_id", sa.Uuid(), sa.ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("marks_obtained", sa.Numeric(8, 2), nullable=False),
        sa.Column("grade", sa.String(8)),
        sa.Column("remarks", sa.String(500)),
        sa.Column("evaluated_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("published", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("examination_id", "student_enrollment_id", name="uq_exam_result_student"),
        sa.CheckConstraint("marks_obtained >= 0", name="ck_examination_results_marks_nonnegative"),
    )
    op.create_index("ix_examination_results_examination_id", "examination_results", ["examination_id"])
    op.create_index("ix_examination_results_student_enrollment_id", "examination_results", ["student_enrollment_id"])


def downgrade() -> None:
    op.drop_table("examination_results")
    op.drop_table("examinations")
    op.drop_table("attendance_corrections")
    op.drop_table("attendance_records")
    op.drop_table("attendance_sessions")
    op.drop_table("section_mentor_assignments")
    op.drop_table("faculty_assignments")
    op.drop_table("subjects")
    op.drop_table("faculty_profiles")
    op.alter_column("student_profiles", "date_of_birth", type_=sa.String(10), postgresql_using="date_of_birth::text")
    op.alter_column("academic_years", "ends_on", type_=sa.String(10), postgresql_using="ends_on::text")
    op.alter_column("academic_years", "starts_on", type_=sa.String(10), postgresql_using="starts_on::text")
