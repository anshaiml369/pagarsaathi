"""Fix 0 on the agent path: once the wage and its type are known, and the worker has said no day count and no
period, Python asks the dates, then (after "pata nahi") the month, then the days worked, before the advance.
The model is scripted; everything after its tool calls is the real code."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent  # noqa: E402
import bill_dates  # noqa: E402
import conversation as c  # noqa: E402
from tests.agent_script import ScriptedModel, fact, say  # noqa: E402


def model(kind, value, quote):
    return ScriptedModel([[[say("How much was your agreed wage?")]],
                          [[fact(kind, value, quote)], [say("Did you take any advance?")]],
                          [[fact("advance", 3000, "₹3,000 advance")], [say("Did you receive any payment?")]],
                          [[fact("payment", 0, "no payments", separate=True)], [say("Thank you.", ready=True)]]])


def play(lines, m, lang="en-mix"):
    s = c.new_session()
    s["language"] = lang
    c.opening(s)
    out = []
    for t in lines:
        r = (agent.turn(s, t, chat=m) if agent.handles(s, t) else None) or c.step(s, t, c.local_extract)
        out.append(r)
    return s, out


START = ["I didn't get the monthly amount", "₹10,000 per month"]
TAIL = ["₹3,000 advance", "no payments", "yes"]


def test_exact_dates_then_the_days_worked_before_the_advance():
    s, out = play(START + ["1 October se 20 October", "12 din"] + TAIL, model("monthly_rate", 10000, "₹10,000 per month"))
    assert out[1]["action"] == "ask_dates" and "which date to which date" in out[1]["agent_text"]
    assert "How many days did you actually work in this period?" in out[2]["agent_text"]
    assert out[3]["state"] == c.ASK_ADVANCE and "advance" in out[3]["agent_text"].lower()
    assert "From 1 October 2026 to 20 October 2026, you worked 12 days." in out[5]["agent_text"]
    case = s["case"]
    assert (case["work_start"], case["work_end"], case["days_worked"], case["agreed_days"]) == ("2026-10-01", "2026-10-20", 12, 20)
    assert (case["expected"], case["outstanding"]) == (6000, 3000)                  # ₹10,000 ÷ 20 × 12
    assert bill_dates.bill_lines(case, "en-mix")[0] == "Work period: 1 October 2026 to 20 October 2026"


def test_pata_nahi_to_the_dates_then_the_month_then_the_days():
    s, out = play(START + ["pata nahi", "October 2026", "12 din"] + TAIL, model("monthly_rate", 10000, "₹10,000 per month"))
    assert "Which month and year?" in out[2]["agent_text"]
    assert out[3]["agent_text"].startswith("All right, October 2026.") and "How many working days" in out[3]["agent_text"]
    case = s["case"]
    assert case["work_month"] == "2026-10" and not case.get("work_start") and case["days_worked"] == 12
    assert bill_dates.bill_lines(case, "en-mix")[0] == "Work period: October 2026"
    assert "did not give exact dates" not in " ".join(bill_dates.bill_lines(case, "en-mix"))


def test_a_full_month_is_the_whole_monthly_wage_and_the_bill_says_so():
    s, out = play(START + ["October, poora mahina"] + TAIL, model("monthly_rate", 10000, "₹10,000 per month"))
    assert out[2]["agent_text"].startswith("All right, October 2026.") and out[2]["state"] == c.ASK_ADVANCE
    case = s["case"]
    assert (case["expected"], case["outstanding"], case.get("full_month")) == (10000, 7000, True)
    assert bill_dates.bill_lines(case, "en-mix")[0] == "Work period: October 2026 (full month)"


def test_a_weekly_wage_gets_the_dates_too():
    s, out = play(["paisa nahi mila", "₹5,000 a week", "1 October se 14 October", "12 din"],
                  model("weekly_rate", 5000, "₹5,000 a week"))
    assert out[1]["action"] == "ask_dates" and out[3]["state"] == c.ASK_ADVANCE
    assert (agent._active(s, "regular_days") or {}).get("value") == 12


def test_an_answer_with_other_wage_facts_is_the_agents_turn():
    s, out = play(START + ["₹3,000 advance"], model("monthly_rate", 10000, "₹10,000 per month"))
    assert s.get("dq_done") and not s.get("dq") and (agent._active(s, "advance") or {}).get("value") == 3000


def test_a_stated_day_count_or_period_keeps_its_own_path():
    for said in ("I worked 3 days, 900 per day", "weekly wage ₹5,000 this week"):
        s = c.new_session()
        s["language"] = "en-mix"
        c.opening(s)
        c.record_turn(s, said, s["state"])
        s.setdefault("ledger", [])
        agent._store(s, "daily_rate", 900, "900 per day", agent.PRIMARY, "high")
        assert agent._dates_first_ask(s) is None
