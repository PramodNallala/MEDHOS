"""Database-backed quiz attempt workflow.

These functions require a trusted user UUID supplied by an authenticated API
dependency. Never accept the user UUID from an untrusted request body.
"""
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.learning.assessment import grade_single_choice_quiz, present_question
from app.models.skillmatrix import (
    LearningQuiz, QuizAttempt, QuizOption, QuizQuestion, QuizResponse,
)


async def start_quiz_attempt(
    session: AsyncSession, *, quiz_id: UUID, authenticated_user_id: UUID
) -> dict:
    quiz = await session.scalar(
        select(LearningQuiz).where(
            LearningQuiz.id == quiz_id, LearningQuiz.is_published.is_(True)
        )
    )
    if quiz is None:
        raise LookupError("Published quiz not found")
    attempt = QuizAttempt(
        quiz_id=quiz.id, user_id=authenticated_user_id, status="in_progress"
    )
    session.add(attempt)
    await session.flush()

    questions = (await session.scalars(
        select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id)
        .order_by(QuizQuestion.sequence_number)
    )).all()
    payload = []
    for question in questions:
        options = (await session.scalars(
            select(QuizOption).where(QuizOption.question_id == question.id)
            .order_by(QuizOption.sequence_number)
        )).all()
        payload.append(present_question(question, options))
    return {"attempt_id": str(attempt.id), "quiz_id": str(quiz.id),
            "pass_percent": quiz.pass_percent, "questions": payload}


async def submit_quiz_attempt(
    session: AsyncSession, *, attempt_id: UUID, authenticated_user_id: UUID,
    selected_option_ids: dict[str, str],
) -> dict:
    # Row lock prevents two concurrent submissions from both scoring the same attempt.
    attempt = await session.scalar(
        select(QuizAttempt).where(
            QuizAttempt.id == attempt_id,
            QuizAttempt.user_id == authenticated_user_id,
        ).with_for_update()
    )
    if attempt is None:
        raise LookupError("Quiz attempt not found")
    if attempt.status != "in_progress":
        raise ValueError("Quiz attempt has already been submitted")

    quiz = await session.get(LearningQuiz, attempt.quiz_id)
    if quiz is None:
        raise LookupError("Quiz not found")
    questions = (await session.scalars(
        select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id)
        .order_by(QuizQuestion.sequence_number)
    )).all()

    trusted_questions = []
    options_by_question = {}
    for question in questions:
        options = list((await session.scalars(
            select(QuizOption).where(QuizOption.question_id == question.id)
        )).all())
        options_by_question[question.id] = options
        trusted_questions.append(SimpleNamespace(
            id=question.id, points=question.points, options=options
        ))

    # Validate IDs and grade only against options loaded from this quiz.
    normalized_answers = {}
    for question_id, option_id in selected_option_ids.items():
        try:
            normalized_answers[str(UUID(question_id))] = str(UUID(option_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Question and option IDs must be valid UUIDs") from exc
    grade = grade_single_choice_quiz(
        trusted_questions, normalized_answers, pass_percent=quiz.pass_percent
    )

    for question in questions:
        selected = normalized_answers.get(str(question.id))
        selected_uuid = UUID(selected) if selected else None
        options = options_by_question[question.id]
        correct = selected_uuid is not None and any(
            option.id == selected_uuid and option.is_correct for option in options
        )
        awarded = Decimal(str(question.points)) if correct else Decimal("0")
        session.add(QuizResponse(
            attempt_id=attempt.id, question_id=question.id,
            selected_option_id=selected_uuid, awarded_points=awarded,
        ))

    attempt.score = grade.score
    attempt.total_points = grade.total_points
    attempt.percentage = grade.percentage
    attempt.status = "submitted"
    attempt.submitted_at = datetime.now(timezone.utc)
    await session.flush()
    return {
        "attempt_id": str(attempt.id), "score": str(grade.score),
        "total_points": str(grade.total_points),
        "percentage": str(grade.percentage), "passed": grade.passed,
    }
