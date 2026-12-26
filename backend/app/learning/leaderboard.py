"""Transparent weekly SkillMatrix points and leaderboard ranking."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class WeeklyActivity:
    activity_id: str
    activity_type: str
    earned_score: float
    maximum_score: float
    completed_on: date
    verified: bool = True


POINTS = {
    "lesson": 5,
    "quiz": 10,
    "daily_assignment": 15,
    "aptitude_test": 10,
    "coding_exercise": 20,
    "project_milestone": 25,
}


def calculate_weekly_points(activities: list[WeeklyActivity], week_start: date) -> dict:
    """Calculate capped points for verified activities in a Monday-Sunday week.

    A single activity_id can only score once. Partial scores are proportional;
    unverified, out-of-week, unknown, negative or zero-maximum activities score 0.
    """
    unique = {}
    for item in activities:
        if item.activity_id in unique:
            continue
        if not item.verified or item.activity_type not in POINTS:
            continue
        if not 0 <= item.earned_score <= item.maximum_score or item.maximum_score <= 0:
            continue
        days = (item.completed_on - week_start).days
        if days < 0 or days > 6:
            continue
        unique[item.activity_id] = item

    breakdown = {}
    total = 0
    for item in unique.values():
        points = round(POINTS[item.activity_type] * item.earned_score / item.maximum_score)
        breakdown[item.activity_type] = breakdown.get(item.activity_type, 0) + points
        total += points
    return {"total_points": total, "activity_count": len(unique), "breakdown": breakdown}


def rank_weekly_leaderboard(entries: list[dict]) -> list[dict]:
    """Rank by points, then verified activity count, then stable user_id."""
    ordered = sorted(
        entries,
        key=lambda row: (-int(row["points"]), -int(row["completed_activities"]), str(row["user_id"])),
    )
    result = []
    previous = None
    rank = 0
    for index, row in enumerate(ordered, start=1):
        metric = (int(row["points"]), int(row["completed_activities"]))
        if metric != previous:
            rank = index
            previous = metric
        result.append({**row, "rank": rank})
    return result
