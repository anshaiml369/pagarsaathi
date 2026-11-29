"""A1, the on-camera demo, must stay 130 days and ₹700 on every path."""
import agent
import conversation as c
import derive
from tests.agent_script import ScriptedModel, fact, say

A1 = "kuch 5-6 mahine, har hafte paanch din, roz 700, advance nahi, 90,300 mila"


def test_a1_one_sentence_on_the_rules_path():
    s = c.new_session()
    c.opening(s)
    for t in (A1, "haan", "haan"):
        c.step(s, t, c.local_extract)
        if s["case"]:
            break
    assert s["facts"] == {"days": 130, "rate": 700, "advance": 0, "payments": 90300}
    assert s["case"]["expected"] == 91000 and s["case"]["outstanding"] == 700


def test_a1_observations_are_unchanged_by_the_overtime_reader():
    import observe
    obs = observe.extract(A1)
    assert {o["type"] for o in obs} == {"frequency", "period", "rate", "payment", "advance"}
    assert not any(o.get("per") == "hour" or o["type"].startswith("overtime") for o in obs)
    d = derive.derive(obs)["canonical"]
    assert d["days"] == 130 and d["rate"] == 700 and d["outstanding"] == 700


def test_a1_through_the_agent_without_a_new_question():
    model = ScriptedModel([[[fact("period_months", 6, "5-6 mahine", range_low=5),
                              fact("days_per_week", 5, "har hafte paanch din"), fact("daily_rate", 700, "roz 700"),
                              fact("advance", 0, "advance nahi"), fact("payment", 90300, "90,300 mila")],
                             [say("Samajh gaya.", ready=True)]]])
    s = c.new_session()
    c.opening(s)
    r = agent.turn(s, A1, chat=model)
    assert r["state"] == c.CONFIRM and r["action"] == "agent_readback"     # straight to the read-back
    assert s["facts"] == {"days": 130, "rate": 700, "advance": 0, "payments": 90300} and s["extras"] == {}
    assert "130" in r["speak_text"] or "ek sau tees" in r["agent_text"]
    c.step(s, "haan", c.local_extract)
    assert s["case"]["outstanding"] == 700
    assert derive.derive_ledger(s["ledger"])["facts"]["days"] == 130
