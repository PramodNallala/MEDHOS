"""Safe learner DTOs and server-side single-choice quiz scoring."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

@dataclass(frozen=True)
class QuizGrade:
    score: Decimal
    total_points: Decimal
    percentage: Decimal
    passed: bool

def present_question(question, options: Iterable) -> dict:
    """Return learner-visible fields only; never expose correctness or explanation."""
    return {
        "id": str(question.id), "prompt": question.prompt,
        "question_type": question.question_type,
        "points": str(Decimal(str(question.points))),
        "sequence_number": question.sequence_number,
        "options": [{"id": str(o.id), "option_text": o.option_text,
                     "sequence_number": o.sequence_number}
                    for o in sorted(options, key=lambda item: item.sequence_number)],
    }

def grade_single_choice_quiz(questions: Iterable, selected_option_ids: dict[str, str],
                             *, pass_percent: int = 60) -> QuizGrade:
    """Grade trusted DB-loaded records. API layer must verify attempt ownership."""
    if not 0 <= pass_percent <= 100:
        raise ValueError("pass_percent must be between 0 and 100")
    items = list(questions)
    allowed = {str(q.id) for q in items}
    if set(selected_option_ids) - allowed:
        raise ValueError("Answer contains a question outside this quiz")
    score, total = Decimal("0"), Decimal("0")
    for q in items:
        points = Decimal(str(q.points))
        if points < 0:
            raise ValueError("Question points cannot be negative")
        total += points
        selected = selected_option_ids.get(str(q.id))
        if selected is None:
            continue
        matches = [o for o in q.options if str(o.id) == selected]
        if not matches:
            raise ValueError("Selected option does not belong to its question")
        if matches[0].is_correct:
            score += points
    pct = (score * Decimal("100") / total).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP) if total else Decimal("0.00")
    return QuizGrade(score, total, pct, pct >= Decimal(pass_percent))
