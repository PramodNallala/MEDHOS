"""Global accounts, institution memberships, academic structure and learning projects."""

from alembic import op
import sqlalchemy as sa

revision = "0002_global_academics"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Preserve existing institution-scoped users as memberships before globalizing identity.
    op.create_table(
        "institution_memberships",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(40), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "user_id", name="uq_membership_institution_user"),
    )
    op.create_index("ix_institution_memberships_institution_id", "institution_memberships", ["institution_id"])
    op.create_index("ix_institution_memberships_user_id", "institution_memberships", ["user_id"])
    op.execute("""
        INSERT INTO institution_memberships
            (id, institution_id, user_id, role, status, created_at, updated_at)
        SELECT gen_random_uuid(), institution_id, id, role, status, created_at, updated_at
        FROM users
    """)
    op.drop_constraint("fk_users_institution_id_institutions", "users", type_="foreignkey")
    op.drop_constraint("uq_users_institution_email", "users", type_="unique")
    op.drop_index("ix_users_institution_id", table_name="users")
    op.drop_column("users", "institution_id")
    op.drop_column("users", "role")
    op.create_unique_constraint("uq_users_email", "users", ["email"])

    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("code", sa.String(30), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "code", name="uq_department_institution_code"),
    )
    op.create_index("ix_departments_institution_id", "departments", ["institution_id"])

    op.create_table(
        "programs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("code", sa.String(30), nullable=False),
        sa.Column("duration_years", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("department_id", "code", name="uq_program_department_code"),
    )
    op.create_index("ix_programs_department_id", "programs", ["department_id"])

    op.create_table(
        "academic_years",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(30), nullable=False),
        sa.Column("starts_on", sa.String(10), nullable=False),
        sa.Column("ends_on", sa.String(10), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="planned"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "name", name="uq_academic_year_institution_name"),
    )
    op.create_index("ix_academic_years_institution_id", "academic_years", ["institution_id"])

    op.create_table(
        "semesters",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("program_id", sa.Uuid(), sa.ForeignKey("programs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("program_id", "academic_year_id", "number", name="uq_semester_program_year_number"),
    )
    op.create_index("ix_semesters_program_id", "semesters", ["program_id"])
    op.create_index("ix_semesters_academic_year_id", "semesters", ["academic_year_id"])

    op.create_table(
        "sections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("semester_id", sa.Uuid(), sa.ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(40), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("semester_id", "name", name="uq_section_semester_name"),
    )
    op.create_index("ix_sections_semester_id", "sections", ["semester_id"])

    op.create_table(
        "student_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("date_of_birth", sa.String(10), nullable=True),
        sa.Column("phone_number", sa.String(30), nullable=True),
        sa.Column("profile_visibility", sa.String(20), nullable=False, server_default="private"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "student_enrollments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_profile_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("program_id", sa.Uuid(), sa.ForeignKey("programs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("section_id", sa.Uuid(), sa.ForeignKey("sections.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("student_number", sa.String(50), nullable=False),
        sa.Column("enrollment_status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "student_number", name="uq_enrollment_institution_student_number"),
    )
    for table in ("student_enrollments",):
        for col in ("student_profile_id", "institution_id", "program_id", "academic_year_id", "section_id"):
            op.create_index(f"ix_{table}_{col}", table, [col])

    op.create_table(
        "learning_courses",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("creator_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(220), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("difficulty", sa.String(30), nullable=False, server_default="beginner"),
        sa.Column("visibility", sa.String(20), nullable=False, server_default="public"),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_learning_courses_creator_user_id", "learning_courses", ["creator_user_id"])

    op.create_table(
        "course_enrollments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("course_id", sa.Uuid(), sa.ForeignKey("learning_courses.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(24), nullable=False, server_default="enrolled"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("course_id", "user_id", name="uq_course_enrollment_user"),
    )
    op.create_index("ix_course_enrollments_course_id", "course_enrollments", ["course_id"])
    op.create_index("ix_course_enrollments_user_id", "course_enrollments", ["user_id"])

    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("project_type", sa.String(30), nullable=False, server_default="personal"),
        sa.Column("visibility", sa.String(20), nullable=False, server_default="public"),
        sa.Column("status", sa.String(24), nullable=False, server_default="idea"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_projects_owner_user_id", "projects", ["owner_user_id"])
    op.create_index("ix_projects_institution_id", "projects", ["institution_id"])

    op.create_table(
        "project_participants",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(40), nullable=False, server_default="member"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_project_participants_project_id", "project_participants", ["project_id"])
    op.create_index("ix_project_participants_user_id", "project_participants", ["user_id"])


def downgrade() -> None:
    # Restore the legacy institution_id and role columns before removing memberships.
    op.add_column("users", sa.Column("institution_id", sa.Uuid(), nullable=True))
    op.add_column("users", sa.Column("role", sa.String(40), nullable=False, server_default="student"))
    op.execute("""
        UPDATE users u SET institution_id = m.institution_id, role = m.role
        FROM institution_memberships m
        WHERE m.user_id = u.id
    """)
    op.drop_table("project_participants")
    op.drop_table("projects")
    op.drop_table("course_enrollments")
    op.drop_table("learning_courses")
    op.drop_table("student_enrollments")
    op.drop_table("student_profiles")
    op.drop_table("sections")
    op.drop_table("semesters")
    op.drop_table("academic_years")
    op.drop_table("programs")
    op.drop_table("departments")
    op.drop_table("institution_memberships")
