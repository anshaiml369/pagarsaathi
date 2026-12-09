"""Two bugs from a live run: the app asked "रोज़ का कितना पैसा?" before it knew how the wage was fixed, and the
read-back said "महीने में क़रीब 4.3 हफ़्ते — क़रीब 17 दिन" although the worker gave the dates (5 to 20 November).

The wage question is the wage type ("Mazdoori kaise tay hui thi — mahine ka, hafte ka, ya roz ka?"); the worker's
dates decide the days, and the 4.3-weeks month is reachable only with no dates."""
import pytest

import agent
import conversation as c
import derive
import drafts
from tests.agent_script import ScriptedModel, fact, say

RATE_Q = "Mazdoori kaise tay hui thi — mahine ka, hafte ka, ya roz ka?"
DAILY = ("रोज़ का", "Roz ki mazdoori", "roz ke kitne", "Ek din ke", "per day")
LIVE = ["maine 5 November se 20 November tak kaam kiya.", "maine har hafte chaar din kaam kiya.",
        "kuch total 10,000 nakki hua tha.", "mahine ka", "advance nahi liya", "kuch nahi mila", "haan"]


def run(lines, lang="hi"):
    s = c.new_session()
    s["language"] = lang
    c.opening(s)
    out = []
    for t in lines:
        r = c.step(s, t, c.local_extract)
        out.append(r)
        if s["case"]:
            break
    return s, out


def said(out):
    return " ".join(r["agent_text"] for r in out)


# 1. dates + 4 days a week + a monthly wage: no 4.3, the days come from the range
def test_dates_and_days_a_week_never_use_4_3():
    s, out = run(LIVE)
    text = said(out)
    assert "4.3" not in text and "4.33" not in text
    assert "5 November 2026 se 20 November 2026, 16 din, hafte mein 4 din — kareeb 9 din." in out[1]["agent_text"]
    rb = next(r["agent_text"] for r in out if r.get("qtype") == "readback")
    assert "₹10,000 ÷ 17 × 9 = ₹5,294" in rb and "Baaki ₹5,294" in rb
    case = s["case"]
    assert case["outstanding"] == 5294
    assert (case["work_start"], case["work_end"], case["work_month"]) == ("2026-11-05", "2026-11-20", "2026-11")


# 2. the same case: the wage type is asked, never a daily rate
def test_dates_case_never_asks_a_daily_rate():
    _, out = run(LIVE)
    assert out[1]["agent_text"].endswith(RATE_Q)
    for r in out:
        if r.get("qtype", "").startswith(("ask_number:rate", "ask_rate", "simpler:rate", "angle:rate")):
            assert not any(d in r["agent_text"] for d in ("रोज़ का कितना", "Roz ki mazdoori", "Ek din ke"))
    # "kuch total 10,000 nakki hua tha" with no type and no month in play: one question naming the types
    assert out[2]["qtype"] == "ask_rate_kind"
    assert out[2]["agent_text"] == "₹10,000 mahine ka hai, hafte ka, roz ka, ya poore kaam ka total?"


# 3. no dates, a month named, 4 days a week: the assumption is said aloud in the read-back and confirmed
def test_no_dates_month_named_says_the_fallback_aloud():
    s, out = run(["February 2026 mein kaam kiya, mahine ke 10,000 milte the, hafte mein 4 din",
                  "advance nahi", "kuch nahi mila", "haan"])
    rb = next(r["agent_text"] for r in out if r.get("qtype") == "readback")
    assert "Hafte mein 4 din, February mein 4 hafte — kareeb 16 din." in rb and rb.rstrip().endswith("Sahi hai?")
    assert s["case"]["outstanding"] == 10000


def test_no_dates_no_month_says_4_3_aloud():
    s, out = run(["ek mahina kaam kiya, mahine ke 10,000 milte the, hafte mein 4 din",
                  "advance nahi", "kuch nahi mila", "haan"])
    rb = next(r["agent_text"] for r in out if r.get("qtype") == "readback")
    assert "mahine mein kareeb 4.3 hafte" in rb          # the only place 4.3 is allowed: no dates, said aloud
    assert s["case"]["outstanding"] == 10000


# 4. no dates, no month, 4 days a week: the weeks are asked
def test_no_dates_no_month_asks_the_weeks():
    _, out = run(["maine hafte mein 4 din kaam kiya"])
    assert out[0]["agent_text"] == "Hafte mein 4 din. Aise kitne hafte ya mahine kaam kiya?"


