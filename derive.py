"""Derivation: turn what the worker actually said (observations) into the four canonical numbers.

Pure Python, no LLM, no I/O. The LLM (or the rules reader in observe.py) only tags what was said;
this module does every conversion, and records the formula it used so the agent can say it aloud
and the worker can confirm it. Nothing derived is used until the worker confirms it.

    derive(observations) -> {"canonical": {...}, "derivation": {...}, "ambiguity": [...]}

Observation types (each a dict with "type" plus these fields):
    period         {value: 6 | "5-6", unit: "month" | "week" | "day", range: [5, 6] | None}
    frequency      {days_per_week: 5, explicit_off: ["Sunday"] | None}
    explicit_days  {value: 26}
    rate           {value: 700, per: "day" | "week" | "month" | "trip", range: [600, 700] | None}
    wage           {amount: 10000, unit: "day" | "week" | "month"}   (same as rate; "my monthly wage is ₹10,000")
    month_name     {month: 2, year: 2026 | None}    ("February [2026]": the month the dispute is about)
    date_range     {start: "2026-07-01", end: "2026-07-14"}   ("1 July se 14 July": counted on the calendar)
    weekdays       {days: [0, 1, 2, 3, 4]}          ("Somvaar se Shukravaar"; 0 = Monday)
    trips          {per_day: 4}                     (answers "ek din mein kitne trip?")
    advance        {value: 5000, ambiguous: bool}
    payment        {value: 3000}
    deduction      {value: 200, reason: "khana"}
    bonus          {value: 1000, promised: bool}
    context        {text: "hospital", category: "health" | "threat" | "question" | "emotion" | ...}
Any observation may carry "confirmed": True (the worker agreed to it) and "turn": n.
"""

# Fallback assumptions, used only when the worker cannot give dates, a month or a week count. Every entry that
# uses one carries "assumption_used": True, and the read-back says the assumption out loud before the worker's yes.
WORK_DAYS_PER_MONTH = 26          # fallback assumption: working days in a month, said aloud and confirmed
WEEKS_PER_MONTH = 4.33            # fallback assumption: weeks in a month with no dates, said aloud and confirmed
DEFAULT_DAYS_PER_WEEK = 6         # fallback assumption: working days in a week when unsaid, said aloud
SLOTS = ("days", "rate", "advance", "payments")
from datetime import date

import calendar_utils as cu
import wage_math
from wage_math import DEFAULT_AGREED_DAYS

TYPES = ("period", "frequency", "explicit_days", "rate", "trips", "advance", "payment", "deduction", "bonus",
         "context", "overtime_hours", "overtime_days", "wage", "month_name", "agreed_days", "date_range", "weekdays")


# ---------- monthly wage (FIX A/B): a full month's wage is the month's earning, never wage ÷ 26 × days ----------
MONTH_WEEKS = 4.3       # fallback assumption for a month with no name (about 30/7); said aloud whenever used


class DatesKnown(AssertionError):
    """A month assumption was reached while the worker's exact dates are known: a bug, never a fallback."""


def weeks_in_month(month=None, year=None, dates=None):
    """A named month's exact length in weeks from the calendar (February 2026: 28/7 = 4.0; July: 31/7 = 4.43). With the
    worker's dates, the weeks of those dates. A month with no name and no dates has no calendar: the fallback
    assumption MONTH_WEEKS, said aloud. That fallback is unreachable when dates are known (guard below)."""
    if dates and dates[0] and dates[1]:
        start, end = date.fromisoformat(str(dates[0])), date.fromisoformat(str(dates[1]))
        if not month:
            return round(cu.days_in_range(start, end) / 7, 2)
        return round(cu.weeks_in_month(start.year if start.month == month else end.year, month), 2)
    if not month:
        return _month_assumption(dates)
    return round(cu.weeks_in_month(*cu.most_recent(year, month)), 2)


def _month_days(year, month, days_per_week, weekdays=None):
    """(working days of a month, how known): the named weekdays or a standard set counted on the calendar; days a
    week with no set named: (days in the month ÷ 7) × days a week, "approx" (said aloud with "kareeb"); neither:
    Monday to Friday on the calendar."""
    days = weekdays or (cu.weekdays_for(days_per_week) if days_per_week else None)
    if days:
        return cu.count_weekdays_in_month(year, month, days), "calendar", days
    if days_per_week:
        return round(cu.days_in_month(year, month) / 7 * days_per_week), "approx", None
    return cu.count_weekdays_in_month(year, month, cu.MON_FRI), "calendar", cu.MON_FRI


def monthly_plan(monthly, months=None, days_per_week=None, month=None, days_worked=None, agreed_days=None, year=None,
                 dates=None, weekdays=None, cal_approx=False, days_said=False):
    """The monthly-wage case. Full month(s): expected = months × monthly wage (days a week × weeks in the
    month are context for the read-back, never a multiplier). A stated day count in one month (Fix 3):
    expected = monthly ÷ agreed days × days worked (calendar days in the date range when dates are given, or
    range weekdays only if weekdays were named; agreed days 26 when unsaid, and said aloud).
    `count` / `amount` are what the facts hold (days, rate): months and the monthly wage, or days worked
    and the monthly wage; the calculation always goes through plan_case(), never days × rate."""
    months = 1 if months is None else months
    if dates and dates[0] and not month:                 # the worker's dates name the month: never a 4.3 month
        start = date.fromisoformat(str(dates[0]))
        month, year = start.month, start.year
    weeks = weeks_in_month(month, year, dates)
    work_days = round(days_per_week * weeks * months) if days_per_week else None
    named = (weekdays or cu.weekdays_for(days_per_week)) if days_per_week and month and months == 1 else None
    if named:                                            # one named month: its weekdays counted on the calendar
        work_days = cu.count_weekdays_in_month(*cu.most_recent(year, month), named)
    plan = {"unit": "month", "monthly": round(monthly), "months": months, "month": month,
            "days_per_week": days_per_week, "weeks": weeks, "work_days": work_days,
            "count": months, "amount": round(monthly)}
    if days_worked is not None and months == 1:
        agreed, source = (round(agreed_days), "said") if agreed_days else (DEFAULT_AGREED_DAYS, "assumed")
        if not agreed_days and dates and dates[0] and dates[1]:
            start, end = date.fromisoformat(str(dates[0])), date.fromisoformat(str(dates[1]))
            if weekdays:
                agreed = cu.count_weekdays_in_range(start, end, weekdays)
                source = "range_weekdays"
                plan.update(agreed_year=start.year, agreed_weekdays=weekdays,
                            agreed_range=(str(dates[0]), str(dates[1])),
                            agreed_range_days=cu.days_in_range(start, end))
            elif days_per_week and cal_approx:
                y, m = cu.most_recent(year, month or start.month)
                agreed, source, days = _month_days(y, m, days_per_week, weekdays)
                plan.update(agreed_year=y, agreed_weekdays=days, agreed_month_days=cu.days_in_month(y, m))
            else:
                agreed = cu.days_in_range(start, end)
                source = "range"
                plan.update(agreed_year=start.year,
                            agreed_range=(str(dates[0]), str(dates[1])),
                            agreed_range_days=agreed)
        elif not agreed_days and month:                  # a named month: its working days from the calendar, not 26
            y, m = cu.most_recent(year, month)
            agreed, source, days = _month_days(y, m, days_per_week, weekdays)
            plan.update(agreed_year=y, agreed_weekdays=days, agreed_month_days=cu.days_in_month(y, m))
        d = round(days_worked)
        plan.update(agreed_days=agreed, agreed_assumed=source == "assumed", agreed_source=source, days_worked=d,
                    days_said=bool(days_said), count=d, partial=d != agreed, work_days=d,
                    earned=wage_math.monthly_earned(round(monthly), agreed, d))
    return plan


