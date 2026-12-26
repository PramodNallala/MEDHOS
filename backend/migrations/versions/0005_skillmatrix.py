"""Branch-aware SkillMatrix learning, assessment and coding practice."""

from alembic import op

from app.db.base import Base
from app.models import skillmatrix  # noqa: F401 - register SkillMatrix tables

revision = "0005_skillmatrix"
down_revision = "0004_finance"
branch_labels = None
depends_on = None

TABLES = (
    "skill_catalog",
    "course_modules",
    "learning_lessons",
    "course_targeting",
    "user_skill_progress",
    "lesson_progress",
    "learning_quizzes",
    "quiz_questions",
    "quiz_options",
    "quiz_attempts",
    "daily_assignments",
    "assignment_submissions",
    "aptitude_tests",
    "aptitude_questions",
    "aptitude_attempts",
    "coding_exercises",
    "coding_submissions",
    "weekly_leaderboard_snapshots",
    "weekly_leaderboard_entries",
)


def upgrade() -> None:
    # Only create this revision's tables; existing schema is left untouched.
    Base.metadata.create_all(bind=op.get_bind(), tables=[Base.metadata.tables[name] for name in TABLES])


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), tables=[Base.metadata.tables[name] for name in reversed(TABLES)])
