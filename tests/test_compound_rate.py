"""Phase 67 hard test: the failed overtime conversation, through the real /turn endpoint.

The model is scripted (tests/agent_script.py): it makes the tool calls a correct LLM makes for each
exact worker line. Everything else is the real code: quote and range checks, memory, derive.py,
the read-back, the worker's yes, wage_math.py, the repeat guard and the voice plan.

Interpretation (documented in derive.derive_ledger):
- 4 regular days; 2 overtime days are NOT added to regular days; 7 overtime hours at ₹500/hour.
- ₹5,000 a week → daily rate by the project's existing rule (derive.DEFAULT_DAYS_PER_WEEK = 6,
  the same rule derive_rate() has always used, stated to the worker): round(5000 / 6) = ₹833.
- ₹3,000 advance (taken mid-way, cut from wages) and a separate ₹3,000 received: both subtracted;
  the read-back says so in words, so the worker can say no.
- 4 × 833 + 7 × 500 − 3,000 − 3,000 = 832.
"""
import pytest

import agent
import agent_llm
import conversation as c
from tests.agent_script import ScriptedModel, fact, say

LINES = [
    "इस हफ्ते मैंने चार दिन काम किया। और 2 दिन का overtime किया।",
    "over time के लिए ₹500 हर घंटे",
    "Overtime में मैंने कुल 7 घंटे काम किए।",
    "हाँ, मैंने बीच में कुछ 3,000 रुपये लिए थे उनसे।",
    "ये पैसे मेरी मजदूरी से काटे गए।",
    "कहा ना, ₹3,000 मिले।",
    "₹500 प्रति घंटे के हिसाब से मैंने 2 दिन overtime किया था... हफ्ते का कुछ ₹5,000 वो लोग मुझे देते हैं।",
    "हफ्ते में 6 दिन।",           # the answer to Python's "आपके हफ़्ते में आम तौर पर कितने दिन काम होता है?" (8 December)
]

SCRIPT = [
    [[fact("regular_days", 4, "चार दिन काम किया"), fact("overtime_days", 2, "2 दिन का overtime")],
     [say("Theek hai: 4 din kaam, 2 din overtime. Overtime ka rate kya tha?",
          hi="ठीक है: 4 दिन काम, 2 दिन ओवरटाइम। ओवरटाइम का रेट क्या था?")]],
    [[fact("overtime_rate_per_hour", 500, "₹500 हर घंटे")],
     [say("Samajh gaya, overtime 500 rupaye ghanta. Overtime kul kitne ghante kiya?",
          hi="समझ गया, ओवरटाइम 500 रुपये घंटा। ओवरटाइम कुल कितने घंटे किया?")]],
    [[fact("overtime_hours", 7, "कुल 7 घंटे")],
     [say("7 ghante overtime. Kya beech mein thekedar se koi paise liye the?",
          hi="7 घंटे ओवरटाइम। क्या बीच में ठेकेदार से कोई पैसे लिए थे?")]],
    [[fact("advance", 3000, "कुछ 3,000 रुपये लिए थे")],
     [say("Kya yeh 3000 aapki mazdoori se kaate gaye?", hi="क्या ये 3000 आपकी मज़दूरी से काटे गए?")]],
    [[("review_settlement", {})],
     [say("Theek hai, 3000 advance mein gine. Is kaam ke ab tak kitne paise mile?",
          hi="ठीक है, 3000 एडवांस में गिने। इस काम के अब तक कितने पैसे मिले?")]],
    [[fact("payment", 3000, "₹3,000 मिले"), ("review_settlement", {})],
     [say("Theek hai, 3000 mile. Aapki regular mazdoori kitni tay thi, roz ki ya hafte ki?",
          hi="ठीक है, 3000 मिले। आपकी रेगुलर मज़दूरी कितनी तय थी, रोज़ की या हफ़्ते की?")]],
    [[fact("overtime_rate_per_hour", 500, "₹500 प्रति घंटे"), fact("overtime_days", 2, "2 दिन overtime"),
      fact("weekly_rate", 5000, "हफ्ते का कुछ ₹5,000")],
     [("review_settlement", {})],
     [say("Samajh gaya, hafte ke 5000 regular, overtime alag.", ready=True,
          hi="समझ गया, हफ़्ते के 5000 रेगुलर, ओवरटाइम अलग।")]],
    [[say("Samajh gaya, hafte mein 6 din.", ready=True, hi="समझ गया, हफ़्ते में 6 दिन।")]],
]