def job_plan(total):
    """A lump sum agreed for the whole job ("10,000 poore kaam ka"): the earning is that sum, never split into days."""
    return {"unit": "job", "total": round(total), "count": 1, "amount": round(total),
            "formula": f"₹{round(total):,} for the whole job", "conversion": "none"}


def plan_base(plan):
    """The wage part of a plan's earning (before extras): months × monthly, monthly ÷ agreed × days, or
    weeks × weekly."""
    if plan["unit"] == "month" and plan.get("days_worked") is not None:
        return plan["earned"]
    return plan["count"] * plan["amount"]


def plan_case(plan, advance=0, payments=0, overtime_hours=0, overtime_rate=0, deductions=0, bonus=0):
    """The case for a monthly or weekly plan, computed by wage_math (never days × rate on the facts)."""
    if plan["unit"] == "month":
        return wage_math.calculate_monthly(plan["monthly"], plan.get("agreed_days") or DEFAULT_AGREED_DAYS,
                                           plan.get("days_worked"), advance, payments, overtime_hours,
                                           overtime_rate, deductions, bonus, months=plan["months"])
    return wage_math.calculate_wages(plan["count"], plan["amount"], advance, payments, overtime_hours,
                                     overtime_rate, deductions, bonus)


def _month_assumption(dates=None):
    """The 4.3-weeks month (MONTH_WEEKS): the only door to it. Raises when the worker's dates are known."""
    if dates and any(dates):
        raise DatesKnown("4.3 weeks a month with dates known")
    return MONTH_WEEKS


def monthly_overtime_hours(per_week, month=None, months=1, year=None, dates=None):
    """Overtime said per week, for a dispute that is a month: per week × weeks in the month (a named month from
    the calendar, February 2026 4.0; with no month named, the fallback 4.3) × months. Returns (total hours,
    weeks used); the read-back says the weeks."""
    weeks = weeks_in_month(month, year, dates)
    if dates and dates[0] and not month:          # the worker's own dates: their weeks, once (not × months)
        return round(per_week * weeks), weeks
    return round(per_week * weeks * (months or 1)), weeks


def weekly_plan(weekly, weeks=None, days_per_week=None):
    """The weekly-wage case for whole weeks with no day count said: expected = weeks × weekly wage
    (no week -> day -> week conversion, which loses rupees: ₹5,000/6 × 6 = ₹4,998). Days a week are
    context only."""
    weeks = 1 if weeks is None else weeks
    return {"unit": "week", "weekly": round(weekly), "count": weeks, "amount": round(weekly),
            "days_per_week": days_per_week, "work_days": round(days_per_week * weeks) if days_per_week else None,
            "formula": f"weekly wage ₹{round(weekly):,} for the week" if weeks == 1
            else f"weekly wage ₹{round(weekly):,} × {weeks} weeks", "conversion": "none"}


def _whole_weeks(period):
    """1 for no period; the week count when it is a whole number of weeks; None otherwise."""
    if not period:
        return 1
    if period.get("unit") != "week" or period.get("range") or isinstance(period["value"], str):
        return None
    v = _num(period["value"])
    return int(v) if v and float(v).is_integer() else None


def _whole_months(period):
    """1 for no period; the month count when it is a whole number of months; None otherwise (weeks, days,
    a range, or half a month: those are shorter or partial, so the daily rate is used)."""
    if not period:
        return 1
    if period.get("unit") != "month" or period.get("range"):
        return None
    v = _num(period["value"]) if not isinstance(period["value"], str) else None
    return int(v) if v and float(v).is_integer() else None
# a rate "per": "hour" is an overtime rate: derive_rate() never turns it into a daily rate


def _num(v):
    return int(v) if float(v).is_integer() else float(v)


def _fmt(v):
    v = _num(v)
    return str(v) if isinstance(v, int) else f"{v:g}"


def _last(observations, kind):
    found = [o for o in observations if o.get("type") == kind]
    return found[-1] if found else None


def _span(o):
    """(low, high) of an observation's value: a range, or one number twice."""
    rng = o.get("range")
    if isinstance(rng, (list, tuple)) and len(rng) == 2:
        return _num(rng[0]), _num(rng[1])
    v = o.get("value")
    if isinstance(v, str) and "-" in v:
        lo, hi = v.split("-", 1)
        return _num(lo), _num(hi)
    return _num(v), _num(v)


def _period_text(o):
    lo, hi = _span(o)
    n = _fmt(lo) if lo == hi else f"{_fmt(lo)}-{_fmt(hi)}"
    return n, {"month": "mo", "week": "wk", "day": "d"}[o.get("unit", "day")]


DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_NAMES_HI = ("Somvaar", "Mangalvaar", "Budhvaar", "Guruvaar", "Shukravaar", "Shanivaar", "Ravivaar")
DAY_NAMES_DEVA = ("सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार")


