from decimal import Decimal

from app.services.student_dashboard import _attendance_percentage


def test_attendance_percentage_counts_late_as_attended():
    assert _attendance_percentage(7, 2, 1, 3) == Decimal("90.00")


def test_attendance_percentage_excludes_excused_from_denominator():
    assert _attendance_percentage(6, 0, 2, 4) == Decimal("75.00")


def test_attendance_percentage_handles_no_countable_sessions():
    assert _attendance_percentage(0, 0, 0, 5) == Decimal("0.00")
