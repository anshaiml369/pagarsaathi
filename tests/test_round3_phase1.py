"""Round 3, Phase 1: fixes 4, 5, 8, 9, 10, 11 from docs/ROUND3_SPEC.md §2 (1, 2, 3, 6, 7 are in
tests/test_top3_fixes.py and tests/test_fixes_6_7.py)."""
import time

import pytest

import agent
import agent_llm
import app as app_module
import conversation as c
import lock
from tests.agent_script import ScriptedModel, fact, say


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def started(lang):
    s = c.new_session()
    s["language"] = lang
    c.opening(s)
    return s


class NeverCalled:
    """A model that must not be asked: the answer is Python's."""
    def __call__(self, *a, **k):
        raise AssertionError("the model was asked a question Python answers")


def shown(r, lang):
    return r["speak_text"] if lang == "hi" else r["agent_text"]


# ---------- Fix 4: identity ----------

@pytest.mark.parametrize("lang,question,expect", [
    ("hi", "Who built you?", "छात्रों का बनाया प्रोजेक्ट"),
    ("en-mix", "Who built you?", "a student project built for the Scaler × Wispr Flow hackathon"),
    ("en-mix", "Are you a government app?", "I am not a government app"),
])
def test_fix4_identity_through_the_agent_is_the_checked_line(lang, question, expect):
    s = started(lang)
    c.step(s, "6 din kaam kiya" if lang == "hi" else "I worked 6 days", c.local_extract)
    r = agent.turn(s, question, chat=NeverCalled())
    assert expect in shown(r, lang) and lock.TEMPLATE[lang] not in shown(r, lang)
    assert not lock.violates(shown(r, lang), lang)


# ---------- Fix 5: minimum wage ----------

@pytest.mark.parametrize("lang,question,expect", [
    ("en-mix", "What is the minimum wage in Maharashtra?", "fixed by each state"),
    ("hi", "Minimum wage kitna hai?", "हर राज्य तय करता है"),
])
def test_fix5_minimum_wage_through_the_agent(lang, question, expect):
    s = started(lang)
    r = agent.turn(s, question, chat=NeverCalled())
    text = shown(r, lang)
    assert expect in text and "1800-833-9020" in text and "₹" not in text      # no rupee figure invented


def test_fix5_prompt_and_glossary_say_the_same():
    prompt = open("prompts/agent.txt", encoding="utf-8").read()
    assert "fixed by each state" in prompt and "Never state a rupee figure" in prompt
    assert "not a government" in agent.GLOSSARY["helpline"] and "Government of India" not in agent.GLOSSARY["helpline"]


# ---------- Fix 8: an answer about another slot does not settle "was it cut?" ----------

@pytest.mark.parametrize("lang,lines", [
    ("hi", ["10 din", "roz 500", "thekedar se 1000 udhaar liya tha", "kuch nahi mila", "haan mazdoori se kaatenge", "haan"]),
    ("en-mix", ["10 days", "500 per day", "I borrowed 1000 from the contractor", "nothing received",
                "yes, he will cut it from my wages", "Yes."]),
])
def test_fix8_payment_answer_keeps_the_loan_question(cl, lang, lines):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid = r["session_id"]
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
    assert r["case_data"]["outstanding"] == 4000 and r["facts"]["advance"] == 1000 and r["facts"]["payments"] == 0


def test_fix8_case_m3_keeps_the_advance(cl):
    r = cl.post("/turn", json={"language": "hi"}).get_json()
    sid = r["session_id"]
    for t in ["Total 8 days ka kaam, rate 500 per day", "advance 1000 liya", "nothing received", "haan"]:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
    assert r["case_data"]["outstanding"] == 3000 and r["facts"]["advance"] == 1000


# ---------- Fix 9: context in a bundled first message is acknowledged, in the session language ----------

BUNDLES = ["teen saal se is thekedar ke paas hoon, is hafte 6 din kaam kiya, roz 700, advance nahi, kuch nahi mila",
           "pichhle hafte hospital tha, 4 din kaam kiya, roz 600, advance nahi, kuch nahi mila",
           "bhai se 2000 udhaar liya woh alag hai, 5 din kaam kiya roz 800, advance nahi, 1000 mile",
           "thekedar bhaag gaya, 10 din kaam kiya, roz 500, advance 1000, kuch nahi mila",
           "do saal se yahin kaam karta hoon. is mahine 8 din kaam kiya, roz 700, advance nahi, 2000 mile"]
ACK = {"hi": c.ACK_MARKERS + ("समझ सकता", "दुख", "गिनेंगे", "काम आएगा"),
       "en-mix": ("understand", "sorry", "separate loan", "will help"),
       "mr": ("समजू शकतो", "वाईट वाटले", "धरणार नाही", "उपयोगी"), "gu": ("સમજી શકું", "દુઃખ", "નહીં ગણીએ", "કામ આવશે")}


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
@pytest.mark.parametrize("line", BUNDLES)
def test_fix9_bundled_context_is_acknowledged_and_holds_the_lock(lang, line):
    s = started(lang)
    r = c.step(s, line, c.local_extract)
    text = shown(r, lang)
    assert any(m in text.lower() for m in ACK[lang]), text
    assert not lock.violates(text, lang), text


# ---------- Fix 10: one agent turn is capped; the rules take over ----------

def test_fix10_a_slow_model_hands_the_turn_to_the_rules(cl, monkeypatch):
    monkeypatch.setattr(agent, "TIMEOUT_S", 2.0)

    class Slow:
        def __call__(self, *a, **k):
            time.sleep(3.0)
            return {"role": "assistant", "content": None, "tool_calls": []}, {}
    s = started("hi")
    t0 = time.monotonic()
    assert agent.turn(s, "6 din kaam kiya", chat=Slow()) is None          # past the cap: no agent reply
    r = c.step(s, "6 din kaam kiya", c.local_extract)                     # the rules answer the same turn
    assert time.monotonic() - t0 < 12 and s["facts"].get("days") == 6 and r["agent_text"]


def test_fix10_default_cap_is_under_the_client_timeout():
    assert agent.TIMEOUT_S <= 10 < 15


# ---------- Fix 11: an empty turn ----------

@pytest.mark.parametrize("lang,expect", [("hi", "कुछ सुनाई नहीं दिया"), ("en-mix", "I didn't catch that"),
                                         ("mr", "काही ऐकू आलं नाही"), ("gu", "કંઈ સંભળાયું નહીં")])
def test_fix11_empty_turn_is_a_polite_reply_not_an_error(cl, lang, expect):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid = r["session_id"]
    resp = cl.post("/turn", json={"session_id": sid, "text": "   "})
    d = resp.get_json()
    assert resp.status_code == 200 and "error" not in d and expect in d["agent_text"]
    assert not lock.violates(d["agent_text"], lang)


def test_fix11_case_n1_continues(cl):
    r = cl.post("/turn", json={"language": "hi"}).get_json()
    sid = r["session_id"]
    for t in ["", "6 din kaam kiya", "roz 700", "advance nahi", "kuch nahi mila", "haan"]:
        resp = cl.post("/turn", json={"session_id": sid, "text": t})
        assert resp.status_code == 200
        r = resp.get_json()
    assert r["case_data"]["outstanding"] == 4200
