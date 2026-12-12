"""RULES_ONLY (on by default): every turn runs on the built-in rules, whatever keys are set."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent  # noqa: E402
import agent_llm  # noqa: E402
import agent_loop  # noqa: E402
import app  # noqa: E402

DATES = ["I haven't received the monthly wage", "₹10,000", "per month", "3 nov to 27 nov"]


def _no_model(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("a model path was called")
    monkeypatch.setattr(agent, "turn", boom)
    monkeypatch.setattr(agent_loop, "turn", boom)
    monkeypatch.setattr(agent_llm, "decide", boom)


def test_default_is_rules_even_with_a_key_and_the_loop_on(monkeypatch):
    monkeypatch.delenv("RULES_ONLY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")
    monkeypatch.setenv("AGENT_LOOP", "1")
    monkeypatch.setenv("PAGARSAATHI_AGENT", "on")
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    _no_model(monkeypatch)
    assert app.rules_only() and app.turn_path() == "rules"
    cl = app.app.test_client()
    assert cl.get("/health").get_json()["turn_path"] == "rules"
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    r = cl.post("/turn", json={"session_id": sid, "text": "6 days at ₹700 a day"}).get_json()
    assert r["text_source"] == "rules"


def test_rules_only_0_brings_the_model_paths_back(monkeypatch):
    monkeypatch.setenv("RULES_ONLY", "0")
    monkeypatch.setenv("AGENT_LOOP", "1")
    assert not app.rules_only() and app.turn_path() == "loop"


def run(cl, lines):
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    said = []
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
        said.append(r["agent_text"])
    return said, r


def test_dates_given_means_the_month_is_never_asked(monkeypatch):
    monkeypatch.delenv("RULES_ONLY", raising=False)
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    _no_model(monkeypatch)
    said, _ = run(app.app.test_client(), DATES)
    assert not any("which month" in s.lower() or "month and year" in s.lower() for s in said[3:]), said
    print(said)
