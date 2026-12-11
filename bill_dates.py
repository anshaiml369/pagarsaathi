"""Dates on the bill: the work period, one line per month, the payment status, the filing deadline (Code on Wages
2019 §45(6)) and the payment due date (§17(1)). Standard library and calendar_utils only: no network, no API.

Everything here comes from what the worker said and what the calendar counted for the day count (derive's
calendar entry). A date the worker did not give is never made up: the line says it was not given, or is left out.

    work_period(session, case) -> {"work_start", "work_end", "work_month", "period_breakdown"}
    bill_lines(case, lang, key=None, as_of=None) -> the period, per-month, payment and summary lines
"""
from datetime import date, datetime, timedelta

import calendar_utils as cu
from wage_math import format_inr

WORK_KEYS = ("work_start", "work_end", "work_month", "period_breakdown", "work_weekdays", "full_month")
FULL_MONTH = {"en": " (full month)", "roman": " (poora mahina)", "hi": " (पूरा महीना)", "mr": " (पूर्ण महिना)",
              "gu": " (આખો મહિનો)"}
FOLLOW_DAYS = 7

# the language of each output: "en" for English, "roman" for Roman Hindi, "hi"/"mr"/"gu" for the session script
KEYS = {"en-mix": "en", "hi": "hi", "hi-roman": "roman", "mr": "mr", "gu": "gu", "en": "en", "roman": "roman"}

