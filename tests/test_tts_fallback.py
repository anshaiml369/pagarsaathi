"""Every turn is spoken, or logs voice_off with a reason (app.voice_plan)."""
import conversation as c
import feedback


def _s():
    s = c.new_session()
    c.record_turn(s, "x", c.ASK_DAYS)
    return s


def test_fallback_line_without_a_clip_is_spoken_by_the_browser(monkeypatch):
    import app as A
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    v = A.voice_plan({"agent_text": "Kitne din?", "speak_text": "कितने दिन?", "state": c.ASK_DAYS}, None, None, _s())
    assert v == {"plan": "browser", "note": None}


def test_sarvam_clip_is_the_plan():
    import app as A
    v = A.voice_plan({"agent_text": "a", "speak_text": "ए"}, "/static/tts/x.mp3", "sarvam", _s())
    assert v["plan"] == "sarvam"


def test_sarvam_failure_names_the_browser_fallback(monkeypatch):
    import app as A
    monkeypatch.setenv("SARVAM_API_KEY", "set")
    v = A.voice_plan({"agent_text": "a", "speak_text": "ए"}, None, None, _s())
    assert v["plan"] == "browser" and "sarvam unavailable" in v["note"]


def test_empty_line_logs_voice_off_with_a_reason():
    import app as A
    s = _s()
    v = A.voice_plan({"agent_text": "", "speak_text": "", "state": c.ASK_DAYS}, None, None, s)
    assert v == {"plan": "none", "note": "empty line"}
    assert s["turns"][-1]["voice_off"] == "empty line"
    assert feedback.read()[-1]["event"] == "voice_off" and feedback.read()[-1]["reason"] == "empty line"


def test_no_rules_turn_is_silent_without_a_reason(monkeypatch):
    import agent_llm
    import app as A
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    cl = A.app.test_client()
    sid = cl.post("/turn", json={}).get_json()["session_id"]
    replies = [cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
               for t in ("paise nahi mile", "6 din", "700 roz", "pata nahi", "pata nahi", "nahi", "3000 mile", "haan")]
    for r in replies:
        assert r["speak_text"].strip()
        assert r["voice"]["plan"] != "none" or r["voice"]["note"]
        assert r["turn_no"] > 0


def test_browser_speaks_a_repeated_line_in_a_new_turn():
    """The silent turn in the transcript: the browser skipped a line it had already spoken. It now
    keys on the server's turn number."""
    js = open("static/app.js", encoding="utf-8").read()
    assert "const key = (reply.turn_no ?? reply.state)" in js
