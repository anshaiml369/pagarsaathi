"""The fixed answers come before any LLM call: arithmetic, "are you government", the minimum wage and an off-topic line
are answered by Python in milliseconds, with the agentic layer and the agent on (live, before: 3-5 s through the
model's frame read). A wage line still goes to the agentic layer."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent_llm  # noqa: E402
import agentic  # noqa: E402
import app  # noqa: E402

CALLS = []


@pytest.fixture
def cl(monkeypatch):
    monkeypatch.setenv("PAGARSAATHI_AGENTIC", "on")
    monkeypatch.setattr(agent_llm, "enabled", lambda: True)
    monkeypatch.setattr(agent_llm, "decide", lambda *a, **k: None)
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    CALLS.clear()

    def model(frame, transcript, message, language):      # a slow model: a fixed answer must never reach it
        CALLS.append(message)
        time.sleep(0.3)
        return {"action": "ask_slot", "agent_text": "x"}
    monkeypatch.setattr(agentic, "_ask_model", model)
    return app.app.test_client()


@pytest.mark.parametrize("text,action", [("2+2", "offtopic_arithmetic"), ("kya aap sarkari ho", "offer_escalation"),
                                         ("minimum wage kya hai", "legal_qa"), ("aaj mausam kaisa hai", "offtopic_refuse")])
def test_a_fixed_answer_never_calls_the_model(cl, text, action):
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    cl.post("/turn", json={"session_id": sid, "text": text})            # warm-up: a server already running, not timed
    CALLS.clear()
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    t0 = time.perf_counter()
    r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    ms = (time.perf_counter() - t0) * 1000
    assert CALLS == [] and r["text_source"] == "rules" and r["action"] == action
    assert ms < 200, ms


@pytest.mark.parametrize("text", ["mujhe 3 din ka paisa nahi mila", "The manager is not giving me leave even though I am sick"])
def test_a_wage_line_or_a_law_question_still_goes_to_the_agentic_layer(cl, text):
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    cl.post("/turn", json={"session_id": sid, "text": text})
    assert CALLS == [text]