W = {
    "range": {"en": "Work period: {s} to {e}", "roman": "Kaam ki tareekh: {s} se {e} tak",
              "hi": "काम की तारीख़: {s} से {e} तक", "mr": "कामाची तारीख: {s} ते {e}", "gu": "કામની તારીખ: {s} થી {e} સુધી"},
    "month": {"en": "Work period: {m}", "roman": "Kaam ki tareekh: {m}", "hi": "काम की तारीख़: {m}",
              "mr": "कामाची तारीख: {m}", "gu": "કામની તારીખ: {m}"},
    "none": {"en": "Work period: the worker did not give exact dates",
             "roman": "Kaam ki tareekh: worker ne exact tareekh nahi batayi",
             "hi": "काम की तारीख़: मज़दूर ने सही तारीख़ नहीं बताई", "mr": "कामाची तारीख: कामगाराने नेमकी तारीख सांगितली नाही",
             "gu": "કામની તારીખ: મજૂરે ચોક્કસ તારીખ જણાવી નથી"},
    "short_range": {"en": "{s} to {e}", "roman": "{s} se {e} tak", "hi": "{s} से {e} तक", "mr": "{s} ते {e}",
                    "gu": "{s} થી {e} સુધી"},
    "short_none": {"en": "dates not given", "roman": "tareekh nahi batayi", "hi": "तारीख़ नहीं बताई",
                   "mr": "तारीख सांगितली नाही", "gu": "તારીખ જણાવી નથી"},
    "day_line": {"en": "{m}: {d} days × {r} = {a}", "roman": "{m}: {d} din × {r} = {a}", "hi": "{m}: {d} दिन × {r} = {a}",
                 "mr": "{m}: {d} दिवस × {r} = {a}", "gu": "{m}: {d} દિવસ × {r} = {a}"},
    "wage_line": {"en": "{m}: {w} {a}", "roman": "{m}: {w} {a}", "hi": "{m}: {w} {a}", "mr": "{m}: {w} {a}", "gu": "{m}: {w} {a}"},
    "month_part": {"en": "{m}: {d} days worked, {a}", "roman": "{m}: {d} din kaam, {a}", "hi": "{m}: {d} दिन काम, {a}",
                   "mr": "{m}: {d} दिवस काम, {a}", "gu": "{m}: {d} દિવસ કામ, {a}"},
    "worked_said": {"en": "You worked {d} days (as you stated)",
                    "roman": "Aapne {d} din kaam kiya (jaisa aapne bataya)",
                    "hi": "आपने {d} दिन काम किया (जैसा आपने बताया)",
                    "mr": "तुम्ही {d} दिवस काम केले (तुम्ही सांगितल्याप्रमाणे)",
                    "gu": "તમે {d} દિવસ કામ કર્યું (તમે જણાવ્યા મુજબ)"},
    "advance_exceeds": {"en": "Advance {a} − earned {e} = outstanding {o}, advance exceeds by {ex}",
                        "roman": "Advance {a} − kamaai {e} = baaki {o}, advance {ex} zyada",
                        "hi": "एडवांस {a} − कमाई {e} = बाकी {o}, एडवांस {ex} ज़्यादा",
                        "mr": "ॲडव्हान्स {a} − कमाई {e} = बाकी {o}, ॲडव्हान्स {ex} जास्त",
                        "gu": "એડવાન્સ {a} − કમાણી {e} = બાકી {o}, એડવાન્સ {ex} વધારે"},
    "payments": {"en": "All payments (the worker did not say which period they were for): received {x}",
                 "roman": "Sab payments (kis period ke the, worker ne nahi bataya): mila {x}",
                 "hi": "सब भुगतान (किस अवधि के थे, मज़दूर ने नहीं बताया): मिला {x}",
                 "mr": "सर्व रक्कम (कोणत्या कालावधीची ते कामगाराने सांगितले नाही): मिळाले {x}",
                 "gu": "બધી ચુકવણી (કયા સમયગાળાની તે મજૂરે કહ્યું નથી): મળ્યા {x}"},
    "summary": {"en": "Total earned {e} ({p}) − received {r} = outstanding {o} (as of {t})",
                "roman": "Kul kamaai {e} ({p}) − mila {r} = baaki {o} ({t} tak)",
                "hi": "कुल कमाई {e} ({p}) − मिला {r} = बाकी {o} ({t} तक)",
                "mr": "एकूण कमाई {e} ({p}) − मिळाले {r} = बाकी {o} ({t} पर्यंत)",
                "gu": "કુલ કમાણી {e} ({p}) − મળ્યા {r} = બાકી {o} ({t} સુધી)"},
    "sentence_range": {"en": "This amount is for work from {s} to {e}.", "roman": "Yeh raashi {s} se {e} tak ke kaam ki hai.",
                       "hi": "यह राशि {s} से {e} तक के काम की है।", "mr": "ही रक्कम {s} ते {e} या कामाची आहे.",
                       "gu": "આ રકમ {s} થી {e} સુધીના કામની છે."},
    "sentence_month": {"en": "This amount is for work in {m}.", "roman": "Yeh raashi {m} ke kaam ki hai.",
                       "hi": "यह राशि {m} के काम की है।", "mr": "ही रक्कम {m} मधील कामाची आहे.", "gu": "આ રકમ {m}ના કામની છે."},
    "deadline": {"en": "Last date to file the claim: {d} (3 years, Code on Wages 2019 §45; counted from the last day of work, {w})",
                 "roman": "Aakhri tareekh shikayat file karne ki: {d} (3 saal, Code on Wages 2019 §45; kaam ke aakhri din {w} se)",
                 "hi": "शिकायत दर्ज करने की आख़िरी तारीख़: {d} (3 साल, Code on Wages 2019 §45; काम के आख़िरी दिन {w} से)",
                 "mr": "तक्रार दाखल करण्याची शेवटची तारीख: {d} (3 वर्षे, Code on Wages 2019 §45; कामाच्या शेवटच्या दिवसापासून, {w})",
                 "gu": "ફરિયાદ દાખલ કરવાની છેલ્લી તારીખ: {d} (3 વર્ષ, Code on Wages 2019 §45; કામના છેલ્લા દિવસ {w} થી)"},
    "due": {"en": "The wages were due by {d} (Code on Wages 2019 §17, {how})",
            "roman": "Paisa {d} tak milna chahiye tha (Code on Wages 2019 §17, {how})",
            "hi": "पैसा {d} तक मिलना चाहिए था (Code on Wages 2019 §17, {how})",
            "mr": "पैसे {d} पर्यंत मिळायला हवे होते (Code on Wages 2019 §17, {how})",
            "gu": "પૈસા {d} સુધીમાં મળવા જોઈતા હતા (Code on Wages 2019 §17, {how})"},
    "due_week": {"en": "weekly wage: the last working day of the week", "roman": "hafte ki mazdoori: hafte ka aakhri kaam ka din",
                 "hi": "हफ़्ते की मज़दूरी: हफ़्ते का आख़िरी काम का दिन", "mr": "आठवड्याची मजुरी: आठवड्याचा शेवटचा कामाचा दिवस",
                 "gu": "અઠવાડિયાની મજૂરી: અઠવાડિયાનો છેલ્લો કામનો દિવસ"},
    "due_month": {"en": "monthly wage: by the 7th day of the next month", "roman": "mahine ki mazdoori: agle mahine ki 7 tareekh tak",
                  "hi": "महीने की मज़दूरी: अगले महीने की 7 तारीख़ तक", "mr": "महिन्याची मजुरी: पुढच्या महिन्याच्या 7 तारखेपर्यंत",
                  "gu": "મહિનાની મજૂરી: આવતા મહિનાની 7 તારીખ સુધી"},
    "follow": {"en": "Next follow-up: {d} · {n} days left", "roman": "Agla follow-up: {d} · {n} din baaki",
               "hi": "अगला फ़ॉलो-अप: {d} · {n} दिन बाकी", "mr": "पुढचा फॉलो-अप: {d} · {n} दिवस बाकी",
               "gu": "આગળનો ફોલો-અપ: {d} · {n} દિવસ બાકી"},
    "follow_today": {"en": "Next follow-up: {d} · today", "roman": "Agla follow-up: {d} · aaj", "hi": "अगला फ़ॉलो-अप: {d} · आज",
                     "mr": "पुढचा फॉलो-अप: {d} · आज", "gu": "આગળનો ફોલો-અપ: {d} · આજે"},
    "follow_past": {"en": "Follow-up date {d} has passed ({n} days ago)", "roman": "Follow-up ki tareekh {d} nikal gayi ({n} din pehle)",
                    "hi": "फ़ॉलो-अप की तारीख़ {d} निकल गई ({n} दिन पहले)", "mr": "फॉलो-अपची तारीख {d} उलटून गेली ({n} दिवसांपूर्वी)",
                    "gu": "ફોલો-અપની તારીખ {d} વીતી ગઈ ({n} દિવસ પહેલાં)"},
}


