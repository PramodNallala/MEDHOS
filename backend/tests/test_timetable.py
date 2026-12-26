from datetime import time

import pytest
from pydantic import ValidationError

from app.schemas.timetable import TimetableSlotCreate


def _slot_payload(**overrides):
    payload = {
        "academic_year_id": "11111111-1111-4111-8111-111111111111",
        "section_id": "22222222-2222-4222-8222-222222222222",
        "subject_id": "33333333-3333-4333-8333-333333333333",
        "faculty_profile_id": "44444444-4444-4444-8444-444444444444",
        "day_of_week": 1,
        "period_number": 1,
        "starts_at": "09:00:00",
        "ends_at": "09:50:00",
        "room_name": " C-201 ",
    }
    payload.update(overrides)
    return payload


def test_timetable_slot_accepts_valid_period_and_normalizes_room():
    slot = TimetableSlotCreate(**_slot_payload())
    assert slot.starts_at == time(9, 0)
    assert slot.ends_at == time(9, 50)
    assert slot.room_name == "C-201"


@pytest.mark.parametrize(
    "overrides",
    [
        {"day_of_week": 0},
        {"day_of_week": 8},
        {"period_number": 0},
        {"ends_at": "09:00:00"},
        {"ends_at": "08:45:00"},
    ],
)
def test_timetable_slot_rejects_invalid_period_data(overrides):
    with pytest.raises(ValidationError):
        TimetableSlotCreate(**_slot_payload(**overrides))
