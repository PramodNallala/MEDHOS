from types import SimpleNamespace
from decimal import Decimal
import pytest
from app.learning.assessment import grade_single_choice_quiz, present_question
from app.learning.content_pack import STARTER_COURSES

def question():
    opts = [SimpleNamespace(id="right", option_text="Correct", sequence_number=1, is_correct=True),
            SimpleNamespace(id="wrong", option_text="Wrong", sequence_number=2, is_correct=False)]
    return SimpleNamespace(id="q1", prompt="Pick one", question_type="single_choice",
        points=Decimal("2"), sequence_number=1, options=opts)

def test_correct_answer_is_scored():
    grade = grade_single_choice_quiz([question()], {"q1": "right"})
    assert grade.score == Decimal("2") and grade.percentage == Decimal("100.00")
    assert grade.passed

def test_unanswered_question_scores_zero():
    grade = grade_single_choice_quiz([question()], {})
    assert grade.score == Decimal("0") and grade.percentage == Decimal("0.00")

def test_foreign_option_is_rejected():
    with pytest.raises(ValueError, match="does not belong"):
        grade_single_choice_quiz([question()], {"q1": "foreign"})

def test_foreign_question_is_rejected():
    with pytest.raises(ValueError, match="outside this quiz"):
        grade_single_choice_quiz([question()], {"q2": "right"})

def test_public_dto_does_not_leak_answer_key():
    q = question()
    dto = present_question(q, q.options)
    assert "is_correct" not in str(dto) and "explanation" not in dto
    assert [x["sequence_number"] for x in dto["options"]] == [1, 2]

def test_starter_content_is_structured():
    assert len(STARTER_COURSES) == 3
    for course in STARTER_COURSES:
        assert course.modules
        for module in course.modules:
            assert module.lessons
            for lesson in module.lessons:
                assert lesson.markdown.strip() and lesson.questions
                assert sum(o.correct for o in lesson.questions[0].options) == 1