def key_for(lang):
    """The text key for a session language; None for a language without these lines (the beta five)."""
    return KEYS.get(lang or "hi")


# The wage label, from the case's wage_unit and nothing else: month, week, day, or no period word when the unit is
# not known (never a guess). The beta five have no bill text of their own: Hindi, not reviewed by a native speaker.
WAGE_LABEL = {
    "month": {"en": "monthly wage", "roman": "mahine ki mazdoori", "hi": "महीने की मज़दूरी", "mr": "महिन्याची मजुरी",
              "gu": "મહિનાની મજૂરી"},
    "week": {"en": "weekly wage", "roman": "hafte ki mazdoori", "hi": "हफ़्ते की मज़दूरी", "mr": "आठवड्याची मजुरी",
             "gu": "અઠવાડિયાની મજૂરી"},
    "day": {"en": "daily wage", "roman": "roz ki mazdoori", "hi": "रोज़ की मज़दूरी", "mr": "रोजची मजुरी", "gu": "રોજની મજૂરી"},
    None: {"en": "wage", "roman": "mazdoori", "hi": "मज़दूरी", "mr": "मजुरी", "gu": "મજૂરી"},
}


def wage_label(unit, key):
    """The one label for a wage line: wage_label("week", "hi") -> "हफ़्ते की मज़दूरी"; an unknown unit -> "मज़दूरी"."""
    by = WAGE_LABEL.get(unit if unit in WAGE_LABEL else None)
    return by.get(key) or by["hi"]


