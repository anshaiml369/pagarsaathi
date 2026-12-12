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


import pytest  # noqa: E402

_FULL = {
    "en-mix": ["I haven't received the monthly wage", "₹10,000", "per month", "3 nov to 27 nov", "20 days",
               "no advance", "nothing received", "yes"],
    "hi": ["mahine ki pagar nahi mili", "10000", "mahine ka", "3 nov se 27 nov tak", "20 din", "advance nahi",
           "kuch nahi mila", "haan"],
}


@pytest.mark.parametrize("lang", ["en-mix", "hi"])
def test_a_rate_said_over_two_lines_and_dates_reach_the_amount_with_no_line_repeated(monkeypatch, lang):
    """Live 12 Dec: the rate in two lines was dropped and the days question looped. 10,000 ÷ 25 × 20 = 8,000."""
    monkeypatch.delenv("RULES_ONLY", raising=False)
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    _no_model(monkeypatch)
    cl = app.app.test_client()
    sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    said = []
    for t in _FULL[lang]:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
        said.append(r["agent_text"])
    assert r["case_data"]["outstanding"] == 8000, said
    assert len(said) == len(set(said)), said                       # no line said twice
    assert not any("month and year" in s.lower() or "which month" in s.lower() for s in said[3:]), said
