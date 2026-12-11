"""MONTHLY WAGE: a monthly wage for a full month is the earning (no /26 split), the days are derived
from frequency × weeks (never asked in a loop), and the read-back is the monthly format."""
import pytest

import agent
import app as app_module
import conversation as c
import derive
import observe
from tests.agent_script import ScriptedModel, fact, say

BUG = ["My problem is about my monthly income.", "I worked 5 days every week this month.", "February.",
       "₹10,000 monthly.", "₹2,000 advance, nothing else."]
EN_READBACK = "Your monthly wage was ₹10,000. ₹2,000 received as advance. Outstanding ₹8,000. Is that correct?"
HI_READBACK = "Aapki mahine ki mazdoori ₹10,000 thi. ₹2,000 advance mila. Baaki ₹8,000. Sahi hai?"


@pytest.fixture()
def cl(monkeypatch):
    import agent_llm
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def run(cl, lang, lines):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, said = r["session_id"], [r["agent_text"]]
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
        said.append(r["agent_text"])
    return r, said


def days_questions(lines):
    return sum(bool(agent._asks_total_days(x)) for x in lines[1:])   # the opening question is not counted


def test_monthly_10k_with_2k_advance_is_8000_with_no_per_day_figure():
    obs = observe.extract("My monthly wage is ₹10,000.") + observe.extract("₹2,000 advance, nothing else.")
    out = derive.derive(obs)["canonical"]
    assert out["expected"] == 10000 and out["outstanding"] == 8000
    assert (out["days"], out["rate"]) == (1, 10000) and out["wage_plan"]["unit"] == "month"
    line = c.readback({"days": 1, "rate": 10000, "advance": 2000, "payments": 0}, "en-mix",
                      plan=out["wage_plan"])[0]
    assert EN_READBACK in line and "385" not in line and "a day" not in line


def test_february_five_days_a_week_is_about_20_days_as_context_and_8000():
    obs = sum((observe.extract(t) for t in ("I worked 5 days every week this month.", "February.",
                                             "₹10,000 monthly.", "₹2,000 advance, nothing else.")), [])
    out = derive.derive(obs)["canonical"]
    assert out["wage_plan"]["work_days"] == 20 and out["wage_plan"]["weeks"] == 4.0
    assert out["outstanding"] == 8000
    line = c.readback({"days": 1, "rate": 10000, "advance": 2000, "payments": 0}, "en-mix",
                      plan=out["wage_plan"])[0]
    assert "February has 4 weeks: about 20 days" in line and line.endswith(EN_READBACK)
    hi = c.readback({"days": 1, "rate": 10000, "advance": 2000, "payments": 0}, "hi", plan=out["wage_plan"])[0]
    assert HI_READBACK in hi


def test_a_stated_ten_day_partial_month_is_monthly_over_agreed_days_and_says_so():
    obs = observe.extract("My monthly wage is ₹10,000.") + observe.extract("I worked only 10 days this month.")
    d = derive.derive(obs)
    plan = d["canonical"]["wage_plan"]
    assert plan["earned"] == 3846 and plan["agreed_assumed"] is True              # round(10000 / 26 × 10)
    assert d["derivation"]["days"]["assumption"] == "26 agreed working days/month"   # said aloud
    line = c.readback({"days": 10, "rate": 10000, "advance": 0, "payments": 0}, "en-mix", plan=plan)[0]
    assert "₹10,000 ÷ 26 × 10 = ₹3,846" in line and "I am taking 26 working days in the month" in line


# ---------- Fix 3: monthly ÷ agreed days × days worked (wage_math.calculate_monthly) ----------
from wage_math import calculate_monthly, monthly_earned


def test_fix3_full_month_is_exactly_the_monthly_pay():
    r = calculate_monthly(10000, agreed_days=26, days_worked=26)
    assert r["expected"] == 10000 and r["outstanding"] == 10000 and monthly_earned(10001, 26, 26) == 10001


def test_fix3_partial_month_20_of_26_days():
    r = calculate_monthly(10000, agreed_days=26, days_worked=20)
    assert r["expected"] == round(10000 / 26 * 20) == 7692 and r["days_worked"] == 20


def test_fix3_custom_30_day_agreement():
    obs = observe.extract("My monthly wage is ₹15,000, a 30-day month.") + observe.extract("I worked 20 days.")
    plan = derive.derive(obs)["canonical"]["wage_plan"]
    assert plan["agreed_days"] == 30 and plan["agreed_assumed"] is False and plan["earned"] == 10000
    assert calculate_monthly(15000, agreed_days=30, days_worked=20)["expected"] == 10000


def test_fix3_monthly_with_advance_and_part_payment():
    r = calculate_monthly(12000, agreed_days=26, days_worked=13, advance=1500, payments=2000)
    assert r["expected"] == 6000 and r["received"] == 3500 and r["outstanding"] == 2500