def _say(name, key, **kw):
    return W[name][key].format(**kw)


def _d(iso, key):
    import dates_talk
    return dates_talk._date(iso if isinstance(iso, str) else iso.isoformat(), key)


def _m(year, month, key):
    import dates_talk
    return dates_talk._month(year, month, key)


# ---------- what the worker said, as dates ----------

def _calendar_entry(session, days):
    """The calendar the confirmed day count came from: the rules' derivation or the agent's memory, only when its
    count is the count the worker confirmed."""
    entry = (session.get("derivation") or {}).get("days") or {}
    if entry.get("source") == "calendar" and entry.get("calendar") and entry.get("value") == days:
        return entry["calendar"]
    for e in reversed(session.get("ledger") or []):
        if e.get("kind") == "regular_days" and e.get("status", "active") in ("active", "confirmed") and e.get("calendar"):
            return e["calendar"] if e.get("value") == days else None
    return None


def _named_month(session, plan_month=None):
    """(year, month) of a month the worker named for a monthly wage, else None."""
    obs = [o for o in session.get("observations") or [] if o.get("type") == "month_name"]
    month = plan_month or (obs[-1]["month"] if obs else None)
    if not month:
        month = next((e["value"] for e in reversed(session.get("ledger") or []) if e.get("kind") == "dispute_month"
                      and e.get("status", "active") != "superseded"), None)
    if not month:
        return None
    year = next((o.get("year") for o in reversed(obs) if o.get("month") == month and o.get("year")), None)
    return cu.most_recent(year, int(month))


def _said(session, kind):
    """The worker's latest date observation of a kind (rules path, or the agent path's date memory)."""
    for obs in (session.get("observations") or [], (session.get("dates") or {}).get("obs") or []):
        found = [o for o in obs if o.get("type") == kind]
        if found:
            return found[-1]
    return None


def _split_by_month(start, end, weekdays):
    """[(year, month, days)] for each month the range touches, counted on the calendar."""
    out, cur = [], date(start.year, start.month, 1)
    while cur <= end:
        lo, hi = max(start, cur), min(end, cu.month_end(cur.year, cur.month))
        out.append((cur.year, cur.month, cu.count_weekdays_in_range(lo, hi, weekdays)))
        cur = cu.month_end(cur.year, cur.month) + timedelta(days=1)
    return out


def work_period(session, case):
    """The case fields for the bill. The dates the worker gave are always kept (the bill, the WhatsApp message, the
    complaint, the PDF and Stage Two all read these fields), even when the confirmed day count did not come from them
    (a corrected count, "12 din" said before the dates): only the per-month day split needs the counts to agree.
    Unknown dates stay None; period_breakdown is [] when no month is known."""
    out = _work_period(session, case)
    if case and out["work_month"] and not out["work_start"] and (session.get("dates") or {}).get("full_month"):
        out["full_month"] = True                   # "poora mahina": the bill says "October 2026 (full month)"
    if not case or case.get("intent") == "advance_request" or out["work_start"]:
        return out
    rng = _said(session, "date_range")
    if rng and rng.get("start") and rng.get("end"):
        out.update(work_start=rng["start"], work_end=rng["end"])
        if not out["work_month"] and rng["start"][:7] == rng["end"][:7]:
            out["work_month"] = rng["start"][:7]
    return out


