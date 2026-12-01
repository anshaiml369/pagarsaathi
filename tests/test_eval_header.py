"""Round 3, Phase 3: evaluation requests (X-PagarSaathi-Eval: <EVAL_TOKEN>) never call Sarvam, so a regression
run spends no voice credits. A wrong or missing token changes nothing."""
import pytest

import agent_llm
import app as app_module
import sarvam_tts


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setenv("EVAL_TOKEN", "test-eval-token")
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "env_key", lambda name: "sarvam-test" if name == "SARVAM_API_KEY" else None)
    calls = []
    monkeypatch.setattr(sarvam_tts, "synthesize", lambda *a, **k: calls.append(a) or "clip.mp3")
    client = app_module.app.test_client()
    client.calls = calls
    return client


def turns(cl, headers):
    r = cl.post("/turn", json={"language": "hi"}, headers=headers).get_json()
    sid, out = r["session_id"], [r]
    for t in ["6 din kaam kiya", "roz 700", "advance nahi", "kuch nahi mila"]:
        out.append(cl.post("/turn", json={"session_id": sid, "text": t}, headers=headers).get_json())
    return out


def test_with_the_eval_header_no_voice_is_made(cl):
    out = turns(cl, {"X-PagarSaathi-Eval": "test-eval-token"})
    assert all(r.get("agent_audio_url") is None for r in out) and cl.calls == []
    assert out[-1]["cost_estimate"]["tts_chars"] == 0


@pytest.mark.parametrize("headers", [{}, {"X-PagarSaathi-Eval": "wrong"}])
def test_without_the_right_token_the_voice_is_made(cl, headers):
    out = turns(cl, headers)
    assert any(r.get("agent_audio_url") for r in out) and cl.calls
