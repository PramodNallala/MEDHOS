"""Global, branch-aware adaptive learning and practice models."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, JSON,
    Numeric, String, Text, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SkillCatalog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "skill_catalog"
    __table_args__ = (UniqueConstraint("code", name="uq_skill_catalog_code"),)

    code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    domain: Mapped[str] = mapped_column(String(40), nullable=False)
    branch_codes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class CourseModule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "course_modules"
    __table_args__ = (UniqueConstraint("course_id", "sequence_number", name="uq_course_module_sequence"),)

    course_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learning_courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)


class Lesson(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_lessons"
    __table_args__ = (UniqueConstraint("module_id", "sequence_number", name="uq_lesson_module_sequence"),)

    module_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("course_modules.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    resource_url: Mapped[str | None] = mapped_column(String(1000))
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=20)


class CourseTargeting(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "course_targeting"
    __table_args__ = (UniqueConstraint("course_id", name="uq_course_targeting_course"),)

    course_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learning_courses.id", ondelete="CASCADE"), nullable=False)
    branch_codes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    year_levels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    minimum_skill_level: Mapped[str] = mapped_column(String(24), nullable=False, default="beginner")
    maximum_skill_level: Mapped[str] = mapped_column(String(24), nullable=False, default="advanced")
    is_common_foundation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class UserSkillProgress(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_skill_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_id", name="uq_user_skill_progress"),
        CheckConstraint("proficiency_score >= 0 AND proficiency_score <= 100", name="proficiency_score_range"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("skill_catalog.id", ondelete="RESTRICT"), nullable=False, index=True)
    proficiency_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    level: Mapped[str] = mapped_column(String(24), nullable=False, default="beginner")
    evidence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_assessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LessonProgress(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("lesson_id", "user_id", name="uq_lesson_progress_user"),)

    lesson_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learning_lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="not_started")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LearningQuiz(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_quizzes"

    course_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("learning_courses.id", ondelete="CASCADE"), index=True)
    lesson_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("learning_lessons.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    pass_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    time_limit_minutes: Mapped[int | None] = mapped_column(Integer)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class QuizQuestion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "quiz_questions"

    quiz_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learning_quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(24), nullable=False, default="single_choice")
    points: Mapped[float] = mapped_column(Numeric(7, 2), nullable=False, default=1)
    explanation: Mapped[str | None] = mapped_column(Text)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)


class QuizOption(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "quiz_options"

    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False, index=True)
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)


class QuizAttempt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "quiz_attempts"

    quiz_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learning_quizzes.id", ondelete="RESTRICT"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    total_points: Mapped[float | None] = mapped_column(Numeric(8, 2))
    percentage: Mapped[float | None] = mapped_column(Numeric(5, 2))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DailyAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "daily_assignments"

    title: Mapped[str] = mapped_column(String(180), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    branch_codes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    year_levels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    skill_level: Mapped[str] = mapped_column(String(24), nullable=False, default="beginner")
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)


class AssignmentSubmission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "assignment_submissions"
    __table_args__ = (UniqueConstraint("assignment_id", "user_id", name="uq_assignment_submission_user"),)

    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("daily_assignments.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    submission_text: Mapped[str | None] = mapped_column(Text)
    attachment_url: Mapped[str | None] = mapped_column(String(1000))
    score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    feedback: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="submitted")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AptitudeTest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "aptitude_tests"

    title: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    branch_codes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    year_levels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class AptitudeQuestion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "aptitude_questions"

    test_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("aptitude_tests.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(24), nullable=False, default="single_choice")
    options: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    correct_answer: Mapped[str] = mapped_column(String(500), nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text)
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class AptitudeAttempt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "aptitude_attempts"

    test_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("aptitude_tests.id", ondelete="RESTRICT"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    percentage: Mapped[float | None] = mapped_column(Numeric(5, 2))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CodingExercise(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "coding_exercises"

    title: Mapped[str] = mapped_column(String(180), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(24), nullable=False, default="easy")
    supported_languages: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    branch_codes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    year_levels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    starter_code: Mapped[str | None] = mapped_column(Text)
    test_cases: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CodingSubmission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "coding_submissions"

    exercise_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("coding_exercises.id", ondelete="RESTRICT"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(40), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    execution_status: Mapped[str] = mapped_column(String(24), nullable=False, default="queued")
    tests_passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tests_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer)
    memory_kb: Mapped[int | None] = mapped_column(Integer)


class WeeklyLeaderboardSnapshot(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "weekly_leaderboard_snapshots"
    __table_args__ = (UniqueConstraint("week_start", "scope_key", name="uq_leaderboard_week_scope"),)

    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    scope_key: Mapped[str] = mapped_column(String(80), nullable=False, default="global")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class WeeklyLeaderboardEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "weekly_leaderboard_entries"
    __table_args__ = (UniqueConstraint("snapshot_id", "user_id", name="uq_leaderboard_entry_user"),)

    snapshot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("weekly_leaderboard_snapshots.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_activities: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class QuizResponse(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Learner answer record; correctness is evaluated server-side."""
    __tablename__ = "quiz_responses"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_quiz_response_attempt_question"),)

    attempt_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False, index=True)
    selected_option_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("quiz_options.id", ondelete="RESTRICT"))
    answer_text: Mapped[str | None] = mapped_column(Text)
    awarded_points: Mapped[float] = mapped_column(Numeric(7, 2), nullable=False, default=0)