def days_text(days, names=DAY_NAMES):
    """[0..4] -> "Monday to Friday"; all seven -> "all 7 days"; others listed."""
    days = sorted(days)
    if len(days) == 7:
        return {DAY_NAMES: "all 7 days", DAY_NAMES_HI: "saaton din", DAY_NAMES_DEVA: "सातों दिन"}[names]
    if len(days) > 2 and days == list(range(days[0], days[-1] + 1)):
        joiner = {DAY_NAMES: " to ", DAY_NAMES_HI: " se ", DAY_NAMES_DEVA: " से "}[names]
        return names[days[0]] + joiner + names[days[-1]]
    return ", ".join(names[d] for d in days)


def _weekday_set(observations):
    """(weekdays, how they were known) from what was said: the days named ("Somvaar se Shukravaar"), or days a
    week with a standard set (7 all, 6 Monday to Saturday or the named day off, 5 Monday to Friday); else
    (None, None) and the worker is asked which days."""
    named = _last(observations, "weekdays")
    if named:
        return sorted(named["days"]), "named"
    freq = _last(observations, "frequency")
    if freq:
        off = [DAY_NAMES.index(d) for d in (freq.get("explicit_off") or []) if d in DAY_NAMES]
        days = cu.weekdays_for(_num(freq["days_per_week"]), off or None)
        if days:
            return days, "per week"
    return None, None


def _ask_weekdays():
    return {"slot": "days", "kind": "weekdays", "blocking": True,
            "question": ("Hafte mein kaunse din kaam kiya? Somvaar se Shukravaar, ya sab saat din?",
                         "हफ़्ते में कौन-से दिन काम किया? सोमवार से शुक्रवार, या सब सात दिन?")}


def _ask_range_days():
    return {"slot": "days", "kind": "range_days", "blocking": True,
            "question": ("Is avadhi mein aapne kitne din kaam kiya?",
                         "इस अवधि में आपने कितने दिन काम किया?")}


def calendar_days(observations):
    """(entry, ambiguity) for days counted on the calendar from exact dates or one named month, or (None, [])
    when no date was said. The count is Python's (calendar_utils); the worker only gave dates and weekdays."""
    rng = _last(observations, "date_range")
    month = next((o for o in reversed(observations) if o.get("type") == "month_name"), None)
    period = _last(observations, "period")
    if rng:
        start, end = date.fromisoformat(rng["start"]), date.fromisoformat(rng["end"])
        total = cu.days_in_range(start, end)
        days, how = _weekday_set(observations)
        if days is None:
            freq = _last(observations, "frequency")
            if freq and _num(freq["days_per_week"]) == 3.5:          # alternate days
                v = (total + 1) // 2
                return _cal_entry(v, "dates", f"{start} to {end}: {total} days, alternate days = {v}",
                                  {"start": rng["start"], "end": rng["end"], "total": total, "alternate": True}), []
            if freq and 0 < _num(freq["days_per_week"]) < 7:
                # days a week with no days named: which days is not known, so (days ÷ 7) × days a week, said with
                # "kareeb" and confirmed ("5 November se 20 November, 16 din, hafte mein 4 din — kareeb 9 din")
                dpw = _num(freq["days_per_week"])
                v = round(total / 7 * dpw)
                return _cal_entry(v, "dates", f"{start} to {end}: {total} days ÷ 7 × {_fmt(dpw)} d/wk ≈ {v}",
                                  {"start": rng["start"], "end": rng["end"], "total": total, "approx": True,
                                   "days_per_week": dpw}), []
            return None, [_ask_range_days()]
        v = cu.count_weekdays_in_range(start, end, days)
        return _cal_entry(v, "dates", f"{start} to {end}: {total} days, {days_text(days)} = {v} (calendar)",
                          {"start": rng["start"], "end": rng["end"], "total": total, "weekdays": days,
                           "weekdays_from": how, "whole_months": bool(rng.get("whole_months"))}), []
    one_month = not period or (period.get("unit") == "month" and _span(period) == (1, 1))
    if month and one_month and (month.get("year") or period):
        year, mo = cu.most_recent(month.get("year"), month["month"])
        days, how = _weekday_set(observations)
        if days is None:
            return None, [_ask_weekdays()]
        v = cu.count_weekdays_in_month(year, mo, days)
        return _cal_entry(v, "month", f"{year}-{mo:02d}: {days_text(days)} = {v} (calendar)",
                          {"year": year, "month": mo, "total": cu.days_in_month(year, mo), "weekdays": days,
                           "weekdays_from": how}), []
    return None, []


def _cal_entry(v, path, formula, cal):
    return {"value": v, "formula": formula, "source": "calendar", "path": path, "calendar": cal,
            "confirmed": False, "assumption": None, "assumption_used": False}