def _work_period(session, case):
    out = {"work_start": None, "work_end": None, "work_month": None, "period_breakdown": [], "work_weekdays": None}
    if not case or case.get("intent") == "advance_request":
        return out
    days, rate = case.get("days"), case.get("rate")
    unit = case.get("wage_unit")
    monthly = unit == "month" and (case.get("dispute_scope") or unit) == "month"
    if monthly:                                   # a monthly wage: the month the worker named, if any
        plan = session.get("wage_plan") or {}
        ym = _named_month(session, plan.get("month") or case.get("dispute_month"))
        if ym and (case.get("months") or 1) == 1:
            y, m = ym
            out["work_month"] = f"{y}-{m:02d}"
            rng = _said(session, "date_range")       # the worker's own dates inside that month are kept too
            if rng and rng["start"][:7] == rng["end"][:7] == out["work_month"]:
                wd = _said(session, "weekdays")
                out.update(work_start=rng["start"], work_end=rng["end"], work_weekdays=wd["days"] if wd else None)
            import drafts
            worked = case.get("days_worked") if (drafts._part_month(case) or case.get("days_said")) else None   # a full month: no day count unless stated/confirmed
            monthly_amt = case.get("monthly_wage") or case.get("wage_amount") or rate
            out["period_breakdown"] = [{"month": m, "year": y, "days": worked,
                                        "agreed_days": case.get("agreed_days") if worked is not None else None,
                                        "monthly": monthly_amt if worked is not None else None,
                                        "amount": case.get("base") if case.get("base") is not None else case.get("monthly_wage")}]
        return out
    if unit == "job":                             # a lump sum: the worker's dates, no per-month split of the sum
        rng = _said(session, "date_range")
        if rng:
            out.update(work_start=rng["start"], work_end=rng["end"])
            if rng["start"][:7] == rng["end"][:7]:
                out["work_month"] = rng["start"][:7]
        return out
    if unit == "week" and (case.get("dispute_scope") or unit) == "week":    # a weekly wage for whole weeks
        rng = _said(session, "date_range")
        if rng and (case.get("weeks") or days or 1) == 1:
            start, end = date.fromisoformat(rng["start"]), date.fromisoformat(rng["end"])
            out.update(work_start=rng["start"], work_end=rng["end"])
            if start.year == end.year and start.month == end.month:
                out["work_month"] = f"{start.year}-{start.month:02d}"
                wd = _said(session, "weekdays")
                worked = cu.count_weekdays_in_range(start, end, wd["days"]) if wd else None
                out["work_weekdays"] = wd["days"] if wd else None
                out["period_breakdown"] = [{"month": start.month, "year": start.year, "days": worked, "unit": "week",
                                            "amount": case.get("weekly_wage") or case.get("wage_amount") or rate}]
        return out
    cal = _calendar_entry(session, days)
    if not cal:
        return out
    per_day = unit not in ("week",) or (case.get("dispute_scope") or "day") == "day"
    if cal.get("start"):
        start, end = date.fromisoformat(cal["start"]), date.fromisoformat(cal["end"])
        out.update(work_start=cal["start"], work_end=cal["end"], work_weekdays=cal.get("weekdays"))
        if start.year == end.year and start.month == end.month:
            out["work_month"] = f"{start.year}-{start.month:02d}"
        if cal.get("weekdays") and per_day and rate:
            parts = _split_by_month(start, end, cal["weekdays"])
            if sum(p[2] for p in parts) == days:    # the lines add up to the count the worker confirmed
                out["period_breakdown"] = [{"month": m, "year": y, "days": n, "amount": n * rate} for y, m, n in parts]
    elif cal.get("year") and cal.get("month"):
        out["work_month"] = f"{cal['year']}-{cal['month']:02d}"
        if per_day and rate:
            out["period_breakdown"] = [{"month": cal["month"], "year": cal["year"], "days": days, "amount": days * rate}]
    return out


# ---------- the lines ----------

def _ym(case):
    wm = case.get("work_month")
    return (int(wm[:4]), int(wm[5:7])) if wm else None


