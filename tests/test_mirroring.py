"""Phase 64: the reply mirrors the language of the worker's most recent message. Five conversations,
one per input language, no language picked in advance; each ends at ₹1,200 (6 × 700 − 3000) with
the agent lines in the worker's script. Rules path here; scripts/live_e2e.py runs the same lines live."""
import pytest

from scripts.live_e2e import CASES, share

import language


@pytest.fixture()
def cl(tmp_path, monkeypatch):
    import agent_llm
    import app as app_module
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    database.init_db()
    return app_module.app.test_client()


@pytest.mark.parametrize("name", ["mirror-en", "mirror-hinglish", "mirror-hindi", "mirror-mr", "mirror-gu"])
def test_reply_mirrors_the_worker(cl, name):
    case = CASES[name]
    r = cl.post("/turn", json={}).get_json()
    sid, agent = r["session_id"], []
    for text in case["lines"]:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        agent.append(r["agent_text"])
    assert r["case_data"]["outstanding"] == case["outstanding"], agent
    lo, hi = case["range"]
    good = [a for a in agent if share(a, lo, hi) > 0.6]
    assert len(good) == len(agent), [a for a in agent if a not in good]


def test_a_bare_number_keeps_the_language():
    assert language.mirror("700", "gu") == ("gu", "roman")
    assert language.mirror("3000", "en-mix") == ("en-mix", "roman")


def test_hindi_in_devanagari_is_shown_in_devanagari():
    assert language.mirror("मैंने 6 दिन काम किया", "hi") == ("hi", "deva")
    assert language.mirror("maine 6 din kaam kiya", "hi", "deva") == ("hi", "roman")


def test_script_nudge_catches_a_devanagari_reply_to_english():
    import conversation
    s = {"language": "en-mix"}
    assert conversation.script_nudge(s, "I worked 6 days", {"agent_text": "ठीक है, 6 दिन।"}) == \
        conversation.LANG_NUDGE["latin"]
    assert conversation.script_nudge(s, "I worked 6 days", {"agent_text": "All right, 6 days."}) is None
    g = {"language": "gu"}
    assert conversation.script_nudge(g, "મેં છ દિવસ કામ કર્યું", {"agent_text": "Theek hai, 6 din."}) == \
        conversation.LANG_NUDGE["gu"]
    h = {"language": "hi"}                    # Hindi in Devanagari: the Devanagari field is the one shown
    assert conversation.script_nudge(h, "मैंने 6 दिन काम किया", {"agent_text": "Theek hai", "agent_text_hi": "ठीक है"}) is None


def test_decide_mirrored_reprompts_once_and_logs_it():
    import conversation
    calls = []

    def fake(session, text, nudge=None):
        calls.append(nudge)
        return {"agent_text": "All right, 6 days." if nudge else "ठीक है, 6 दिन।"}

    s = {"language": "en-mix"}
    d = conversation.decide_mirrored(s, "I worked 6 days", fake)
    assert d["agent_text"] == "All right, 6 days." and calls == [None, conversation.LANG_NUDGE["latin"]]
    assert s["mirror_retry"] == {"nudge": conversation.LANG_NUDGE["latin"], "fixed": True}


def test_script_nudge_catches_hinglish_in_reply_to_english():
    import conversation
    s = {"language": "en-mix"}
    # the two lines the first live mirror-en run returned
    for bad in ("Theek hai, aapko koi advance nahi mila. Ab tak aapko kitne paise mile hain is kaam ke liye?",
                "Theek hai, ₹3,000 mila. Ab main aapke hisaab ko aage badhaata hoon."):
        assert conversation.script_nudge(s, "No advance.", {"agent_text": bad}) == conversation.LANG_NUDGE["english"]
    ok = "Okay, no advance received. How much payment have you received so far for this work?"
    assert conversation.script_nudge(s, "No advance.", {"agent_text": ok}) is None
    h = {"language": "hi"}                    # a Hinglish worker getting Hinglish is fine
    assert conversation.script_nudge(h, "advance nahi mila", {"agent_text": "Theek hai, koi advance nahi mila."}) is None


OUT_OF_ORDER = {      # numbers out of order: Python's run-time acknowledgements must be in the language too
    "en-mix": (("a", "z"), ["I worked 6 days.", "No advance, 3000 received.", "700 per day.", "Yes."]),
    "mr": (("\u0900", "\u097F"), ["मी सहा दिवस काम केलं.", "ॲडव्हान्स नाही, 3000 मिळाले.", "रोज 700", "हो"]),
    "gu": (("\u0A80", "\u0AFF"), ["મેં છ દિવસ કામ કર્યું.", "એડવાન્સ નહીં, 3000 મળ્યા.", "રોજ 700", "હા"]),
}


@pytest.mark.parametrize("lang", list(OUT_OF_ORDER))
def test_out_of_order_numbers_stay_in_the_language(cl, lang):
    (lo, hi), lines = OUT_OF_ORDER[lang]
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, agent = r["session_id"], [r["agent_text"]]
    for text in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        agent.append(r["agent_text"])
    assert r["case_data"]["outstanding"] == 1200, agent
    assert all(share(a, lo, hi) > 0.6 for a in agent), agent
    if lang == "en-mix":
        assert all(language.hinglish_words(a) < 2 for a in agent), agent
