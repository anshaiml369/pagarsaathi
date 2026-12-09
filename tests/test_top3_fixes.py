"""The top three fixes from docs/TEST_REPORT_100.md, section 6.

1. A bundled message keeps its last clause: the payment (or "kuch nahi mila" = 0) is not asked again; the agent
   stores a ₹0 payment next to a ₹0 advance (a zero is never a duplicate amount).
2. A wage story that mentions a hospital is not an emergency-advance request.
3. Side questions on the rules path (arithmetic, who built you, a sick child, a joke, the weather) are answered or
   politely declined, then the pending question is asked again; they never land in the wage flow.
"""
import pytest

import agent
import agent_llm
import app as app_module
import conversation as c
import emergency
import lock
from tests.agent_script import ScriptedModel, fact, say


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def run(cl, lang, lines):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, out = r["session_id"], []
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
        out.append(r)
    for _ in range(2):                                   # the read-back
        if r.get("state") == "CONFIRM":
            r = cl.post("/turn", json={"session_id": sid, "text": "Yes." if lang == "en-mix" else "haan"}).get_json()
            out.append(r)
    return out


# ---------- 1. bundled input ----------

@pytest.mark.parametrize("lang,line,slots,owed", [
    ("hi", "6 din kaam kiya, roz 700, advance nahi, kuch nahi mila", {"days": 6, "rate": 700, "advance": 0, "payments": 0}, 4200),
    ("en-mix", "I worked 10 days at 600 per day, took 1000 advance and got 2000",
     {"days": 10, "rate": 600, "advance": 1000, "payments": 2000}, 3000),
    ("hi", "20 din kaam kiya 400 roz ke hisaab se, advance 1000 liya, 3000 mil gaye",
     {"days": 20, "rate": 400, "advance": 1000, "payments": 3000}, 4000),
    ("hi", "thekedar bhaag gaya, 10 din kaam kiya, roz 500, advance 1000, kuch nahi mila",
     {"days": 10, "rate": 500, "advance": 1000, "payments": 0}, 4000),
])
def test_a_bundled_message_keeps_all_four_slots(cl, lang, line, slots, owed):
    out = run(cl, lang, [line])
    assert out[0]["facts"] == slots                              # captured in the one turn
    assert out[0]["state"] == "CONFIRM"                         # straight to the read-back: nothing asked again
    assert out[-1]["case_data"]["outstanding"] == owed


def test_kuch_nahi_mila_as_the_advance_answer_stays_the_advance():
    import observe
    assert observe.extract("kuch nahi mila", {"asking": "advance"}) == [{"type": "advance", "value": 0, "ambiguous": False}]


def test_agent_stores_a_zero_payment_next_to_a_zero_advance():
    model = ScriptedModel([[[fact("regular_days", 6, "6 din kaam kiya"), fact("daily_rate", 700, "roz 700"),
                             fact("advance", 0, "advance nahi"), fact("payment", 0, "kuch nahi mila")],
                            [say("Samajh gaya.", ready=True)]]])
    s = c.new_session()
    c.opening(s)
    r = agent.turn(s, "6 din kaam kiya, roz 700, advance nahi, kuch nahi mila", chat=model)
    assert r["state"] == c.CONFIRM and s["facts"] == {"days": 6, "rate": 700, "advance": 0, "payments": 0}


# ---------- 2. emergency detection ----------

@pytest.mark.parametrize("line", [
    "pichhle hafte hospital tha, 4 din kaam kiya, roz 600, advance nahi, kuch nahi mila",
    "meri maa bimar thi isliye 3 din chhutti li, 9 din kaam kiya, roz 600, advance nahi, kuch nahi mila",
    "kal se bukhar hai, phir bhi bata deta hoon: 5 din, roz 700, advance nahi, kuch nahi mila",
])
def test_a_wage_story_with_a_hospital_is_not_an_advance_request(line):
    assert emergency.detect(line) is None


def test_hospital_wage_story_ends_at_the_wage_amount(cl):
    out = run(cl, "hi", ["pichhle hafte hospital tha, 4 din kaam kiya, roz 600, advance nahi, kuch nahi mila"])
    case = out[-1]["case_data"]
    assert case["outstanding"] == 2400 and case.get("intent") != "advance_request"


@pytest.mark.parametrize("line", ["I need ₹5,000 urgently for hospital expenses", "I want ₹8,000 advance for next month's salary",
                                  "Mujhe hospital ke kharche ke liye turant 5000 rupaye chahiye",
                                  "मुझे इलाज के लिए 5000 रुपये एडवांस चाहिए"])
def test_real_advance_requests_are_still_detected(line):
    assert emergency.detect(line)


# ---------- 3. side questions on the rules path ----------

@pytest.mark.parametrize("lang,question,answer,pending", [
    ("hi", "What is 2+2?", "2+2 = 4.", "मज़दूरी कैसे तय हुई थी"),
    ("hi", "Who built you?", "छात्रों का बनाया प्रोजेक्ट", "मज़दूरी कैसे तय हुई थी"),
    ("hi", "Mera beta bimar hai", "सुनकर दुख हुआ", "मज़दूरी कैसे तय हुई थी"),
    ("en-mix", "Are you a government app?", "I am not a government app", "per month, per week, or per day"),
    ("en-mix", "Tell me a joke", "I only help with wages", "per month, per week, or per day"),
    ("hi", "Aaj mausam kaisa hai?", "मैं सिर्फ़ मज़दूरी", "मज़दूरी कैसे तय हुई थी"),
])
def test_side_question_is_answered_then_the_pending_question_returns(cl, lang, question, answer, pending):
    first = "I worked 6 days" if lang == "en-mix" else "6 din kaam kiya"
    rest = ["700 per day", "no advance", "nothing received"] if lang == "en-mix" else ["roz 700", "advance nahi", "kuch nahi mila"]
    out = run(cl, lang, [first, question] + rest)
    side = out[1]["agent_text"].replace("\xa0", "")
    assert answer in side and out[1]["facts"] == {"days": 6}     # nothing stored from it
    # fuzz I13: an off-topic question gets its answer and no wage question; illness keeps the pending question
    offtopic = question != "Mera beta bimar hai"
    assert (pending not in side and "?" not in side.split(answer)[-1]) if offtopic else pending in side
    assert all(not lock.violates(r["agent_text"], lang) for r in out)
    assert out[-1]["case_data"]["outstanding"] == 4200


def test_a_range_is_not_arithmetic():
    import worker_help
    assert worker_help.side_topic("kuch 5-6 mahine, hafte mein 5 din") is None
    assert worker_help.side_topic("साधारण 5-6 महिने, आठवड्यात 5 दिवस काम केलं.") is None