def period_line(case, key):
    if case.get("work_start") and case.get("work_end"):
        return _say("range", key, s=_d(case["work_start"], key), e=_d(case["work_end"], key))
    if _ym(case):
        return _say("month", key, m=_m(*_ym(case), key)) + (FULL_MONTH[key] if case.get("full_month") else "")
    return _say("none", key)


def _short(case, key):
    if case.get("work_start") and case.get("work_end"):
        return _say("short_range", key, s=_d(case["work_start"], key), e=_d(case["work_end"], key))
    if _ym(case):
        return _m(*_ym(case), key)
    return _say("short_none", key)


def breakdown_lines(case, key):
    out = []
    for p in case.get("period_breakdown") or []:
        m = _m(p["year"], p["month"], key)
        if p.get("days") and p.get("amount") is not None and case.get("rate") and p["amount"] == p["days"] * case["rate"]:
            out.append(_say("day_line", key, m=m, d=p["days"], r=format_inr(case["rate"]), a=format_inr(p["amount"])))
        elif p.get("days") is not None and p.get("amount") is not None:
            if p.get("agreed_days") and p.get("monthly"):
                out.append(_say("worked_said", key, d=p["days"]))
                out.append(f"{format_inr(p['monthly'])} ÷ {p['agreed_days']} × {p['days']} = {format_inr(p['amount'])}")
            else:
                out.append(_say("month_part", key, m=m, d=p["days"], a=format_inr(p["amount"])))
        elif p.get("amount") is not None:
            # the label comes from the unit (the line's own, else the case's wage_unit): a weekly wage is never
            # called a monthly one, and an unknown unit gets no period word
            out.append(_say("wage_line", key, m=m, w=wage_label(p.get("unit") or case.get("wage_unit"), key),
                            a=format_inr(p["amount"])))
    return out


def as_of(case):
    """The date the outstanding figure is for: the day the case was saved, else today."""
    when = case.get("created_at")
    if when:
        try:
            return datetime.fromisoformat(str(when).replace("Z", "+00:00")).date()
        except ValueError:
            pass
    import reminders
    return reminders.today()


def payment_lines(case, key):
    """The payment line ("all payments": the worker never ties a payment to a period) and the summary line."""
    received = case.get("received") if case.get("received") is not None else \
        (case.get("advance") or 0) + (case.get("payments") or 0)
    adv = case.get("advance") or 0
    exp = case.get("expected") or 0
    if adv > exp:
        lines = [_say("payments", key, x=format_inr(received))] if case.get("payments") else []
        lines.append(_say("advance_exceeds", key, a=format_inr(adv), e=format_inr(exp),
                          o=format_inr(case.get("outstanding") or 0), ex=format_inr(adv - exp)))
        return lines
    return [_say("payments", key, x=format_inr(received)),
            _say("summary", key, e=format_inr(exp), p=_short(case, key), r=format_inr(received),
                 o=format_inr(case.get("outstanding") or 0), t=_d(as_of(case), key))]


def bill_lines(case, lang=None, key=None):
    """The period line, the per-month lines, the payment line and the summary, in one language; [] for the beta five."""
    key = key or key_for(lang)
    if not key or not case or case.get("intent") == "advance_request":
        return []
    return [period_line(case, key), *breakdown_lines(case, key), *payment_lines(case, key)]


def date_lines(case, lang=None, key=None):
    """Only the period and per-month lines (for the WhatsApp message and the complaint, after the day count)."""
    key = key or key_for(lang)
    if not key or not case or case.get("intent") == "advance_request":
        return []
    return [period_line(case, key), *breakdown_lines(case, key)]


def complaint_sentence(case, lang=None, key=None):
    """"Yeh raashi … tak ke kaam ki hai." when the dates or the month are known, else None."""
    key = key or key_for(lang)
    if not key:
        return None
    if case.get("work_start") and case.get("work_end"):
        return _say("sentence_range", key, s=_d(case["work_start"], key), e=_d(case["work_end"], key))
    if _ym(case):
        return _say("sentence_month", key, m=_m(*_ym(case), key))
    return None