def derive_days(observations):
    """(entry, ambiguity list) for days, or (None, ambiguity) when it cannot be derived yet. Each entry says
    its path: "said" (the worker's own count), "dates" / "month" (counted on the calendar), "weeks" (weeks ×
    days a week, both said), or "assumption" (a fallback number the worker never said: assumption_used is
    True and the read-back says it out loud before the worker's yes)."""
    amb = []
    explicit = _last(observations, "explicit_days")
    if explicit:
        v = round(_num(explicit["value"]))
        return {"value": v, "formula": f"{v} (worker said)", "source": "worker said", "path": "said",
                "confirmed": True, "assumption": None, "assumption_used": False}, amb
    entry, amb = calendar_days(observations)
    if entry or amb:
        return entry, amb
    if _last(observations, "date_range"):        # dates known: the calendar decides; the 4.33 month is unreachable
        return None, amb
    period, freq = _last(observations, "period"), _last(observations, "frequency")
    if not period:
        if freq:
            amb.append({"slot": "days", "kind": "need_period", "blocking": True,
                        "question": ("Hafte mein {d} din. Aise kitne hafte ya mahine kaam kiya?".format(
                            d=_fmt(freq["days_per_week"])),
                                     "हफ़्ते में {d} दिन। ऐसे कितने हफ़्ते या महीने काम किया?".format(
                            d=_fmt(freq["days_per_week"])))})
        return None, amb
    lo, hi = _span(period)
    n, unit = _period_text(period)
    if lo != hi:
        # The first proposal uses the upper end the worker named; the confirmation line names the
        # range, so "nahi, 5 mahine" corrects it. Only a bare "nahi" makes the agent ask which end.
        amb.append({"slot": "days", "kind": "range", "blocking": False, "options": [lo, hi],
                    "question": (f"{_fmt(lo)} ya {_fmt(hi)}, kaunsa?", f"{_fmt(lo)} या {_fmt(hi)}, कौन-सा?")})
    used = hi
    used_note = f" ({_fmt(hi)} used)" if lo != hi else ""
    unit_full = period.get("unit", "day")
    if unit_full == "day":
        v = round(used)
        return {"value": v, "formula": f"{n} d", "source": "worker said", "path": "said", "confirmed": lo == hi,
                "assumption": None, "assumption_used": False}, amb
    if freq:
        dpw = _num(freq["days_per_week"])
        if unit_full == "month":
            # fallback assumption: a month with no dates is WEEKS_PER_MONTH weeks; said aloud, asked after the dates
            if _last(observations, "date_range"):
                raise DatesKnown("4.33 weeks a month with dates known")
            v = round(used * WEEKS_PER_MONTH * dpw)
            return {"value": v, "formula": f"{n} mo{used_note} × {WEEKS_PER_MONTH} wk × {_fmt(dpw)} d/wk ≈ {v}",
                    "source": "period × frequency", "path": "assumption", "confirmed": False,
                    "assumption": f"{WEEKS_PER_MONTH} weeks/month (no dates given), confirm with worker",
                    "assumption_used": True}, amb
        v = round(used * dpw)                    # weeks × days a week, both said: exact, no calendar needed
        return {"value": v, "formula": f"{n} wk{used_note} × {_fmt(dpw)} d/wk = {v}", "source": "period × frequency",
                "path": "weeks", "confirmed": False, "assumption": None, "assumption_used": False}, amb
    if unit_full == "month":
        v = round(used * WORK_DAYS_PER_MONTH)
        return {"value": v, "formula": f"{n} mo{used_note} × {WORK_DAYS_PER_MONTH} d/mo ≈ {v}",
                "source": "period only", "path": "assumption", "confirmed": False,
                "assumption": f"{WORK_DAYS_PER_MONTH} working days/month, confirm with worker",
                "assumption_used": True}, amb
    v = round(used * DEFAULT_DAYS_PER_WEEK)
    return {"value": v, "formula": f"{n} wk{used_note} × {DEFAULT_DAYS_PER_WEEK} d/wk = {v}",
            "source": "period only", "path": "assumption", "confirmed": False,
            "assumption": f"{DEFAULT_DAYS_PER_WEEK} working days/week, confirm with worker",
            "assumption_used": True}, amb


RANGE_WORDS = {"day": ("roz ke kitne tay hue the?", "रोज़ के कितने तय हुए थे?"),
               "week": ("hafte ke kitne tay hue the?", "हफ़्ते के कितने तय हुए थे?"),
               "month": ("mahine ke kitne tay hue the?", "महीने के कितने तय हुए थे?"),
               "trip": ("ek trip ke kitne tay hue the?", "एक ट्रिप के कितने तय हुए थे?")}


def derive_rate(observations):
    amb = []
    # an hourly (overtime) rate is never the regular rate: the last regular rate decides
    rate = _last([o for o in observations if o.get("per") != "hour"], "rate")
    if not rate:
        return None, amb
    lo, hi = _span(rate)
    if lo != hi:
        amb.append({"slot": "rate", "kind": "range", "blocking": True, "options": [lo, hi],
                    "question": (f"{_fmt(lo)} ya {_fmt(hi)}: {RANGE_WORDS.get(rate.get('per', 'day'), RANGE_WORDS['day'])[0]}",
                                 f"{_fmt(lo)} या {_fmt(hi)}: {RANGE_WORDS.get(rate.get('per', 'day'), RANGE_WORDS['day'])[1]}")})
        return None, amb
    per = rate.get("per", "day")
    v = _num(lo)
    if per == "day":
        return {"value": round(v), "formula": f"{_fmt(v)}/day (worker said)", "source": "worker said",
                "confirmed": True, "assumption": None, "assumption_used": False}, amb
    freq = _last(observations, "frequency")
    if per == "week" and freq and 0 < _num(freq["days_per_week"]) <= 7:
        n = _num(freq["days_per_week"])        # the worker's own days a week: a division of two said numbers
        d = round(v / n)
        return {"value": d, "formula": f"{_fmt(v)}/wk ÷ {_fmt(n)} d (worker said) ≈ {d}/day", "source": "per week",
                "path": "said", "confirmed": True, "assumption": None, "assumption_used": False}, amb
    if per == "week":
        d = round(v / DEFAULT_DAYS_PER_WEEK)
        return {"value": d, "formula": f"{_fmt(v)}/wk ÷ {DEFAULT_DAYS_PER_WEEK} d ≈ {d}/day", "source": "per week",
                "confirmed": False, "assumption": f"{DEFAULT_DAYS_PER_WEEK} working days/week", "assumption_used": True}, amb
    if per == "month":
        d = round(v / WORK_DAYS_PER_MONTH)
        return {"value": d, "formula": f"{_fmt(v)}/mo ÷ {WORK_DAYS_PER_MONTH} d ≈ {d}/day", "source": "per month",
                "confirmed": False, "assumption": f"{WORK_DAYS_PER_MONTH} working days/month", "assumption_used": True}, amb
    if per == "trip":
        trips = _last(observations, "trips")
        if trips:
            t = _num(trips["per_day"])
            d = round(v * t)
            return {"value": d, "formula": f"{_fmt(v)}/trip × {_fmt(t)} trips/day = {d}/day", "source": "per trip",
                    "confirmed": False, "assumption": None, "assumption_used": False}, amb
        amb.append({"slot": "rate", "kind": "trips_per_day", "blocking": True,
                    "question": ("Ek din mein kitne trip hote the?", "एक दिन में कितने ट्रिप होते थे?")})
    return None, amb


def _sum(observations, kind, skip_ambiguous=False):
    vals = [o for o in observations if o.get("type") == kind and not (skip_ambiguous and o.get("ambiguous"))]
    return (sum(round(_num(o["value"])) for o in vals), True) if vals else (0, False)


