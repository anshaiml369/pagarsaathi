"""The on-camera case (docs/RECORD.md): "I took ₹3,000 advance. I got nothing else." is one amount, an advance. Live 766fb11 stored it as advance AND payment and ended at ₹2,498; it must end at ₹5,500
(₹5,000 for the full week + 7 × ₹500 − ₹3,000). The model is scripted (tests/agent_script.py); the guard is real code."""
import agent
import agent_llm
import conversation as c
from tests.agent_script import ScriptedModel, fact, say

LINE = "I took ₹3,000 advance. I got nothing else."


def test_one_amount_in_one_sentence_is_not_both_advance_and_payment():
    s = c.new_session()
    c.opening(s)
    s["language"], s["language_locked"] = "en-mix", True
    model = ScriptedModel([[[fact("regular_days", 6, "worked 6 days"), fact("weekly_rate", 5000, "₹5,000 a week"),
                             say("Got it. Did you do overtime?")]],
                           [[fact("overtime_hours", 7, "7 hours of overtime"),
                             fact("overtime_rate_per_hour", 500, "₹500 per hour"), say("Any advance or payment?")]],
                           [[fact("advance", 3000, "₹3,000 advance"), fact("payment", 3000, "₹3,000 advance")],
                            # after the refusal note: what a correct model does next
                            [fact("payment", 0, "I got nothing else"),
                             say("Thank you, I have everything.", ready=True)]]])
    agent.turn(s, "This week I worked 6 days. They pay me ₹5,000 a week.", chat=model)
    agent.turn(s, "I also did 7 hours of overtime at ₹500 per hour.", chat=model)
    r = agent.turn(s, LINE, chat=model)
    notes = [x for x in model.seen if "already stored as the advance" in str(x)]
    assert notes, model.seen[-3:]                                   # the payment twin was refused, with a reason
    assert [e["value"] for e in s["ledger"] if e["kind"] == "payment"] == [0]
    assert r["state"] == c.CONFIRM
    c.step(s, "Yes.", c.local_extract)
    assert s["case"]["expected"] == 8500 and s["case"]["received"] == 3000 and s["case"]["outstanding"] == 5500


def test_a_separate_payment_of_the_same_amount_is_still_recorded():
    s = c.new_session()
    c.opening(s)
    model = ScriptedModel([[[fact("advance", 3000, "₹3,000 advance"),
                             fact("payment", 3000, "₹3,000 advance", separate=True), say("Anything else?")]]])
    agent.turn(s, "₹3,000 advance and another ₹3,000 advance paid later", chat=model)
    assert [e["kind"] for e in s["ledger"]] == ["advance", "payment"]