@pytest.fixture()
def client(monkeypatch):
    import app as A
    model = ScriptedModel(SCRIPT)
    monkeypatch.setenv("PAGARSAATHI_AGENT", "on")
    monkeypatch.setattr(agent_llm, "enabled", lambda: True)
    monkeypatch.setattr(agent_llm, "providers", lambda: [("https://scripted.invalid", "k", "m")])
    monkeypatch.setattr(agent_llm, "decide", lambda *a, **k: None)      # the old policy path stays out
    monkeypatch.setattr(agent, "_provider_chat", lambda deadline: model)
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    return A.app.test_client(), model, A


def run(client):
    cl, model, A = client
    replies = [cl.post("/turn", json={}).get_json()]
    sid = replies[0]["session_id"]
    for line in LINES:
        replies.append(cl.post("/turn", json={"session_id": sid, "text": line}).get_json())
    return replies, sid


def test_compound_overtime_case_reaches_832(client):
    replies, sid = run(client)
    cl, model, A = client
    rb = replies[-1]
    assert rb["state"] == c.CONFIRM and rb["text_source"] == "agent"
    # the read-back names the conversion and every component, so the worker can say no
    assert "5000" in rb["speak_text"] and "833" in rb["speak_text"] and "7 घंटे ओवरटाइम 500" in rb["speak_text"]
    assert "दोनों घटाए" in rb["speak_text"]
    assert rb["facts"] == {"days": 4, "rate": 833, "advance": 3000, "payments": 3000}
    assert rb["extras"] == {"overtime_hours": 7, "overtime_rate": 500}
    done = cl.post("/turn", json={"session_id": sid, "text": "हाँ, सही है"}).get_json()
    case = done["case_data"]
    assert case["overtime"] == 3500 and case["base"] == 3332 and case["expected"] == 6832
    assert 826 <= case["outstanding"] <= 838
    assert case["outstanding"] == 832
    session = A.SESSIONS[sid]
    # ₹500/hour never became a daily rate; overtime days never became regular days
    kinds = {(e["kind"], e["value"]) for e in session["ledger"]}
    assert ("daily_rate", 500) not in kinds and ("regular_days", 6) not in kinds
    assert all(e["status"] == "confirmed" for e in session["ledger"])     # yes → provenance says confirmed
    assert all(e["quote"] and e["unit"] for e in session["ledger"])


def test_compound_case_never_repeats_a_question_and_every_turn_has_a_voice(client):
    replies, _ = run(client)
    for a, b in zip(replies, replies[1:]):
        assert not c.same_question(b["agent_text"], a["agent_text"]), (a["agent_text"], b["agent_text"])
    assert all(r["voice"]["plan"] in ("browser", "sarvam", "recorded") for r in replies)


def test_the_last_message_after_the_readback_is_not_discarded(client):
    """The real failure: new facts arrived after the read-back and the agent asked again. Here the
    weekly wage in the last message reopens the interpretation and Python reads back new numbers."""
    replies, _ = run(client)
    assert replies[-2]["state"] != c.CONFIRM          # rate still missing, so no early read-back
    assert replies[-1]["facts"]["rate"] == 833


def test_compound_case_on_the_rules_path_with_no_model_at_all():
    """No LLM, no mock: the rules fallback reads the same lines (after the opening complaint) and
    reaches the same ₹832, with overtime kept apart and no question asked twice in a row."""
    s = c.new_session()
    c.opening(s)
    replies = []
    for t in ["ठेकेदार ने इस हफ्ते पूरे पैसे नहीं दिए।"] + LINES + ["haan", "haan"]:
        replies.append(c.step(s, t, c.local_extract))
        if s["case"]:
            break
    assert s["facts"] == {"days": 4, "rate": 833, "advance": 3000, "payments": 3000}
    assert s["extras"]["overtime_hours"] == 7 and s["extras"]["overtime_rate"] == 500
    assert 826 <= s["case"]["outstanding"] <= 838 and s["case"]["outstanding"] == 832
    for a, b in zip(replies, replies[1:]):
        assert not c.same_question(b["agent_text"], a["agent_text"])
