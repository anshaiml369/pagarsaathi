"""Exact calendar arithmetic for the day count. Standard library only (calendar, datetime): no network, no API.

The worker is asked for facts they know (dates, a month, which days of the week); Python counts.

    days_in_range(date(2026, 7, 1), date(2026, 7, 14))                      -> 14
    count_weekdays_in_range(date(2026, 7, 1), date(2026, 7, 14), MON_FRI)   -> 10
    count_weekdays_in_month(2026, 2, MON_FRI)                               -> 20
    weeks_in_month(2026, 2)                                                 -> 4.0
    most_recent(None, 2, today=date(2026, 12, 8))                           -> (2026, 2)
"""
import calendar
from datetime import date, timedelta

MON_FRI = [0, 1, 2, 3, 4]
MON_SAT = [0, 1, 2, 3, 4, 5]
ALL_DAYS = [0, 1, 2, 3, 4, 5, 6]


def _check_range(start_date, end_date):
    if end_date < start_date:
        raise ValueError(f"end {end_date} is before start {start_date}")


def days_in_range(start_date, end_date):
    """Calendar days from start to end, both included."""
    _check_range(start_date, end_date)
    return (end_date - start_date).days + 1


def days_in_month(year, month):
    return calendar.monthrange(year, month)[1]


def weeks_in_month(year, month):
    """The month's exact length in weeks: days in the month / 7 (February 2026: 28/7 = 4.0)."""
    return days_in_month(year, month) / 7


def count_weekdays_in_range(start_date, end_date, weekdays):
    """How many days from start to end (both included) fall on the given weekdays (0 = Monday ... 6 = Sunday)."""
    _check_range(start_date, end_date)
    wanted = set(weekdays)
    if not wanted <= set(ALL_DAYS):
        raise ValueError(f"weekdays must be 0-6, got {weekdays}")
    total = days_in_range(start_date, end_date)
    full_weeks, rest = divmod(total, 7)
    count = full_weeks * len(wanted)
    for i in range(rest):
        if (start_date + timedelta(days=full_weeks * 7 + i)).weekday() in wanted:
            count += 1
    return count


def count_weekdays_in_month(year, month, weekdays):
    """How many of the given weekdays fall in that month (February 2026, Monday to Friday: 20)."""
    return count_weekdays_in_range(date(year, month, 1), date(year, month, days_in_month(year, month)), weekdays)


def month_end(year, month):
    return date(year, month, days_in_month(year, month))


def most_recent(year_or_none, month, today=None):
    """(year, month). A year the worker said is kept; "February" with no year is the most recent February that
    has already ended (on 8 December 2026: February 2026; "December": December 2025)."""
    if year_or_none:
        return int(year_or_none), month
    today = today or date.today()
    year = today.year
    if month_end(year, month) >= today:
        year -= 1
    return year, month


def weekdays_for(days_per_week, off=None):
    """The weekdays a worker means by "hafte mein N din". 7 is every day, 6 is Monday to Saturday (Sunday
    off), 5 is Monday to Friday. A named day off ("Sunday chhutti") is taken out of all seven. Other counts
    have no standard set: None, and the caller asks which days."""
    if off:
        return [d for d in ALL_DAYS if d not in set(off)]
    return {7: ALL_DAYS, 6: MON_SAT, 5: MON_FRI}.get(days_per_week)