# 5. "roz ka" first: the daily amount is asked, the type is not asked again
def test_roz_ka_asks_the_daily_amount_once():
    s, out = run(["maine 6 din kaam kiya", "roz ka", "700", "advance nahi", "kuch nahi mila", "haan"])
    assert out[0]["agent_text"] == RATE_Q
    assert out[1]["agent_text"] == "Roz ki mazdoori kitni thi?"
    assert sum(RATE_Q in r["agent_text"] for r in out) == 1
    assert s["case"]["outstanding"] == 4200


# 6. "10,000 total": one clarifying question, never a daily-rate question
def test_total_amount_is_clarified_once_never_as_daily():
    s, out = run(["maine 6 din kaam kiya", "10,000 total", "poore kaam ka", "advance nahi", "kuch nahi mila", "haan"])
    assert sum(r.get("qtype") == "ask_rate_kind" for r in out) == 1
    assert not any(d in said(out[1:]) for d in DAILY)
    rb = next(r["agent_text"] for r in out if r.get("qtype") == "readback")
    assert "Poore kaam ke ₹10,000 tay the." in rb
    msg = drafts.whatsapp_message(s["case"], "hi")
    assert "पूरे काम के लिए तय: ₹10,000" in msg and "1 दिन ×" not in msg


def test_month_in_play_takes_a_bare_amount_as_monthly():
    _, out = run(["maine November 2026 mein kaam kiya", "10,000 nakki hua tha"])
    assert all(r.get("qtype") != "ask_rate_kind" for r in out)


# the hard guard: the 4.3-weeks month is unreachable with dates
def test_the_4_3_month_raises_with_dates():
    with pytest.raises(derive.DatesKnown):
        derive._month_assumption(("2026-11-05", "2026-11-20"))
    assert derive._month_assumption() == derive.MONTH_WEEKS
    assert derive.weeks_in_month(dates=("2026-11-05", "2026-11-20")) != derive.MONTH_WEEKS
    obs = [{"type": "date_range", "start": "2026-11-05", "end": "2026-11-20"},
           {"type": "period", "value": 1, "unit": "month"}, {"type": "frequency", "days_per_week": 4}]
    entry, _ = derive.derive_days(obs)
    assert entry["value"] == 9 and entry["calendar"]["approx"] and not entry.get("assumption_used")


# the AI path: the model's daily-rate question is replaced, the untyped amount is asked, the dates decide
def _agent_run(script):
    s = c.new_session()
    s["language"] = "hi"
    c.opening(s)
    model = ScriptedModel(script)
    out = [agent.turn(s, t, chat=model) for t in LIVE[:3] + ["mahine ka", "advance nahi liya, kuch nahi mila"]]
    return s, out


def test_agent_path_live_transcript():
    s, out = _agent_run([
        [[say("आपने हफ़्ते में कितने दिन काम किया?")]],
        [[fact("regular_days", 4, "har hafte chaar din")], [say("ठीक है। हर दिन की मजदूरी कितनी थी?")]],
        [[fact("monthly_rate", 10000, "kuch total 10,000 nakki hua tha")], [say("कोई एडवांस लिया था?")]],
        [[say("कोई एडवांस लिया था?")]],
        [[fact("advance", 0, "advance nahi liya"), fact("payment", 0, "kuch nahi mila")], [say("ठीक है।", ready=True)]],
    ])
    assert "हर दिन की मजदूरी" not in out[1]["agent_text"]
    assert "16 din, hafte mein 4 din — kareeb 9 din." in out[1]["agent_text"]   # agent.turn gives the Roman line
    assert out[1]["agent_text"].endswith(RATE_Q)
    assert out[2]["action"] == "ask_rate_kind"
    rb = out[4]["agent_text"]
    # a date range: the denominator is the calendar days in it (5–20 November = 16), never the month's weekdays
    assert "₹10,000 ÷ 16 × 9 = ₹5,625" in rb and "4.3" not in rb and "₹5,625" in rb.split("÷")[-1]


def test_agent_daily_question_is_kept_once_the_wage_type_is_known():
    s = c.new_session()
    s["language"] = "hi"
    c.opening(s)
    agent.turn(s, "roz ke 700 milte the", chat=ScriptedModel([[[fact("daily_rate", 700, "roz ke 700")],
                                                                [say("कितने दिन काम किया?")]]]))
    line = ("Roz ke kitne?", "रोज़ के कितने?")
    assert agent._rate_type_line(s, line) is None
