"""Exact dates instead of 4.33 weeks and 26 days: the worker is asked for dates, a month or the days a week,
Python counts on the calendar, and an assumption is used only after two "pata nahi", said out loud, with a yes."""
from datetime import date

import pytest

import conversation as c
import derive
import observe


def play(lines, lang="hi"):
    s = c.new_session()
    s["language"] = lang
    c.opening(s)
    out = []
    for t in lines:
        out.append(c.step(s, t, c.local_extract))
        if s["case"]:
            break
    return s, out


# ---- Phase 2a: exact dates ----
def test_dates_with_days_a_week_are_counted_on_the_calendar():
    s, out = play(["3 hafte kaam kiya", "1 July 2026 se 14 July 2026, hafte mein 5 din"])
    assert out[0]["qtype"] == "ask_dates:dates"
    assert "1 July 2026 se 14 July 2026 tak, 14 din, Somvaar se Shukravaar — matlab 10 kaam ke din. Sahi hai?" \
        in out[1]["agent_text"]
    c.step(s, "haan", c.local_extract)
    assert s["facts"]["days"] == 10


def test_dates_without_the_week_ask_how_many_days_then_count_the_named_week():
    # a date range with no weekdays and no day count asks HOW MANY days, never which weekdays (the live July bug)
    s, out = play(["kuch mahine kaam kiya", "1 se 14 July 2026", "Somvaar se Shukravaar"])
    assert "kitne din" in out[1]["agent_text"].lower() and "kaunse din" not in out[1]["agent_text"].lower()
    assert "10 kaam ke din" in out[2]["agent_text"] and out[2]["derivation"]["path"] == "dates"


def test_all_seven_days():
    s, out = play(["kuch mahine kaam kiya", "1 July 2026 se 14 July 2026, sab saat din"])
    assert "14 din, saaton din — matlab 14 kaam ke din" in out[1]["agent_text"]


def test_date_numbers_are_never_amounts_or_day_counts():
    obs = observe.extract("1 July 2026 se 14 July 2026 tak kaam kiya, roz 700")
    assert {o["type"] for o in obs} == {"date_range", "rate"}
    assert not any(o.get("value") in (1, 14, 2026) for o in obs)


def test_a_date_with_no_year_is_the_most_recent_one():
    obs = observe.read_dates("1 se 14 July", today=date(2026, 12, 8))[0]
    assert obs[0]["start"] == "2026-07-01" and obs[0]["end"] == "2026-07-14"
    obs = observe.read_dates("1 se 14 December", today=date(2026, 12, 8))[0]
    assert obs[0]["start"] == "2025-12-01"                          # December 2026 has not ended


# ---- Phase 2b: month and year, then the weekdays ----
def test_one_month_counts_its_weekdays():
    s, out = play(["ek mahina kaam kiya", "pata nahi", "February 2026", "Somvaar se Shukravaar"])
    assert out[1]["qtype"] == "ask_dates:month"
    assert "February 2026 mein 20 kaam ke din (Somvaar se Shukravaar). Sahi hai?" in out[3]["agent_text"]


def test_leap_february():
    obs = observe.extract("February 2024, Somvaar se Shukravaar")
    assert derive.derive(obs)["canonical"]["days"] == 21


def test_named_month_without_period_uses_the_calendar_not_4_point_3():
    obs = observe.extract("February 2026 mein kaam kiya") + observe.extract("hafte mein 5 din")
    e = derive.derive(obs)["derivation"]["days"]
    assert e["value"] == 20 and e["path"] == "month" and e["assumption_used"] is False


# ---- Phase 2c: weeks × days a week ----
def test_weeks_and_days_a_week_are_multiplied_exactly():
    obs = observe.extract("4 hafte kaam kiya, hafte mein 5 din")
    e = derive.derive(obs)["derivation"]["days"]
    assert e["value"] == 20 and e["path"] == "weeks" and e["assumption_used"] is False


def test_a_week_period_asks_the_days_a_week_second():
    s, out = play(["3 hafte kaam kiya", "pata nahi", "hafte mein 5 din"])
    assert out[1]["qtype"] == "ask_dates:per_week" and "kitne din" in out[1]["agent_text"]
    assert "15" in out[2]["agent_text"] and out[2]["derivation"]["path"] == "weeks"


