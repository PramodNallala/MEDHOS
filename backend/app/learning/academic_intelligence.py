"""Transparent, deterministic academic insights derived from published records."""
from decimal import Decimal, ROUND_CEILING
from typing import Iterable

DEFAULT_ATTENDANCE_THRESHOLD = Decimal("75.00")


def attendance_recovery_classes(
    attended: int,
    absent: int,
    threshold: Decimal = DEFAULT_ATTENDANCE_THRESHOLD,
) -> int:
    """Minimum consecutive attended classes needed to reach the threshold."""
    if attended < 0 or absent < 0:
        raise ValueError("Attendance counts cannot be negative")
    if not Decimal("0") < threshold < Decimal("100"):
        raise ValueError("Attendance threshold must be between 0 and 100")
    total = attended + absent
    if total == 0 or Decimal(attended) * 100 / Decimal(total) >= threshold:
        return 0
    numerator = threshold * Decimal(total) - Decimal(attended * 100)
    denominator = Decimal("100") - threshold
    return int((numerator / denominator).to_integral_value(rounding=ROUND_CEILING))


def attendance_risk(
    attended: int,
    absent: int,
    *,
    scope: str,
    subject_code: str | None = None,
    threshold: Decimal = DEFAULT_ATTENDANCE_THRESHOLD,
) -> dict | None:
    total = attended + absent
    if total == 0:
        return None
    percentage = (Decimal(attended) * 100 / Decimal(total)).quantize(Decimal("0.01"))
    if percentage >= threshold:
        return None
    return {
        "scope": scope,
        "subject_code": subject_code,
        "attendance_percentage": percentage,
        "threshold_percentage": threshold,
        "additional_classes_needed": attendance_recovery_classes(attended, absent, threshold),
        "severity": "critical" if percentage < Decimal("65") else "warning",
    }


def performance_summary(percentages: Iterable[Decimal]) -> dict:
    values = [Decimal(value) for value in percentages]
    if not values:
        return {
            "published_exams": 0,
            "average_percentage": None,
            "latest_percentage": None,
            "trend": "insufficient_data",
        }
    average = (sum(values) / len(values)).quantize(Decimal("0.01"))
    latest = values[0].quantize(Decimal("0.01"))
    if len(values) < 2:
        trend = "insufficient_data"
    else:
        midpoint = max(1, len(values) // 2)
        recent_average = sum(values[:midpoint]) / Decimal(midpoint)
        previous_values = values[midpoint:]
        previous_average = sum(previous_values) / Decimal(len(previous_values))
        delta = recent_average - previous_average
        trend = "improving" if delta >= Decimal("2") else "declining" if delta <= Decimal("-2") else "stable"
    return {
        "published_exams": len(values),
        "average_percentage": average,
        "latest_percentage": latest,
        "trend": trend,
    }


def build_improvement_recommendations(
    attendance_alerts: list[dict], performance: dict,
) -> list[str]:
    recommendations: list[str] = []
    if attendance_alerts:
        recommendations.append(
            "Prioritize attending every upcoming class in the subjects listed in your attendance alerts."
        )
        for alert in attendance_alerts:
            if alert["scope"] == "subject":
                recommendations.append(
                    f"{alert['subject_code']}: attend at least {alert['additional_classes_needed']} "
                    "consecutive classes to reach the displayed attendance threshold, assuming no further absences."
                )
    if performance["trend"] == "declining":
        recommendations.append(
            "Your recent published exam average is lower than the earlier comparison period; review the topics and feedback from those assessments."
        )
    elif performance["trend"] == "improving":
        recommendations.append(
            "Your recent published exam average is improving. Keep using the study habits that are working."
        )
    if not recommendations and performance["published_exams"] == 0:
        recommendations.append(
            "Your academic performance insights will become available after examination results are published."
        )
    return recommendations
