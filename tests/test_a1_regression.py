"""A1 (5-6 months, 5 days a week, ₹700 a day, no advance, ₹90,300 received) on every path.

Exact-dates brief: "5-6 months" no longer becomes 130 days silently (6 × 4.33 × 5). The app asks for the dates
first. With the dates, Python counts them on the calendar:

    1 July 2026 (a Wednesday) to 31 December 2026 (a Thursday) = 184 calendar days.
    Monday to Friday: July 23 + August 21 + September 22 + October 22 + November 21 + December 23 = 132 days.
    132 × ₹700 = ₹92,400 earned; minus ₹90,300 received = ₹2,100 outstanding (was ₹700 on the 130-day estimate).

A worker who cannot give dates ("pata nahi" twice) hears the estimate out loud ("main mahine ke 4.33 hafte maan
raha hoon — kareeb 130 din") and only a "haan" makes it count: then it is still 130 days and ₹700.
"""
import agent
import conversation as c
import derive
from tests.agent_script import ScriptedModel, fact, say

A1 = "kuch 5-6 mahine, har hafte paanch din, roz 700, advance nahi, 90,300 mila"
DATES = "1 July 2026 se 31 December 2026, hafte mein 5 din"


def _rules(lines):
    s = c.new_session()
    c.opening(s)
    out = []
    for t in lines:
        out.append(c.step(s, t, c.local_extract))
        if s["case"]:
            break
    return s, out


def test_a1_with_exact_dates_on_the_rules_path_is_132_days_and_2100():
    s, out = _rules([A1, DATES, "haan", "haan"])
    assert out[0]["qtype"] == "ask_dates:dates" and "Kis tareekh se kis tareekh tak" in out[0]["agent_text"]
    assert "130" not in out[0]["agent_text"]                                   # no assumed day count first
    assert "1 July 2026 se 31 December 2026 tak, 184 din, Somvaar se Shukravaar — matlab 132 kaam ke din" \
        in out[1]["agent_text"] and out[1]["derivation"]["path"] == "dates"
    assert out[1]["derivation"]["assumption_used"] is False
    assert s["facts"] == {"days": 132, "rate": 700, "advance": 0, "payments": 90300}
    assert s["case"]["expected"] == 92400 and s["case"]["outstanding"] == 2100


def test_a1_month_range_on_the_rules_path_is_the_same_132():
    s, out = _rules([A1, "pata nahi", "July 2026 se December 2026", "haan", "haan"])
    assert out[1]["qtype"] == "ask_dates:months"
    assert s["facts"]["days"] == 132 and s["case"]["outstanding"] == 2100


def test_a1_without_dates_states_the_assumption_and_needs_a_yes():
    s, out = _rules([A1, "pata nahi", "pata nahi", "haan", "haan"])
    said = out[2]["agent_text"]
    assert "exact tareekh nahi batayi" in said and "4.33 hafte maan raha hoon" in said and "130 din" in said
    assert out[2]["derivation"]["assumption_used"] is True and "days" not in out[2].get("facts", {})
    assert s["facts"] == {"days": 130, "rate": 700, "advance": 0, "payments": 90300}
    assert s["case"]["expected"] == 91000 and s["case"]["outstanding"] == 700


def test_a1_observations_are_unchanged_by_the_overtime_reader():
    import observe
    obs = observe.extract(A1)
    assert {o["type"] for o in obs} == {"frequency", "period", "rate", "payment", "advance"}
    assert not any(o.get("per") == "hour" or o["type"].startswith("overtime") for o in obs)
    d = derive.derive(obs)
    assert d["canonical"]["days"] == 130 and d["canonical"]["outstanding"] == 700
    assert d["derivation"]["days"]["assumption_used"] is True and d["assumption_used"] is True   # never silent
    exact = derive.derive(obs + observe.extract(DATES))
    assert exact["canonical"]["days"] == 132 and exact["canonical"]["outstanding"] == 2100
    assert exact["assumption_used"] is False


def test_a1_through_the_agent_asks_the_dates_then_counts_them():
    model = ScriptedModel([[[fact("period_months", 6, "5-6 mahine", range_low=5),
                              fact("days_per_week", 5, "har hafte paanch din"), fact("daily_rate", 700, "roz 700"),
                              fact("advance", 0, "advance nahi"), fact("payment", 90300, "90,300 mila")],
                             [say("Samajh gaya.", ready=True)]],
                           [[say("Theek hai.", ready=True)]]])
    s = c.new_session()
    c.opening(s)
    r = agent.turn(s, A1, chat=model)
    assert r["qtype"] == "ask_dates:dates" and r["state"] == c.ASK_DAYS     # Python asks before any read-back
    r = agent.turn(s, "1 July 2026 se 31 December 2026", chat=model)
    assert r["state"] == c.CONFIRM and r["action"] == "agent_readback"
    assert "132 kaam ke din" in r["agent_text"] and s["facts"]["days"] == 132
    c.step(s, "haan", c.local_extract)
    assert s["case"]["outstanding"] == 2100
    assert derive.derive_ledger(s["ledger"])["facts"]["days"] == 132


def test_a1_through_the_agent_without_dates_says_the_assumption():
    model = ScriptedModel([[[fact("period_months", 6, "5-6 mahine", range_low=5),
                              fact("days_per_week", 5, "har hafte paanch din"), fact("daily_rate", 700, "roz 700"),
                              fact("advance", 0, "advance nahi"), fact("payment", 90300, "90,300 mila")],
                             [say("Samajh gaya.", ready=True)]],
                           [[say("Koi baat nahi.", ready=True)]], [[say("Koi baat nahi.", ready=True)]]])
    s = c.new_session()
    c.opening(s)
    r = agent.turn(s, A1, chat=model)
    assert r["qtype"] == "ask_dates:dates"
    r = agent.turn(s, "pata nahi", chat=model)
    assert r["qtype"] == "ask_dates:months"
    r = agent.turn(s, "pata nahi", chat=model)
    assert r["action"] == "agent_readback" and "4.33 hafte maan raha hoon" in r["agent_text"]
    assert s["facts"]["days"] == 130
    c.step(s, "haan", c.local_extract)
    assert s["case"]["outstanding"] == 700