def derive(observations):
    """canonical numbers, how each was derived, and what still needs the worker's word."""
    observations = [o for o in observations or [] if isinstance(o, dict) and o.get("type") in TYPES]
    observations = [{"type": "rate", "value": o["amount"], "per": o.get("unit", "day"), "range": None,
                     **{k: v for k, v in o.items() if k in ("confirmed", "turn")}}
                    if o["type"] == "wage" else o for o in observations]
    canonical, derivation, ambiguity = {}, {}, []
    for slot, fn in (("days", derive_days), ("rate", derive_rate)):
        entry, amb = fn(observations)
        ambiguity += amb
        if entry:
            confirmed_obs = any(o.get("confirmed") for o in observations
                                if o.get("type") in ({"days": ("explicit_days", "period", "frequency"),
                                                      "rate": ("rate", "trips")}[slot]))
            entry["confirmed"] = entry["confirmed"] or confirmed_obs
            derivation[slot] = entry
            canonical[slot] = entry["value"]
    # FIX A: a monthly wage for whole months (no partial day count said) is the earning itself
    rate_o = _last([o for o in observations if o.get("per") != "hour"], "rate")
    months = _whole_months(_last(observations, "period"))
    said_days = _last(observations, "explicit_days")
    p = _last(observations, "period")
    if not months and said_days and p and not p.get("range") and not isinstance(p.get("value"), str) and (
            p.get("unit") == "week" or (p.get("unit") == "month" and _num(p["value"]) < 1)):
        months = 1           # "aadha mahina" / "2 hafte" with the days worked said: a part of one month
    rng = _last(observations, "date_range")
    worked, cal = (_num(said_days["value"]) if said_days else None), None
    if rng and rate_o and rate_o.get("per") == "month" and not rate_o.get("range"):
        # the worker's dates decide the months, never an assumed month: whole calendar months are months × the
        # monthly wage; part of one month is ÷ calendar days in the range × the days worked
        start, end = date.fromisoformat(rng["start"]), date.fromisoformat(rng["end"])
        if start.day == 1 and end == cu.month_end(end.year, end.month) and not said_days:
            months, worked = (end.year - start.year) * 12 + end.month - start.month + 1, None
        elif (start.year, start.month) == (end.year, end.month) and (
                worked is not None or (derivation.get("days") or {}).get("calendar")):
            cal = (derivation.get("days") or {}).get("calendar")
            months, worked = 1, worked if worked is not None else derivation["days"]["value"]
        else:
            months = None    # part of several months: no monthly plan (the daily figure, said aloud)
    if rate_o and rate_o.get("per") == "month" and not rate_o.get("range") and months and \
            (not said_days or months == 1):
        freq, mname = _last(observations, "frequency"), _last(observations, "month_name")
        agreed = _last(observations, "agreed_days")
        named = _last(observations, "weekdays")
        plan = monthly_plan(_num(rate_o["value"]), months, _num(freq["days_per_week"]) if freq else None,
                            mname["month"] if mname else None,
                            days_worked=worked,
                            agreed_days=_num(agreed["value"]) if agreed else None,
                            year=mname.get("year") if mname else None,
                            dates=(rng["start"], rng["end"]) if rng else None,
                            weekdays=sorted(named["days"]) if named else None,
                            cal_approx=bool(cal and cal.get("approx")),
                            days_said=bool(said_days))
        if cal and cal.get("approx"):            # which days was not said: the days worked are "kareeb", said aloud
            plan["worked_approx"] = {"start": cal["start"], "end": cal["end"], "total": cal["total"],
                                     "days_per_week": cal["days_per_week"]}
        ambiguity = [a for a in ambiguity if a["slot"] not in ("days", "rate")]
        canonical.update(days=plan["count"], rate=plan["monthly"], wage_plan=plan)
        derivation["days"] = {"value": plan["count"], "formula": (
            f"{plan['count']} of {plan['agreed_days']} agreed days (monthly ÷ agreed days × days worked)"
            if plan.get("days_worked") is not None else f"{months} mo (monthly wage, not split into days)"),
            "source": "monthly wage", "confirmed": True, "path": "said",
            "assumption": f"{DEFAULT_AGREED_DAYS} agreed working days/month" if plan.get("agreed_assumed") else None,
            "assumption_used": bool(plan.get("agreed_assumed"))}       # fallback 26, said aloud in the read-back
        derivation["rate"] = {"value": plan["monthly"], "formula": f"{plan['monthly']}/mo (worker said)",
                              "source": "worker said", "confirmed": True, "assumption": None, "assumption_used": False}
    period_o = _last(observations, "period")
    if rate_o and rate_o.get("per") == "month" and not rate_o.get("range") and not said_days and period_o \
            and period_o.get("unit") == "month" and period_o.get("range"):
        # a monthly wage over "kuch 5-6 mahine": never a day count or a daily rate (156 din, 577 roz);
        # one period question: how many months are owed. The answer makes a monthly plan (months × wage).
        lo, hi = (_fmt(v) for v in _span(period_o))
        for slot in ("days", "rate"):
            canonical.pop(slot, None)
            derivation.pop(slot, None)
        ambiguity = [a for a in ambiguity if a["slot"] not in ("days", "rate")]
        ambiguity.append({"slot": "days", "kind": "months_range", "blocking": True, "options": [lo, hi],
                          "question": (f"{lo} ya {hi} mahine — kitne mahine ka paisa baaki hai?",
                                       f"{lo} या {hi} महीने — कितने महीने का पैसा बाकी है?")})
    if rate_o and rate_o.get("per") == "job" and not rate_o.get("range"):
        # a lump sum for the whole job ("10,000 poore kaam ka"): the earning is that sum; no days, no daily rate
        plan = job_plan(_num(rate_o["value"]))
        ambiguity = [a for a in ambiguity if a["slot"] not in ("days", "rate")]
        canonical.update(days=1, rate=plan["total"], wage_plan=plan)
        derivation["days"] = {"value": 1, "formula": "the whole job (lump sum, not split into days)", "source": "job total",
                              "confirmed": True, "assumption": None, "path": "said", "assumption_used": False}
        derivation["rate"] = {"value": plan["total"], "formula": plan["formula"], "source": "worker said",
                              "confirmed": True, "assumption": None, "assumption_used": False}
    # a weekly wage for whole weeks with no day count said: the earning is the weekly wage itself.
    # "4 days this week" (a day count) keeps the daily path, with its assumption said aloud.
    weeks = _whole_weeks(_last(observations, "period"))
    rng = _last(observations, "date_range")
    if weeks == 1 and not _last(observations, "period") and rng and rng.get("start") and rng.get("end"):
        # the worker's own dates decide the weeks, never "one week" by default: 1-14 July is 2 whole weeks; 5-20
        # November (16 days) is not whole weeks, so the daily path counts the days worked on the calendar
        from datetime import date as _date
        span = (_date.fromisoformat(rng["end"]) - _date.fromisoformat(rng["start"])).days + 1
        weeks = span // 7 if span % 7 == 0 else (1 if span <= 7 else None)
    # whole weeks of days at a weekly wage ("6 days" of a 6-day week): the weekly wage itself, never weekly ÷ days ×
    # days (₹5,000 / 6 = ₹833, × 6 = ₹4,998 loses ₹2). Needs the days a week said; other day counts stay daily.
    freq_o, days_o = _last(observations, "frequency"), _last(observations, "explicit_days")
    if rate_o and rate_o.get("per") == "week" and not rate_o.get("range") and freq_o and days_o and \
            not days_o.get("range") and isinstance(days_o.get("value"), (int, float)):
        # the days a week the worker said (or the 6-day week conversation.py assumes out loud when they cannot say)
        n, said = _num(freq_o["days_per_week"]), _num(days_o["value"])
        if n and float(n).is_integer() and float(said).is_integer() and said >= n and said % n == 0:
            weeks = int(said // n)
            days_o = None                             # the plan below takes it as whole weeks
    if rate_o and rate_o.get("per") == "week" and not rate_o.get("range") and weeks and \
            not days_o:
        freq = _last(observations, "frequency")
        plan = weekly_plan(_num(rate_o["value"]), weeks, _num(freq["days_per_week"]) if freq else None)
        ambiguity = [a for a in ambiguity if a["slot"] not in ("days", "rate")]
        canonical.update(days=weeks, rate=plan["weekly"], wage_plan=plan)
        derivation["days"] = {"value": weeks, "formula": f"{weeks} wk (weekly wage, not split into days)",
                              "source": "weekly wage", "confirmed": True, "assumption": None, "path": "said",
                              "assumption_used": False}
        derivation["rate"] = {"value": plan["weekly"], "formula": plan["formula"],
                              "source": "worker said", "confirmed": True, "assumption": None, "assumption_used": False}
    advance, has_adv = _sum(observations, "advance", skip_ambiguous=True)
    for o in observations:
        if o.get("type") == "advance" and o.get("ambiguous"):
            v = _fmt(o["value"])
            ambiguity.append({"slot": "advance", "kind": "is_advance", "blocking": True, "value": o["value"],
                              "question": (f"Kya woh {v} rupaye aapki mazdoori mein se kaate gaye ya katenge?",
                                           f"क्या वह {v} रुपये आपकी मज़दूरी में से काटे गए या कटेंगे?")})
    if has_adv:
        canonical["advance"] = advance
        derivation["advance"] = {"value": advance, "formula": f"{advance} (worker said)", "source": "worker said",
                                 "confirmed": True, "assumption": None, "assumption_used": False}
    payments, has_pay = _sum(observations, "payment")
    if has_pay:
        canonical["payments"] = payments
        derivation["payments"] = {"value": payments, "formula": f"{payments} (worker said)",
                                  "source": "worker said", "confirmed": True, "assumption": None, "assumption_used": False}
    deductions, has_ded = _sum(observations, "deduction")
    bonus, has_bonus = _sum(observations, "bonus")
    if has_ded:
        canonical["deductions"] = deductions
    if has_bonus:
        canonical["bonus"] = bonus
    if all(s in canonical for s in SLOTS):
        plan = canonical.get("wage_plan")
        base = plan_base(plan) if plan else canonical["days"] * canonical["rate"]   # never days × a monthly wage
        expected = base + bonus - deductions
        received = canonical["advance"] + canonical["payments"]
        canonical.update(expected=expected, received=received, outstanding=max(0, expected - received))
    return {"canonical": canonical, "derivation": derivation, "ambiguity": ambiguity,
            "assumption_used": any(e.get("assumption_used") for e in derivation.values())}


# ---------- contradictions: a new observation that disagrees with a stored one ----------

_COMPARE = {"explicit_days": lambda o: _span(o), "rate": lambda o: (_span(o), o.get("per", "day")),
            "frequency": lambda o: _num(o["days_per_week"]), "period": lambda o: (_span(o), o.get("unit"))}


def contradiction(stored, new):
    """{"slot", "old", "new"} when `new` disagrees with the latest stored observation of its type
    (and is not marked as a correction), else None. Nothing is overwritten here."""
    kind = new.get("type")
    if kind not in _COMPARE or new.get("correction") or new.get("per") == "hour":
        return None
    old = _last([o for o in stored if o.get("per") != "hour"], kind)
    if not old or _COMPARE[kind](old) == _COMPARE[kind](new):
        return None
    return {"slot": kind, "old": old, "new": new}


def describe(o):
    """Short Hinglish words for an observation, for "Aapne pehle X kaha, ab Y"."""
    if o.get("said"):                     # an inferred number ("pichhle mahine se"): the worker's words, not ours
        return tuple(o["said"])
    kind = o.get("type")
    if kind == "explicit_days":
        return (f"{_fmt(o['value'])} din", f"{_fmt(o['value'])} दिन")
    if kind == "frequency":
        d = _fmt(o["days_per_week"])
        return (f"hafte mein {d} din", f"हफ़्ते में {d} दिन")
    if kind == "rate":
        lo, hi = _span(o)
        n = _fmt(lo) if lo == hi else f"{_fmt(lo)}-{_fmt(hi)}"
        per = {"day": ("roz", "रोज़"), "week": ("hafte ke", "हफ़्ते के"), "month": ("mahine ke", "महीने के"),
               "trip": ("trip ke", "ट्रिप के"), "hour": ("ghante ke", "घंटे के"),
               "job": ("poore kaam ke", "पूरे काम के")}.get(o.get("per") or "day", ("", ""))   # fuzz I7: a lump sum
        return (f"{n} {per[0]}", f"{n} {per[1]}")
    if kind == "period":
        n, _ = _period_text(o)
        one = n == "1"
        unit = {"month": ("mahina" if one else "mahine", "महीना" if one else "महीने"),
                "week": ("hafta" if one else "hafte", "हफ़्ता" if one else "हफ़्ते"),
                "day": ("din", "दिन")}[o.get("unit", "day")]
        return (f"{n} {unit[0]}", f"{n} {unit[1]}")
    v = _fmt(o.get("value", 0))
    return (v, v)


# ---------- typed ledger: the agent's facts (Phase 67) ----------
# One kind per fact, so ₹500 an hour of overtime can never become the daily rate, and ₹5,000 a
# week is never taken as ₹5,000 a day. The agent (agent.py) records facts with the worker's own
# words; this function turns them into the numbers wage_math.calculate_wages() takes.

SINGLE = ("regular_days", "overtime_days", "overtime_hours", "daily_rate", "weekly_rate", "monthly_rate", "job_total",
          "overtime_rate_per_hour", "days_per_week", "period_months", "period_weeks", "dispute_month", "agreed_days")
SUMMED = ("advance", "payment", "deduction", "bonus")
KINDS = SINGLE + SUMMED
# Plausible ranges. A value outside one is not stored; the agent is told to check it with the worker
# ("₹1 crore a day" is a mishearing or a test, not a wage).
PLAUSIBLE = {"regular_days": (1, 366), "overtime_days": (1, 366), "overtime_hours": (1, 2000),
             "daily_rate": (50, 20_000), "weekly_rate": (300, 150_000), "monthly_rate": (1_000, 600_000),
             "job_total": (100, 10_000_000),
             "overtime_rate_per_hour": (10, 5_000), "days_per_week": (1, 7), "period_months": (0.5, 36),
             "period_weeks": (1, 160), "dispute_month": (1, 12), "agreed_days": (20, 31), "advance": (0, 10_000_000), "payment": (0, 10_000_000),
             "deduction": (0, 1_000_000), "bonus": (0, 1_000_000)}


def _ledger_latest(ledger, kind):
    found = [e for e in ledger if e.get("kind") == kind]
    return found[-1] if found else None


def derive_ledger(ledger):
    """{"facts": {days, rate, advance, payments} found so far, "extras": {overtime_hours, overtime_rate,
    deductions, bonus}, "assumptions": [(roman, devanagari, english)], "missing": [...], "questions": [...],
    "complete": bool}. Every conversion is the existing derive_days / derive_rate rule, so the A1 case
    (5-6 months, 5 days a week) is still 130 days."""
    # only the speaking worker's facts that still stand: superseded and withdrawn ones stay in memory
    # for the audit but are never counted, and another person's numbers never enter this hisaab
    ledger = [e for e in ledger or [] if e.get("kind") in KINDS and e.get("entity", "worker") == "worker"
              and e.get("status", "active") in ("active", "confirmed")]
    got = {k: _ledger_latest(ledger, k) for k in SINGLE}
    val = {k: (_num(e["value"]) if e else None) for k, e in got.items()}
    facts, extras, assumptions, missing, questions = {}, {}, [], [], []

    # FIX A: a monthly wage (and no daily or weekly one) for whole months, with no partial day count said:
    # the earning is months × the monthly wage; days a week × weeks is context only, never asked for
    months = 1 if val["period_months"] is None else (int(val["period_months"])
                                                      if float(val["period_months"]).is_integer() else None)
    plan = None
    # the worker's dates (a calendar count Python stored as the regular days): they decide the months, never 4.3
    cal = (got["regular_days"] or {}).get("calendar") or {}
    worked, dates, weekdays = val["regular_days"], None, cal.get("weekdays")
    if cal.get("start") and val["monthly_rate"] is not None:
        start, end = date.fromisoformat(cal["start"]), date.fromisoformat(cal["end"])
        dates = (cal["start"], cal["end"])
        if start.day == 1 and end == cu.month_end(end.year, end.month):
            months, worked = (end.year - start.year) * 12 + end.month - start.month + 1, None
        elif (start.year, start.month) != (end.year, end.month):
            months = None                    # part of several months: no monthly plan (the daily figure, said aloud)
        else:
            months = 1
    if val["job_total"] is not None and val["daily_rate"] is None and val["weekly_rate"] is None and \
            val["monthly_rate"] is None:            # a lump sum for the whole job: that sum, never split into days
        plan = job_plan(val["job_total"])
        facts["days"], facts["rate"] = 1, plan["total"]
    if not plan and val["monthly_rate"] is not None and val["daily_rate"] is None and val["weekly_rate"] is None and \
            val["period_weeks"] is None and months and (worked is None or months == 1):
        plan = monthly_plan(val["monthly_rate"], months, val["days_per_week"] or cal.get("days_per_week"),
                            int(val["dispute_month"]) if val["dispute_month"] else None,
                            days_worked=worked, agreed_days=val["agreed_days"], dates=dates, weekdays=weekdays)
        if cal.get("approx") and worked is not None:
            plan["worked_approx"] = {k: cal[k] for k in ("start", "end", "total", "days_per_week")}
        facts["days"], facts["rate"] = plan["count"], plan["monthly"]
    weeks = 1 if val["period_weeks"] is None else (int(val["period_weeks"])
                                                    if float(val["period_weeks"]).is_integer() else None)
    if not plan and val["weekly_rate"] is not None and val["daily_rate"] is None and val["monthly_rate"] is None \
            and val["regular_days"] is None and val["period_months"] is None and weeks:
        plan = weekly_plan(val["weekly_rate"], weeks, val["days_per_week"])
        facts["days"], facts["rate"] = weeks, plan["weekly"]
    # whole weeks worked at a weekly wage (6 days of a 6-day week): the full weekly wage, never weekly ÷ days × days
    # (₹5,000 / 6 = ₹833, × 6 = ₹4,998 loses ₹2). The same rule monthly_earned uses for a full month.
    dpw_full = val["days_per_week"] or DEFAULT_DAYS_PER_WEEK
    if not plan and val["weekly_rate"] is not None and val["daily_rate"] is None and val["monthly_rate"] is None \
            and val["regular_days"] is not None and val["period_months"] is None \
            and float(val["regular_days"]).is_integer() and float(dpw_full).is_integer() \
            and round(val["regular_days"]) >= dpw_full and round(val["regular_days"]) % round(dpw_full) == 0:
        plan = weekly_plan(val["weekly_rate"], round(val["regular_days"]) // round(dpw_full), round(dpw_full))
        facts["days"], facts["rate"] = plan["count"], plan["weekly"]
    # days: a stated count of regular days wins; else period × days a week (the A1 rule).
    # Overtime days are never added to regular days.
    days_entry, need_weekdays = None, False
    if plan:
        pass
    elif val["regular_days"] is not None:
        facts["days"] = round(val["regular_days"])
        cal = got["regular_days"].get("calendar")
        days_entry = {"value": facts["days"], "path": got["regular_days"].get("path") or "said",
                      "calendar": cal, "assumption_used": False}
        if cal:                          # counted on the calendar from the worker's dates: said in the read-back
            assumptions.append(_said_aloud(days_entry))
    else:
        obs = []
        if val["period_months"] is not None or val["period_weeks"] is not None:
            unit = "month" if val["period_months"] is not None else "week"
            e = got["period_months"] or got["period_weeks"]
            obs.append({"type": "period", "value": e["value"], "unit": unit, "range": e.get("range")})
        if val["days_per_week"] is not None:
            obs.append({"type": "frequency", "days_per_week": val["days_per_week"]})
        if val["dispute_month"] and val["period_weeks"] is None and val["period_months"] in (None, 1):
            obs.append({"type": "month_name", "month": int(val["dispute_month"])})   # its weekdays, from the calendar
        entry, amb = derive_days(obs)
        need_weekdays = any(a["kind"] == "weekdays" for a in amb)
        if entry:
            facts["days"] = entry["value"]
            days_entry = entry
            assumptions.append(_said_aloud(entry, obs))
        else:
            missing.append("regular_days")

    # regular daily rate: said per day, or from a weekly / monthly wage by the documented rule
    rates = [k for k in ("daily_rate", "weekly_rate", "monthly_rate") if val[k] is not None]
    if plan:
        rates = []                                     # the monthly wage is the rate, unconverted
    if len(rates) > 1:
        questions.append("rate_conflict")             # two regular rates: the worker says which one
    if "daily_rate" in rates:
        facts["rate"] = round(val["daily_rate"])
    elif "weekly_rate" in rates:
        dpw = val["days_per_week"]
        if dpw and dpw != DEFAULT_DAYS_PER_WEEK:
            d = round(val["weekly_rate"] / dpw)
            note = f"{_fmt(val['weekly_rate'])}/wk ÷ {_fmt(dpw)} d ≈ {d}/day"
        else:
            entry, _ = derive_rate([{"type": "rate", "value": val["weekly_rate"], "per": "week"}])
            d, note = entry["value"], entry["formula"]
        facts["rate"] = d
        w = _fmt(val["weekly_rate"])
        n = _fmt(dpw or DEFAULT_DAYS_PER_WEEK)
        assumptions.append((f"Hafte ke {w} ko {n} kaam ke din se baanta: roz ke {d}.",
                            f"हफ़्ते के {w} को {n} काम के दिन से बाँटा: रोज़ के {d}।",
                            f"₹{w} a week over {n} working days: ₹{d} a day."))
    elif "monthly_rate" in rates:
        entry, _ = derive_rate([{"type": "rate", "value": val["monthly_rate"], "per": "month"}])
        facts["rate"] = entry["value"]
        m = _fmt(val["monthly_rate"])
        assumptions.append((f"Mahine ke {m} ko {WORK_DAYS_PER_MONTH} kaam ke din se baanta: roz ke {entry['value']}.",
                            f"महीने के {m} को {WORK_DAYS_PER_MONTH} काम के दिन से बाँटा: रोज़ के {entry['value']}।",
                            f"₹{m} a month over {WORK_DAYS_PER_MONTH} working days: ₹{entry['value']} a day."))
    elif not plan:
        missing.append("regular_rate")

    # overtime: hours × the hourly overtime rate, kept apart from the regular wage
    ot_h, ot_r = val["overtime_hours"], val["overtime_rate_per_hour"]
    if ot_h is not None or ot_r is not None or val["overtime_days"] is not None:
        if ot_h is None:
            missing.append("overtime_hours")
        if ot_r is None:
            missing.append("overtime_rate_per_hour")
        if ot_h is not None and ot_r is not None:
            extras.update(overtime_hours=round(ot_h), overtime_rate=round(ot_r))

    for kind, slot in (("advance", "advance"), ("payment", "payments")):
        items = [e for e in ledger if e["kind"] == kind]
        if items:
            facts[slot] = sum(round(_num(e["value"])) for e in items)
        else:
            missing.append(kind)
    for kind, slot in (("deduction", "deductions"), ("bonus", "bonus")):
        items = [e for e in ledger if e["kind"] == kind]
        if items:
            extras[slot] = sum(round(_num(e["value"])) for e in items)
    if facts.get("advance") and facts.get("advance") == facts.get("payments"):
        a = _fmt(facts["advance"])         # same amount twice: say both are subtracted, the worker confirms
        assumptions.append((f"{a} advance aur alag se {a} mile, dono ghataye.",
                            f"{a} एडवांस और अलग से {a} मिले, दोनों घटाए।",
                            f"₹{a} advance and a separate ₹{a} paid: both are subtracted."))
    complete = not missing and not questions and all(s in facts for s in SLOTS)
    return {"facts": facts, "extras": extras, "assumptions": assumptions, "missing": missing,
            "questions": questions, "complete": complete, "wage_plan": plan, "days_entry": days_entry,
            "assumption_used": bool(days_entry and days_entry.get("assumption_used")), "need_weekdays": need_weekdays}


def _said_aloud(entry, obs=()):
    """(Roman, Devanagari, English) for the read-back: the calendar count, or the fallback assumption in words
    ("…I am taking 4.33 weeks a month — that is about 130 days."); the raw formula when neither applies."""
    import dates_talk
    hi = dates_talk.confirm("hi", entry, ask=False) or dates_talk.assumption(
        "hi", entry, _last(list(obs), "period"), _last(list(obs), "frequency"), ask=False)
    en = dates_talk.confirm("en-mix", entry, ask=False) or dates_talk.assumption(
        "en-mix", entry, _last(list(obs), "period"), _last(list(obs), "frequency"), ask=False)
    if hi and en:
        return (hi[0], hi[1], en[0])
    return (entry["formula"], entry["formula"], entry["formula"])
