"""Fix 5: with Sarvam failing (402, timeout, no key) the conversation completes without an error: every
reply has no audio URL, so the page speaks it with the browser voice in the session language. The per-case
cost estimate counts LLM tokens and new Sarvam characters."""
import httpx
import pytest

import agent_llm
import app as app_module
import cost
import sarvam_tts

A1 = ["meri pagar poori nahi mili", "kuch 5-6 mahine, hafte mein 5 din", "pata nahi", "pata nahi", "haan", "roz 700", "advance nahi mila",
      "90300 mile", "haan"]


def _fail_402(text, key, lang):
    req = httpx.Request("POST", sarvam_tts.TTS_URL)
    raise httpx.HTTPStatusError("No credits available", request=req, response=httpx.Response(402, request=req))


@pytest.mark.parametrize("failure", ["402", "timeout", "no key"])
def test_sarvam_failure_falls_back_to_the_browser_voice_without_an_error(monkeypatch, failure):
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    if failure == "no key":
        monkeypatch.setattr(app_module, "env_key", lambda name: None)
    else:
        monkeypatch.setattr(app_module, "env_key", lambda name: "test-key" if name == "SARVAM_API_KEY" else None)
        if failure == "402":
            monkeypatch.setattr(sarvam_tts, "_request", _fail_402)
        else:
            monkeypatch.setattr(sarvam_tts, "TTS_DEADLINE_S", 0.01)
            monkeypatch.setattr(sarvam_tts, "_request", lambda *a: __import__("time").sleep(0.2) or b"")
    monkeypatch.setattr(sarvam_tts, "audio_name", lambda text, lang="hi": f"never-cached-{failure}-{hash(text)}.mp3")
    cl = app_module.app.test_client()
    r = cl.post("/turn", json={"language": "hi"}).get_json()
    sid = r["session_id"]
    for t in A1:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
        assert "error" not in r and r["agent_audio_url"] is None            # the browser speaks this line
        assert r["speak_text"] and r["voice_lang"] == "hi"                   # in the session language (hi-IN)
    assert r["state"] == "ASK_SEND" and r["case_data"]["outstanding"] == 700
    assert r["cost_estimate"]["tts_chars"] == 0                              # a failed clip costs nothing


def test_cost_estimate_in_rupees():
    s = {}
    cost.add_llm(s, 1000, 500)
    cost.add_tts(s, 1000)
    e = cost.estimate(s)
    assert e["llm_inr"] == round((1000 * 2 + 500 * 8) / 1e6 * cost.USD_INR_DEFAULT, 2) == 0.51
    assert e["tts_inr"] == 2.0 and e["total_inr"] == 2.51
