"""Deterministic, explainable SkillMatrix course recommendation rules.

This service ranks already-published courses. It does not generate or publish content.
All inputs are supplied by the caller after authorization and tenant-independent
learner-profile lookup.
"""

from dataclasses import dataclass
from typing import Any, Iterable

from app.learning.catalog import BRANCH_CATALOG, YEAR_PATHWAYS


@dataclass(frozen=True)
class LearnerProfile:
    branch_code: str
    year_level: int
    skill_level: str
    diagnostic_score: float | None = None
    career_goal: str | None = None


@dataclass(frozen=True)
class CourseCandidate:
    course_id: str
    title: str
    branch_codes: tuple[str, ...] = ()
    year_levels: tuple[int, ...] = ()
    minimum_skill_level: str = "beginner"
    maximum_skill_level: str = "advanced"
    is_common_foundation: bool = False
    skill_codes: tuple[str, ...] = ()


LEVEL_ORDER = {
    "beginner": 0,
    "developing": 1,
    "intermediate": 2,
    "advanced": 3,
    "industry_ready": 4,
}


def recommend_courses(
    learner: LearnerProfile,
    candidates: Iterable[CourseCandidate],
    *,
    completed_course_ids: set[str] | None = None,
    skill_scores: dict[str, int] | None = None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Return ranked, explainable recommendations for a learner.

    Empty branch/year targeting means the course is open to all. A course is
    never recommended solely because of a low diagnostic score: the learner's
    stated level, demonstrated skill evidence and year pathway are all considered.
    """
    if learner.branch_code not in BRANCH_CATALOG:
        raise ValueError(f"Unsupported branch_code: {learner.branch_code}")
    if learner.year_level not in YEAR_PATHWAYS:
        raise ValueError("year_level must be between 1 and 4")
    if learner.skill_level not in LEVEL_ORDER:
        raise ValueError(f"Unsupported skill_level: {learner.skill_level}")
    if limit < 1:
        return []

    completed = completed_course_ids or set()
    scores = skill_scores or {}
    learner_level = LEVEL_ORDER[learner.skill_level]
    ranked: list[dict[str, Any]] = []

    for course in candidates:
        if course.course_id in completed:
            continue
        if course.branch_codes and learner.branch_code not in course.branch_codes:
            continue
        if course.year_levels and learner.year_level not in course.year_levels:
            continue
        min_level = LEVEL_ORDER.get(course.minimum_skill_level)
        max_level = LEVEL_ORDER.get(course.maximum_skill_level)
        if min_level is None or max_level is None or min_level > max_level:
            continue
        if not min_level <= learner_level <= max_level:
            continue

        score = 20
        reasons = []
        if course.is_common_foundation:
            score += 10
            reasons.append("Common foundation for every engineering branch")
        if course.branch_codes:
            score += 25
            reasons.append(f"Matched to {learner.branch_code} branch")
        else:
            reasons.append("Open cross-branch learning option")
        if course.year_levels:
            score += 20
            reasons.append(f"Designed for year {learner.year_level}")
        else:
            score += 5
        if learner.diagnostic_score is not None:
            if learner.diagnostic_score < 50:
                score += 10 if learner_level <= 1 else 0
                reasons.append("Foundation revision recommended by diagnostic")
            elif learner.diagnostic_score >= 75:
                score += 8
                reasons.append("Ready for progression based on diagnostic")
        if course.skill_codes:
            known = [scores.get(code, 0) for code in course.skill_codes]
            weakest = min(known)
            if weakest < 50:
                score += 12
                reasons.append("Builds a skill with low demonstrated proficiency")
            elif weakest >= 75:
                score += 4
                reasons.append("Builds on an established skill")
        if learner.year_level == 4 and learner.career_goal:
            score += 5
            reasons.append(f"Supports career goal: {learner.career_goal}")

        ranked.append({
            "course_id": course.course_id,
            "title": course.title,
            "score": min(score, 100),
            "reasons": reasons,
            "pathway_stage": YEAR_PATHWAYS[learner.year_level]["stage"],
        })

    return sorted(ranked, key=lambda item: (-item["score"], item["title"]))[:limit]