# ---------- calendar uses: the filing deadline, the due date, the follow-up ----------

def add_years(d, n):
    """The same day n years later; 29 February becomes 28 February."""
    try:
        return d.replace(year=d.year + n)
    except ValueError:
        return d.replace(year=d.year + n, day=28)


def last_work_day(case):
    if case.get("work_end"):
        return date.fromisoformat(case["work_end"])
    if _ym(case):
        return cu.month_end(*_ym(case))
    return None


def filing_deadline(case):
    """§45(6): a claim may be filed within three years of the date it arises. Counted from the last day of work the
    worker gave (the earliest the claim can arise, so the date is never later than the law's); None without one."""
    last = last_work_day(case)
    return add_years(last, 3) if last else None


def deadline_line(case, lang=None, key=None):
    key = key or key_for(lang)
    d = filing_deadline(case)
    if not key or not d:
        return None
    return _say("deadline", key, d=_d(d, key), w=_d(last_work_day(case), key))


def due_date(case):
    """§17(1): a weekly wage on the last working day of the week; a monthly wage before the end of the 7th day of
    the next month. Only with the worker's own end date or month; a daily wage or no dates: None (never assumed)."""
    unit, scope = case.get("wage_unit"), case.get("dispute_scope") or case.get("wage_unit")
    if unit == "week" and case.get("work_end"):
        last = date.fromisoformat(case["work_end"])
        days = set(case.get("work_weekdays") or cu.ALL_DAYS)
        start = date.fromisoformat(case["work_start"]) if case.get("work_start") else last - timedelta(days=6)
        while last.weekday() not in days and last > start:   # the last day the worker said they work
            last -= timedelta(days=1)
        return last, "due_week"
    if unit == "month" and scope == "month" and _ym(case):
        y, m = _ym(case)
        nxt = cu.month_end(y, m) + timedelta(days=1)
        return date(nxt.year, nxt.month, 7), "due_month"
    return None


def due_line(case, lang=None, key=None):
    key = key or key_for(lang)
    due = due_date(case)
    if not key or not due:
        return None
    return _say("due", key, d=_d(due[0], key), how=W[due[1]][key])


def next_followup(row, log=()):
    """The follow-up date already on the case: the Stage Two calendar file's date, else Stage Two + 7 days (the date
    that file uses), else a reminder or a promised payment date. None when there is none."""
    for e in reversed(list(log)):
        if e.get("stage") == 2 and e.get("calendar"):
            return date.fromisoformat(e["calendar"][:10])
    for e in reversed(list(log)):
        if e.get("stage") == 2 and e.get("at"):
            return datetime.fromisoformat(e["at"].replace("Z", "+00:00")).date() + timedelta(days=FOLLOW_DAYS)
    for k in ("reminder_date", "commitment_date"):
        if (row or {}).get(k):
            return date.fromisoformat(str(row[k])[:10])
    return None


def followup_line(row, log=(), lang=None, key=None, today=None):
    key = key or key_for(lang)
    day = next_followup(row, log)
    if not key or not day:
        return None
    import reminders
    n = (day - (today or reminders.today())).days
    if n > 0:
        return _say("follow", key, d=_d(day, key), n=n)
    if n == 0:
        return _say("follow_today", key, d=_d(day, key))
    return _say("follow_past", key, d=_d(day, key), n=-n)


# a number never touches the danda or full stop that ends its sentence ("बाकी ₹8,000 ।"): textsep.py
import textsep as _textsep  # noqa: E402
_textsep.wrap(__import__(__name__), ("bill_lines", "date_lines", "complaint_sentence", "deadline_line", "due_line",
                                     "followup_line", "period_line", "breakdown_lines", "payment_lines"))
