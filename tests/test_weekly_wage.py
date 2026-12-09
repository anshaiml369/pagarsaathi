"""WEEKLY WAGE STAYS WEEKLY: a weekly wage for a full week (no day count said) is the week's earning,
₹5,000, not 6 × ₹833 = ₹4,998. A day count ("4 days this week") keeps the daily path."""
import pytest

import agent
import app as app_module
import conversation as c
import derive
import observe
from tests.agent_script import ScriptedModel, fact, say

FULL = "weekly wage ₹5,000 this week, no advance, nothing received"
COMPOUND = ["This week I worked 6 days.", "They pay me ₹5,000 a week.",
            "I also did 7 hours of overtime at ₹500 per hour.", "I took ₹3,000 advance. I got nothing else."]


@pytest.fixture()
def cl(monkeypatch):
    import agent_llm
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def finish(cl, lines, lang="en-mix"):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, said, pending = r["session_id"], [], list(lines)
    for _ in range(12):                    # each line once; one "Yes." / "No, nothing else." if asked
        if r.get("state") == "ASK_SEND":
            break
        text = pending.pop(0) if pending else ("Yes." if r.get("state") == "CONFIRM" else "No, nothing else.")
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        said.append(r["agent_text"].replace("\xa0", ""))      # textsep.py adds a no-break space before "."
    assert r["state"] == "ASK_SEND", said
    return r, said


def test_full_week_derives_the_weekly_wage_with_no_conversion():
    d = derive.derive(observe.extract(FULL))
    plan = d["canonical"]["wage_plan"]
    assert d["canonical"]["expected"] == 5000 and d["canonical"]["outstanding"] == 5000
    assert plan["formula"] == "weekly wage ₹5,000 for the week" and plan["conversion"] == "none"
    assert d["derivation"]["rate"]["value"] == 5000


def test_full_week_on_the_rules_path_owes_5000_everywhere(cl):
    r, said = finish(cl, [FULL])
    case = r["case_data"]
    assert case["expected"] == 5000 and case["outstanding"] == 5000 and case["wage_unit"] == "week"
    readback = next(s for s in said if "Is that correct?" in s)
    assert "Your weekly wage was ₹5,000. No advance. Outstanding ₹5,000. Is that correct?" in readback
    assert [b["label"] for b in case["breakdown"]] == ["Weekly wage", "Advance", "Received", "Outstanding"]
    assert "Weekly wage: ₹5,000" in r["message_draft"] and "Outstanding: ₹5,000" in r["message_draft"]
    d = cl.post("/actions", json={"session_id": r["session_id"], "actions": ["save", "complaint"]}).get_json()
    assert "5,000" in d["escalation_draft"] and "4,998" not in d["escalation_draft"]
    page = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    assert "Weeks: 1 · Rate: ₹5,000/week" in page
    assert "Weekly wage ₹5,000 − Advance ₹0 − Received ₹0 = Outstanding ₹5,000" in page
    everything = " ".join(said) + str(case) + r["message_draft"] + d["escalation_draft"] + page
    assert "4,998" not in everything and "4998" not in everything and "₹833" not in everything


def test_full_week_through_the_agent_owes_5000():
    model = ScriptedModel([[[fact("weekly_rate", 5000, "weekly wage ₹5,000"), fact("advance", 0, "no advance"),
                             fact("payment", 0, "nothing received", separate=True)],
                            [say("Thank you.", ready=True)]]])
    s = c.new_session()
    s["language"] = "en-mix"
    c.opening(s)
    r = agent.turn(s, FULL, chat=model)
    assert r["state"] == c.CONFIRM and s["facts"] == {"days": 1, "rate": 5000, "advance": 0, "payments": 0}
    assert r["agent_text"].endswith("Your weekly wage was ₹5,000. No advance. Outstanding ₹5,000. Is that correct?")


def test_four_days_of_a_weekly_wage_keeps_the_daily_path_3332(cl):
    obs = observe.extract("I worked 4 days this week, ₹5,000 a week.") + observe.extract("No advance.") + \
        observe.extract("Nothing received.", {"asking": "payments"})
    d = derive.derive(obs)
    assert not d["canonical"].get("wage_plan")
    assert d["canonical"]["outstanding"] == 3332 and (d["canonical"]["days"], d["canonical"]["rate"]) == (4, 833)
    assert d["derivation"]["rate"]["formula"] == "5000/wk ÷ 6 d ≈ 833/day"      # the assumption, said aloud
    assert d["derivation"]["rate"]["assumption"] == "6 working days/week"


def test_a1_still_700():
    s = c.new_session()
    c.opening(s)
    # no dates given ("pata nahi" to both date questions), so the stated 4.33-weeks estimate is confirmed with "haan"
    for t in ("kuch 5-6 mahine, har hafte paanch din, roz 700, advance nahi, 90,300 mila", "pata nahi", "pata nahi",
              "haan", "haan"):
        c.step(s, t, c.local_extract)
        if s["case"]:
            break
    assert s["case"]["outstanding"] == 700


def test_compound_overtime_case_still_5498(cl):
    r, _ = finish(cl, COMPOUND)
    assert r["case_data"]["outstanding"] == 5498 and r["case_data"]["expected"] == 8498


def test_agent_that_stores_only_advance_and_payment_keeps_the_weekly_read_back():
    """Live run af7e188: the agent stored no weekly_rate and the rules path answered; the plan was dropped
    because the ledger was not empty, so the read-back said "1 days, 5000 rupees a day"."""
    model = ScriptedModel([[[fact("advance", 0, "no advance"), fact("payment", 0, "nothing received", separate=True)],
                            [say("Thank you.", ready=True)]]])
    s = c.new_session()
    s["language"] = "en-mix"
    c.opening(s)
    assert agent.turn(s, FULL, chat=model) is None                  # not ready: the rules path takes the turn
    r = c.step(s, FULL, c.local_extract)
    assert s["wage_plan"]["unit"] == "week"
    assert r["agent_text"].endswith("Your weekly wage was ₹5,000. No advance. Outstanding ₹5,000. Is that correct?")
    assert "a day" not in r["agent_text"]
    r = c.step(s, "Yes.", c.local_extract)
    assert s["case"]["outstanding"] == 5000 and s["case"]["breakdown"][0]["label"] == "Weekly wage"


def test_unfinished_agent_turn_with_a_weekly_ledger_keeps_the_weekly_read_back():
    """Live run c8978fd: the agent recorded the weekly wage but not the payment and did not finish; the rules
    answered and adopted the plan into the facts, but the session held no plan, so the read-back was daily."""
    s = c.new_session()
    s["language"] = "en-mix"
    c.opening(s)
    s.setdefault("ledger", [])
    agent._store(s, "weekly_rate", 5000, "weekly wage ₹5,000", agent.PRIMARY, "high")
    agent._store(s, "advance", 0, "no advance", agent.PRIMARY, "high")
    s["wage_plan"] = None                                           # what the unfinished agent turn left
    r = c.step(s, FULL, c.local_extract)
    assert r["agent_text"].endswith("Your weekly wage was ₹5,000. No advance. Outstanding ₹5,000. Is that correct?")
    c.step(s, "Yes.", c.local_extract)
    assert s["case"]["outstanding"] == 5000 and s["case"]["breakdown"][0]["label"] == "Weekly wage"
