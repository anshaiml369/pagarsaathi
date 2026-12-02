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
    month_name     {month: 2}                       ("February": the month the dispute is about)
    trips          {per_day: 4}                     (answers "ek din mein kitne trip?")
    advance        {value: 5000, ambiguous: bool}
    payment        {value: 3000}
    deduction      {value: 200, reason: "khana"}
    bonus          {value: 1000, promised: bool}
    context        {text: "hospital", category: "health" | "threat" | "question" | "emotion" | ...}
Any observation may carry "confirmed": True (the worker agreed to it) and "turn": n.
"""

WORK_DAYS_PER_MONTH = 26          # stated to the worker whenever it is used
WEEKS_PER_MONTH = 4.33
DEFAULT_DAYS_PER_WEEK = 6
SLOTS = ("days", "rate", "advance", "payments")
import wage_math
from wage_math import DEFAULT_AGREED_DAYS

TYPES = ("period", "frequency", "explicit_days", "rate", "trips", "advance", "payment", "deduction", "bonus",
         "context", "overtime_hours", "overtime_days", "wage", "month_name", "agreed_days")


# ---------- monthly wage (FIX A/B): a full month's wage is the month's earning, never wage ÷ 26 × days ----------
FEBRUARY_WEEKS, MONTH_WEEKS = 4.0, 4.3          # 28/7 and about 30/7; said aloud whenever days are derived


def weeks_in_month(month=None):
    return FEBRUARY_WEEKS if month == 2 else MONTH_WEEKS


def monthly_plan(monthly, months=None, days_per_week=None, month=None, days_worked=None, agreed_days=None):
    """The monthly-wage case. Full month(s): expected = months × monthly wage (days a week × weeks in the
    month are context for the read-back, never a multiplier). A stated day count in one month (Fix 3):
    expected = monthly ÷ agreed days × days worked (agreed days 26 when unsaid, and said aloud).
    `count` / `amount` are what the facts hold (days, rate): months and the monthly wage, or days worked
    and the monthly wage; the calculation always goes through plan_case(), never days × rate."""
    months = 1 if months is None else months
    weeks = weeks_in_month(month)
    work_days = round(days_per_week * weeks * months) if days_per_week else None
    plan = {"unit": "month", "monthly": round(monthly), "months": months, "month": month,
            "days_per_week": days_per_week, "weeks": weeks, "work_days": work_days,
            "count": months, "amount": round(monthly)}
    if days_worked is not None and months == 1:
        agreed = round(agreed_days) if agreed_days else DEFAULT_AGREED_DAYS
        d = round(days_worked)
        plan.update(agreed_days=agreed, agreed_assumed=not agreed_days, days_worked=d, count=d,
                    partial=d != agreed, work_days=d,
                    earned=wage_math.monthly_earned(round(monthly), agreed, d))
    return plan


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


def monthly_overtime_hours(per_week, month=None, months=1):
    """Overtime said per week, for a dispute that is a month: per week × weeks in the month (February 4.0,
    others 4.3) × months. Returns (total hours, weeks used); the read-back says the assumption."""
    weeks = weeks_in_month(month)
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


def derive_days(observations):
    """(entry, ambiguity list) for days, or (None, ambiguity) when it cannot be derived yet."""
    amb = []
    explicit = _last(observations, "explicit_days")
    if explicit:
        v = round(_num(explicit["value"]))
        return {"value": v, "formula": f"{v} (worker said)", "source": "worker said",
                "confirmed": True, "assumption": None}, amb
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
        return {"value": v, "formula": f"{n} d", "source": "worker said", "confirmed": lo == hi,
                "assumption": None}, amb
    if freq:
        dpw = _num(freq["days_per_week"])
        mname = _last(observations, "month_name")
        if unit_full == "month" and used == 1 and mname:
            # FIX B1: one named month: its own weeks (February 4.0, others 4.3), said aloud
            wk = weeks_in_month(mname["month"])
            v = round(wk * dpw)
            formula = f"1 mo (month {mname['month']}) × {wk:g} wk × {_fmt(dpw)} d/wk ≈ {v}"
        elif unit_full == "month":
            v = round(used * WEEKS_PER_MONTH * dpw)
            formula = f"{n} mo{used_note} × {WEEKS_PER_MONTH} wk × {_fmt(dpw)} d/wk ≈ {v}"
        else:
            v = round(used * dpw)
            formula = f"{n} wk{used_note} × {_fmt(dpw)} d/wk = {v}"
        return {"value": v, "formula": formula, "source": "period × frequency", "confirmed": False,
                "assumption": None}, amb
    if unit_full == "month":
        v = round(used * WORK_DAYS_PER_MONTH)
        return {"value": v, "formula": f"{n} mo{used_note} × {WORK_DAYS_PER_MONTH} d/mo ≈ {v}",
                "source": "period only", "confirmed": False,
                "assumption": f"{WORK_DAYS_PER_MONTH} working days/month, confirm with worker"}, amb
    v = round(used * DEFAULT_DAYS_PER_WEEK)
    return {"value": v, "formula": f"{n} wk{used_note} × {DEFAULT_DAYS_PER_WEEK} d/wk = {v}",
            "source": "period only", "confirmed": False,
            "assumption": f"{DEFAULT_DAYS_PER_WEEK} working days/week, confirm with worker"}, amb


def derive_rate(observations):
    amb = []
    # an hourly (overtime) rate is never the regular rate: the last regular rate decides
    rate = _last([o for o in observations if o.get("per") != "hour"], "rate")
    if not rate:
        return None, amb
    lo, hi = _span(rate)
    if lo != hi:
        amb.append({"slot": "rate", "kind": "range", "blocking": True, "options": [lo, hi],
                    "question": (f"{_fmt(lo)} ya {_fmt(hi)}: roz ke kitne tay hue the?",
                                 f"{_fmt(lo)} या {_fmt(hi)}: रोज़ के कितने तय हुए थे?")})
        return None, amb
    per = rate.get("per", "day")
    v = _num(lo)
    if per == "day":
        return {"value": round(v), "formula": f"{_fmt(v)}/day (worker said)", "source": "worker said",
                "confirmed": True, "assumption": None}, amb
    if per == "week":
        d = round(v / DEFAULT_DAYS_PER_WEEK)
        return {"value": d, "formula": f"{_fmt(v)}/wk ÷ {DEFAULT_DAYS_PER_WEEK} d ≈ {d}/day", "source": "per week",
                "confirmed": False, "assumption": f"{DEFAULT_DAYS_PER_WEEK} working days/week"}, amb
    if per == "month":
        d = round(v / WORK_DAYS_PER_MONTH)
        return {"value": d, "formula": f"{_fmt(v)}/mo ÷ {WORK_DAYS_PER_MONTH} d ≈ {d}/day", "source": "per month",
                "confirmed": False, "assumption": f"{WORK_DAYS_PER_MONTH} working days/month"}, amb
    if per == "trip":
        trips = _last(observations, "trips")
        if trips:
            t = _num(trips["per_day"])
            d = round(v * t)
            return {"value": d, "formula": f"{_fmt(v)}/trip × {_fmt(t)} trips/day = {d}/day", "source": "per trip",
                    "confirmed": False, "assumption": None}, amb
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
    if rate_o and rate_o.get("per") == "month" and not rate_o.get("range") and months and \
            (not said_days or months == 1):
        freq, mname = _last(observations, "frequency"), _last(observations, "month_name")
        agreed = _last(observations, "agreed_days")
        plan = monthly_plan(_num(rate_o["value"]), months, _num(freq["days_per_week"]) if freq else None,
                            mname["month"] if mname else None,
                            days_worked=_num(said_days["value"]) if said_days else None,
                            agreed_days=_num(agreed["value"]) if agreed else None)
        ambiguity = [a for a in ambiguity if a["slot"] not in ("days", "rate")]
        canonical.update(days=plan["count"], rate=plan["monthly"], wage_plan=plan)
        derivation["days"] = {"value": plan["count"], "formula": (
            f"{plan['count']} of {plan['agreed_days']} agreed days (monthly ÷ agreed days × days worked)"
            if plan.get("days_worked") is not None else f"{months} mo (monthly wage, not split into days)"),
            "source": "monthly wage", "confirmed": True,
            "assumption": f"{DEFAULT_AGREED_DAYS} agreed working days/month" if plan.get("agreed_assumed") else None}
        derivation["rate"] = {"value": plan["monthly"], "formula": f"{plan['monthly']}/mo (worker said)",
                              "source": "worker said", "confirmed": True, "assumption": None}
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
    # a weekly wage for whole weeks with no day count said: the earning is the weekly wage itself.
    # "4 days this week" (a day count) keeps the daily path, with its assumption said aloud.
    weeks = _whole_weeks(_last(observations, "period"))
    if rate_o and rate_o.get("per") == "week" and not rate_o.get("range") and weeks and \
            not _last(observations, "explicit_days"):
        freq = _last(observations, "frequency")
        plan = weekly_plan(_num(rate_o["value"]), weeks, _num(freq["days_per_week"]) if freq else None)
        ambiguity = [a for a in ambiguity if a["slot"] not in ("days", "rate")]
        canonical.update(days=weeks, rate=plan["weekly"], wage_plan=plan)
        derivation["days"] = {"value": weeks, "formula": f"{weeks} wk (weekly wage, not split into days)",
                              "source": "weekly wage", "confirmed": True, "assumption": None}
        derivation["rate"] = {"value": plan["weekly"], "formula": plan["formula"],
                              "source": "worker said", "confirmed": True, "assumption": None}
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
                                 "confirmed": True, "assumption": None}
    payments, has_pay = _sum(observations, "payment")
    if has_pay:
        canonical["payments"] = payments
        derivation["payments"] = {"value": payments, "formula": f"{payments} (worker said)",
                                  "source": "worker said", "confirmed": True, "assumption": None}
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
    return {"canonical": canonical, "derivation": derivation, "ambiguity": ambiguity}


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
               "trip": ("trip ke", "ट्रिप के"), "hour": ("ghante ke", "घंटे के")}[o.get("per", "day")]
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

SINGLE = ("regular_days", "overtime_days", "overtime_hours", "daily_rate", "weekly_rate", "monthly_rate",
          "overtime_rate_per_hour", "days_per_week", "period_months", "period_weeks", "dispute_month", "agreed_days")
SUMMED = ("advance", "payment", "deduction", "bonus")
KINDS = SINGLE + SUMMED
# Plausible ranges. A value outside one is not stored; the agent is told to check it with the worker
# ("₹1 crore a day" is a mishearing or a test, not a wage).
PLAUSIBLE = {"regular_days": (1, 366), "overtime_days": (1, 366), "overtime_hours": (1, 2000),
             "daily_rate": (50, 20_000), "weekly_rate": (300, 150_000), "monthly_rate": (1_000, 600_000),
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
    if val["monthly_rate"] is not None and val["daily_rate"] is None and val["weekly_rate"] is None and \
            val["period_weeks"] is None and months and (val["regular_days"] is None or months == 1):
        plan = monthly_plan(val["monthly_rate"], months, val["days_per_week"],
                            int(val["dispute_month"]) if val["dispute_month"] else None,
                            days_worked=val["regular_days"], agreed_days=val["agreed_days"])
        facts["days"], facts["rate"] = plan["count"], plan["monthly"]
    weeks = 1 if val["period_weeks"] is None else (int(val["period_weeks"])
                                                    if float(val["period_weeks"]).is_integer() else None)
    if not plan and val["weekly_rate"] is not None and val["daily_rate"] is None and val["monthly_rate"] is None \
            and val["regular_days"] is None and val["period_months"] is None and weeks:
        plan = weekly_plan(val["weekly_rate"], weeks, val["days_per_week"])
        facts["days"], facts["rate"] = weeks, plan["weekly"]
    # days: a stated count of regular days wins; else period × days a week (the A1 rule).
    # Overtime days are never added to regular days.
    if plan:
        pass
    elif val["regular_days"] is not None:
        facts["days"] = round(val["regular_days"])
    else:
        obs = []
        if val["period_months"] is not None or val["period_weeks"] is not None:
            unit = "month" if val["period_months"] is not None else "week"
            e = got["period_months"] or got["period_weeks"]
            obs.append({"type": "period", "value": e["value"], "unit": unit, "range": e.get("range")})
        if val["days_per_week"] is not None:
            obs.append({"type": "frequency", "days_per_week": val["days_per_week"]})
        entry, _ = derive_days(obs)
        if entry:
            facts["days"] = entry["value"]
            assumptions.append((entry["formula"], entry["formula"], entry["formula"]))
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
            "questions": questions, "complete": complete, "wage_plan": plan}