# ---- Phase 2.2 / 5.2: the assumption only after "pata nahi" twice, said aloud, with a yes ----
def test_months_only_states_26_days_after_two_dont_knows():
    s, out = play(["5-6 mahine kaam kiya", "pata nahi", "pata nahi"])
    assert [r["qtype"] for r in out] == ["ask_dates:dates", "ask_dates:months", "confirm_derived:days"]
    assert "Aapne kaha 5-6 mahine, par exact din nahi bataye. Main 26 kaam ke din per month maan raha hoon — " \
           "matlab kareeb 156 din. Sahi hai, ya aap exact bata sakte hain?" in out[2]["agent_text"]
    assert "days" not in s["facts"]                                 # nothing counts before the yes
    c.step(s, "haan", c.local_extract)
    assert s["facts"]["days"] == 156


def test_weeks_only_states_6_days_a_week_after_two_dont_knows():
    s, out = play(["3 hafte kaam kiya", "pata nahi", "pata nahi"])
    assert "Main hafte ke 6 kaam ke din maan raha hoon — matlab 18 din" in out[2]["agent_text"]


def test_dates_after_the_stated_assumption_replace_it():
    s, out = play(["5-6 mahine kaam kiya, hafte mein 5 din", "pata nahi", "pata nahi",
                   "1 July 2026 se 31 December 2026"])
    assert "130" in out[2]["agent_text"] and "132 kaam ke din" in out[3]["agent_text"]
    c.step(s, "haan", c.local_extract)
    assert s["facts"]["days"] == 132


def test_never_more_than_two_date_questions():
    s, out = play(["5-6 mahine kaam kiya, hafte mein 5 din", "hmm", "achha"])
    assert sum(r["qtype"].startswith("ask_dates") for r in out) == 2
    assert out[2]["qtype"] == "confirm_derived:days"


# ---- Phase 5.1: only facts the worker knows; never arithmetic ----
@pytest.mark.parametrize("kind", ["dates", "month", "months", "weeks", "per_week", "weekdays"])
def test_questions_never_ask_for_a_total_or_a_sum(kind):
    import dates_talk
    for lang in ("hi", "en-mix", "mr", "gu"):
        line = " ".join(dates_talk.question(lang, kind)).lower()
        assert not any(w in line for w in ("total", "kul ", "कुल", "jod", "जोड़", "multiply", "add up", "calculate"))


# ---- Phase 3: the flag ----
@pytest.mark.parametrize("lines,used", [
    (["5-6 mahine", "hafte mein 5 din"], True),                 # 4.33 weeks a month
    (["5-6 mahine"], True),                                      # 26 days a month
    (["3 hafte"], True),                                         # 6 days a week
    (["3 hafte", "hafte mein 5 din"], False),                    # both said
    (["130 din"], False),
    (["1 July 2026 se 31 December 2026", "hafte mein 5 din"], False),
])
def test_assumption_used_flag(lines, used):
    obs = sum((observe.extract(t) for t in lines), [])
    assert derive.derive(obs)["derivation"]["days"]["assumption_used"] is used


# ---- other languages ----
@pytest.mark.parametrize("lang,lines,want", [
    ("en-mix", ["I worked 5-6 months, 5 days a week.", "1 July 2026 to 31 December 2026"],
     "1 July 2026 to 31 December 2026: 184 days, Monday to Friday — that is 132 working days. Is that correct?"),
    ("mr", ["साधारण 5-6 महिने, आठवड्यात 5 दिवस काम केलं.", "1 जुलै 2026 ते 31 डिसेंबर 2026"],
     "1 जुलै 2026 ते 31 डिसेंबर 2026: 184 दिवस, सोमवार ते शुक्रवार — म्हणजे 132 कामाचे दिवस. बरोबर आहे?"),
    ("gu", ["લગભગ 5-6 મહિના, અઠવાડિયે 5 દિવસ કામ કર્યું.", "1 જુલાઈ 2026થી 31 ડિસેમ્બર 2026"],
     "1 જુલાઈ 2026થી 31 ડિસેમ્બર 2026: 184 દિવસ, સોમવારથી શુક્રવાર — એટલે 132 કામના દિવસ. બરાબર છે?"),
])
def test_exact_dates_in_other_languages(lang, lines, want):
    import lock
    s, out = play(lines, lang)
    assert want in out[1]["agent_text"]
    assert not any(lock.violates(r["agent_text"], lang) for r in out)


def test_compound_case_is_untouched():
    """6 days said, ₹5,000 a week, 7 hours of overtime at ₹500, ₹3,000 advance: no calendar, no date question."""
    s, out = play(["This week I worked 6 days.", "They pay me ₹5,000 a week.", "Yes.",
                   "I took ₹3,000 advance. I got nothing else.", "I also did 7 hours of overtime at ₹500 per hour.",
                   "Yes."], "en-mix")
    assert not any(r["qtype"].startswith("ask_dates") for r in out)
    assert s["case"]["outstanding"] == 5500
