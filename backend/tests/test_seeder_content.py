from uuid import uuid4
from types import SimpleNamespace
from decimal import Decimal

import pytest

from app.learning.assessment import grade_single_choice_quiz
from app.learning.content_pack import STARTER_COURSES


def test_seed_pack_slugs_are_unique():
    slugs = [course.slug for course in STARTER_COURSES]
    assert len(slugs) == len(set(slugs))


def test_seed_pack_has_valid_branch_and_year_targets():
    allowed = {"CSE", "IT", "ECE", "AIML", "DS", "CS", "AIDS", "MECH", "CIVIL", "EEE"}
    for course in STARTER_COURSES:
        assert set(course.branch_codes) <= allowed
        assert set(course.year_levels) <= {1, 2, 3, 4}


def test_each_seed_question_has_exactly_one_correct_option():
    for course in STARTER_COURSES:
        for module in course.modules:
            for lesson in module.lessons:
                for question in lesson.questions:
                    assert len(question.options) >= 2
                    assert sum(option.correct for option in question.options) == 1


def test_grading_uses_option_id_and_decimal_points():
    question = SimpleNamespace(
        id="q", points=Decimal("1.25"),
        options=[SimpleNamespace(id="o1", is_correct=True)]
    )
    result = grade_single_choice_quiz([question], {"q": "o1"}, pass_percent=75)
    assert result.score == Decimal("1.25")
    assert result.percentage == Decimal("100.00")
    assert result.passed
