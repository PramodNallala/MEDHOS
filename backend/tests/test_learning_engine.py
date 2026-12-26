from datetime import date

import pytest

from app.learning.leaderboard import WeeklyActivity, calculate_weekly_points, rank_weekly_leaderboard
from app.learning.recommendations import CourseCandidate, LearnerProfile, recommend_courses
from app.learning.catalog import BRANCH_CATALOG
from app.learning.pathways import get_learning_pathway


def test_recommendations_prioritize_branch_year_and_foundation():
    learner = LearnerProfile("CSE", 1, "beginner", diagnostic_score=42)
    candidates = [
        CourseCandidate("common", "Python Foundations", is_common_foundation=True),
        CourseCandidate("ece", "Digital Electronics", branch_codes=("ECE",), year_levels=(1,)),
        CourseCandidate("cse", "Programming Logic", branch_codes=("CSE",), year_levels=(1,), skill_codes=("logic",)),
        CourseCandidate("senior", "Advanced Compiler Design", branch_codes=("CSE",), year_levels=(4,), minimum_skill_level="advanced"),
    ]
    result = recommend_courses(learner, candidates, skill_scores={"logic": 20})
    ids = [item["course_id"] for item in result]
    assert "cse" in ids
    assert "common" in ids
    assert "ece" not in ids
    assert "senior" not in ids
    assert result[0]["pathway_stage"] == "Foundation"


def test_recommendations_reject_invalid_profile():
    with pytest.raises(ValueError):
        recommend_courses(LearnerProfile("UNKNOWN", 1, "beginner"), [])


def test_weekly_points_ignore_duplicates_and_unverified_work():
    start = date(2026, 12, 21)
    activities = [
        WeeklyActivity("lesson-1", "lesson", 1, 1, start),
        WeeklyActivity("lesson-1", "lesson", 1, 1, start),
        WeeklyActivity("quiz-1", "quiz", 5, 10, start, verified=False),
        WeeklyActivity("quiz-2", "quiz", 8, 10, start),
        WeeklyActivity("old", "coding_exercise", 1, 1, date(2026, 12, 20)),
    ]
    result = calculate_weekly_points(activities, start)
    assert result["total_points"] == 13
    assert result["activity_count"] == 2


def test_leaderboard_uses_competition_ranking_and_stable_tie_break():
    rows = [
        {"user_id": "b", "points": 50, "completed_activities": 3},
        {"user_id": "a", "points": 50, "completed_activities": 3},
        {"user_id": "c", "points": 40, "completed_activities": 5},
    ]
    result = rank_weekly_leaderboard(rows)
    assert [(r["user_id"], r["rank"]) for r in result] == [("a", 1), ("b", 1), ("c", 3)]


def test_pathways_cover_every_supported_branch_and_year():
    for branch in BRANCH_CATALOG:
        for year in range(1, 5):
            pathway = get_learning_pathway(branch, year)
            assert pathway["branch_code"] == branch
            assert pathway["year_level"] == year
            assert pathway["focus_courses"]
            assert pathway["requires_diagnostic"] is True
