"""Idempotent database seeder for the curated SkillMatrix starter pack."""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.learning.content_pack import STARTER_COURSES
from app.models.learning import LearningCourse
from app.models.skillmatrix import (
    CourseModule, CourseTargeting, LearningQuiz, Lesson, QuizOption, QuizQuestion,
)


async def seed_starter_courses(
    session: AsyncSession, *, creator_user_id: UUID
) -> dict[str, int]:
    """Insert missing starter content; never duplicate a course with the same slug.

    The creator must be an existing MEDHOS user. Caller owns the transaction and
    should commit only after the whole seed operation succeeds.
    """
    counts = {"courses_created": 0, "modules_created": 0, "lessons_created": 0,
              "quizzes_created": 0, "questions_created": 0, "options_created": 0}
    for course_data in STARTER_COURSES:
        result = await session.execute(
            select(LearningCourse).where(LearningCourse.slug == course_data.slug)
        )
        course = result.scalar_one_or_none()
        if course is not None:
            continue

        course = LearningCourse(
            creator_user_id=creator_user_id,
            title=course_data.title,
            slug=course_data.slug,
            description=f"Faculty-reviewable starter course: {course_data.title}.",
            difficulty=course_data.difficulty,
            visibility="public",
            status="published",
        )
        session.add(course)
        await session.flush()
        counts["courses_created"] += 1

        session.add(CourseTargeting(
            course_id=course.id,
            branch_codes=list(course_data.branch_codes),
            year_levels=list(course_data.year_levels),
            minimum_skill_level="beginner",
            maximum_skill_level="advanced",
            is_common_foundation=course_data.slug == "engineering-computational-thinking",
        ))

        for module_index, module_data in enumerate(course_data.modules, start=1):
            module = CourseModule(
                course_id=course.id, title=module_data.title,
                sequence_number=module_index,
                estimated_minutes=sum(lesson.minutes for lesson in module_data.lessons),
            )
            session.add(module)
            await session.flush()
            counts["modules_created"] += 1

            for lesson_index, lesson_data in enumerate(module_data.lessons, start=1):
                lesson = Lesson(
                    module_id=module.id, title=lesson_data.title,
                    content_markdown=lesson_data.markdown,
                    sequence_number=lesson_index,
                    estimated_minutes=lesson_data.minutes,
                )
                session.add(lesson)
                await session.flush()
                counts["lessons_created"] += 1

                quiz = LearningQuiz(
                    course_id=course.id, lesson_id=lesson.id,
                    title=f"{lesson_data.title} — Knowledge Check",
                    pass_percent=60, is_published=True,
                )
                session.add(quiz)
                await session.flush()
                counts["quizzes_created"] += 1

                for question_index, question_data in enumerate(lesson_data.questions, start=1):
                    question = QuizQuestion(
                        quiz_id=quiz.id, prompt=question_data.prompt,
                        question_type="single_choice", points=1,
                        explanation=question_data.explanation,
                        sequence_number=question_index,
                    )
                    session.add(question)
                    await session.flush()
                    counts["questions_created"] += 1
                    for option_index, option_data in enumerate(question_data.options, start=1):
                        session.add(QuizOption(
                            question_id=question.id,
                            option_text=option_data.text,
                            is_correct=option_data.correct,
                            sequence_number=option_index,
                        ))
                        counts["options_created"] += 1

    await session.flush()
    return counts