def test_fix3_overpaid_month_owes_nothing():
    r = calculate_monthly(10000, agreed_days=26, days_worked=10, advance=3000, payments=2000)
    assert r["expected"] == 3846 and r["outstanding"] == 0 and r["overpaid"] == 1154


def test_a_weekly_wage_for_a_week_is_not_turned_into_a_monthly_wage():
    obs = observe.extract("This week I worked 6 days.") + observe.extract("They pay me ₹5,000 a week.")
    out = derive.derive(obs)["canonical"]
    assert (out.get("wage_plan") or {}).get("unit") != "month"            # never a monthly wage
    # with the days a week said, 6 days of a 6-day week is one full week: the weekly wage, never 6 × ₹833
    out = derive.derive(obs + observe.extract("6 days a week normally"))["canonical"]
    assert out["wage_plan"]["unit"] == "week" and (out["days"], out["rate"]) == (1, 5000)


def test_the_exact_bug_transcript_reaches_8000_on_the_rules_path(cl):
    r, said = run(cl, "en-mix", BUG)
    assert r["state"] == "CONFIRM" and said[-1].replace("\xa0", "").endswith(EN_READBACK)
    assert days_questions(said) <= 1
    r2 = cl.post("/turn", json={"session_id": r["session_id"], "text": "Yes."}).get_json()
    case = r2["case_data"]
    assert case["outstanding"] == 8000 and case["expected"] == 10000 and case["wage_unit"] == "month"
    assert [b["label"] for b in case["breakdown"]] == ["Monthly wage", "Advance", "Received", "Outstanding"]
    everything = " ".join(said + [r2["agent_text"], str(case), r2.get("message_draft") or ""])
    assert "1,925" not in everything and "1925" not in everything and "385" not in everything


def test_the_bug_transcript_through_the_agent_never_loops_on_days():
    model = ScriptedModel([
        [[say("How many days did you work?")]],
        [[fact("days_per_week", 5, "5 days every week"), fact("period_months", 1, "this month")],
         [say("How many days in total did you work this month?")],                  # B3 rejects this
         [say("What was your monthly pay?")]],
        [[fact("dispute_month", 2, "February")], [say("What was your pay?")]],
        [[fact("monthly_rate", 10000, "₹10,000 monthly")], [say("Did you take any advance?")]],
        [[fact("advance", 2000, "₹2,000 advance"), fact("payment", 0, "nothing else")],
         [say("Thank you.", ready=True)]],
    ])
    s = c.new_session()
    s["language"] = "en-mix"
    c.opening(s)
    lines = []
    for t in BUG:
        r = agent.turn(s, t, chat=model)
        lines.append(r["agent_text"])
    assert days_questions(lines) <= 1
    assert r["state"] == c.CONFIRM and s["facts"]["days"] == 1 and s["facts"]["rate"] == 10000
    assert r["agent_text"].endswith(EN_READBACK) and "1,925" not in " ".join(lines)
    assert "total_days_question_replaced" in s["guards"]


def test_a1_still_700():
    s = c.new_session()
    c.opening(s)
    # no dates given ("pata nahi" to both date questions), so the stated 4.33-weeks estimate is confirmed with "haan"
    for t in ("kuch 5-6 mahine, har hafte paanch din, roz 700, advance nahi, 90,300 mila", "pata nahi", "pata nahi",
              "haan", "haan"):
        c.step(s, t, c.local_extract)
        if s["case"]:
            break
    assert s["case"]["outstanding"] == 700 and s["facts"]["days"] == 130


@pytest.mark.parametrize("lang", ["hi", "en-mix"])
def test_monthly_wage_then_kuch_5_6_mahine_is_90000_with_no_stale_daily_rate_prompt(lang):
    """A monthly wage, then a month range mid-session: one clean months question, never a day count
    (156 din) or a daily-rate prompt left over from the dropped plan, and no "which one is right?" loop."""
    import lock
    s = c.new_session()
    s["language"] = lang
    c.opening(s)
    lines = []
    for t in ["meri pagar badhao.", "mahine ke 15000", "haan", "kuch 5-6 mahine", "6 mahine", "advance nahi",
              "kuch nahi mila", "haan"]:
        r = c.step(s, t, c.local_extract)
        # Hindi is shown in Devanagari (the server shows speak_text); the Roman twin is checked for stale words too
        lines.append((t, r["speak_text"] if lang == "hi" else r["agent_text"], r["agent_text"]))
    after = [x for _, shown, roman in lines[3:] for x in (shown, roman)]   # from "kuch 5-6 mahine" on
    stale = ("roz", "रोज़", "per day", "a day", "daily", "156", "577", "kaunsa sahi", "which one is right")
    assert not any(w in a.lower() for a in after for w in stale), after
    assert any(("5 ya 6 mahine" in a or "5 या 6 महीने" in a or "5 or 6 months" in a) for a in after)
    assert s["case"]["expected"] == 90000 and s["case"]["outstanding"] == 90000
    assert all(not lock.violates(shown, lang) for _, shown, _ in lines)
