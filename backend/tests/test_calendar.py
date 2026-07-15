import pytest

from app.agents.calendar import CalendarAgent


def test_calendar_subtracts_busy_blocks_and_uses_longest_free_slot():
    result = CalendarAgent().get_availability(
        "09:00", "17:00", [{"start": "10:00", "end": "11:30"}, {"start": "13:00", "end": "14:00"}]
    )

    assert result.available_slots[0] == {"start": "14:00", "end": "17:00", "duration_minutes": 180}


def test_calendar_rejects_a_fully_occupied_window():
    with pytest.raises(ValueError, match="No free time"):
        CalendarAgent().get_availability("09:00", "10:00", [{"start": "08:00", "end": "11:00"}])
