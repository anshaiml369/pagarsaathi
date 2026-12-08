"""calendar_utils: exact days from Python's calendar, never 4.33 weeks or 26 days."""
from datetime import date

import pytest

import calendar_utils as cu

MON_FRI = [0, 1, 2, 3, 4]


def test_february_2026_has_20_weekdays():
    assert date(2026, 2, 1).weekday() == 6                       # starts on a Sunday, 28 days
    assert cu.days_in_month(2026, 2) == 28
    assert cu.count_weekdays_in_month(2026, 2, MON_FRI) == 20


def test_february_2024_leap_has_21_weekdays():
    assert cu.days_in_month(2024, 2) == 29
    assert cu.count_weekdays_in_month(2024, 2, MON_FRI) == 21


def test_1_to_14_july_2026_is_14_days():
    assert cu.days_in_range(date(2026, 7, 1), date(2026, 7, 14)) == 14


def test_1_to_14_july_2026_mon_fri_is_10_days():
    assert cu.count_weekdays_in_range(date(2026, 7, 1), date(2026, 7, 14), MON_FRI) == 10


def test_february_2026_is_exactly_4_weeks():
    assert cu.weeks_in_month(2026, 2) == 4.0


# beyond the five the brief names
def test_counting_matches_a_day_by_day_walk():
    start, end = date(2026, 7, 1), date(2026, 12, 31)
    walk = sum(1 for i in range((end - start).days + 1) if date.fromordinal(start.toordinal() + i).weekday() < 5)
    assert cu.count_weekdays_in_range(start, end, MON_FRI) == walk == 132


def test_most_recent_month_that_has_ended():
    today = date(2026, 12, 8)
    assert cu.most_recent(None, 2, today) == (2026, 2)
    assert cu.most_recent(None, 12, today) == (2025, 12)          # December 2026 has not ended
    assert cu.most_recent(None, 11, today) == (2026, 11)
    assert cu.most_recent(2024, 2, today) == (2024, 2)


def test_weekdays_for():
    assert cu.weekdays_for(5) == MON_FRI and cu.weekdays_for(6) == [0, 1, 2, 3, 4, 5]
    assert cu.weekdays_for(7) == list(range(7)) and cu.weekdays_for(4) is None
    assert cu.weekdays_for(6, off=[6]) == [0, 1, 2, 3, 4, 5]


def test_end_before_start_is_refused():
    with pytest.raises(ValueError):
        cu.days_in_range(date(2026, 7, 14), date(2026, 7, 1))
