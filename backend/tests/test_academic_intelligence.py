from decimal import Decimal

import pytest

from app.learning.academic_intelligence import (
    attendance_recovery_classes,
    attendance_risk,
    build_improvement_recommendations,
    performance_summary,
)


@pytest.mark.parametrize(
    ("attended", "absent", "expected"),
    [(8, 2, 0), (6, 4, 6), (0, 4, 12), (3, 1, 0)],
)
def test_attendance_recovery_classes(attended, absent, expected):
    assert attendance_recovery_classes(attended, absent) == expected


def test_attendance_recovery_rejects_invalid_counts_and_threshold():
    with pytest.raises(ValueError):
        attendance_recovery_classes(-1, 2)
    with pytest.raises(ValueError):
        attendance_recovery_classes(2, 2, Decimal("100"))


def test_attendance_risk_excludes_safe_and_empty_subjects():
    assert attendance_risk(8, 2, scope="subject", subject_code="CS101") is None
    assert attendance_risk(0, 0, scope="subject", subject_code="CS102") is None
    risk = attendance_risk(6, 4, scope="subject", subject_code="CS103")
    assert risk["severity"] == "critical"
    assert risk["additional_classes_needed"] == 6
    assert risk["attendance_percentage"] == Decimal("60.00")
    assert risk["severity"] == "critical"


def test_attendance_risk_critical_under_sixty_five_percent():
    risk = attendance_risk(5, 5, scope="overall")
    assert risk["severity"] == "critical"


def test_performance_summary_uses_only_supplied_published_percentages():
    result = performance_summary(
        [Decimal("80"), Decimal("75"), Decimal("60"), Decimal("65")]
    )
    assert result["published_exams"] == 4
    assert result["average_percentage"] == Decimal("70.00")
    assert result["latest_percentage"] == Decimal("80.00")
    assert result["trend"] == "improving"


def test_performance_summary_handles_no_results_and_single_result():
    assert performance_summary([])["trend"] == "insufficient_data"
    one = performance_summary([Decimal("72.5")])
    assert one["average_percentage"] == Decimal("72.50")
    assert one["trend"] == "insufficient_data"


def test_recommendations_are_grounded_in_alerts_and_trend():
    performance = performance_summary([Decimal("50"), Decimal("70")])
    alerts = [attendance_risk(6, 4, scope="subject", subject_code="CS103")]
    recommendations = build_improvement_recommendations(alerts, performance)
    assert any("CS103" in item for item in recommendations)
    assert any("recent published exam average" in item for item in recommendations)
