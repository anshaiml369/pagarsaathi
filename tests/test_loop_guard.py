"""The repeat guard on the tool loop (loop_guard.py): a repeated line is replaced in Python, never shown twice."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent_loop  # noqa: E402
import app  # noqa: E402
import loop_guard  # noqa: E402


def T(name, **a):
    T.n = getattr(T, "n", 0) + 1
    return ({"role": "assistant", "content": None, "tool_calls": [{"id": f"g{T.n}", "type": "function",
             "function": {"name": name, "arguments": json.dumps(a, ensure_ascii=False)}}]}, {})


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("AGENT_LOOP", "1")
    monkeypatch.setattr(app, "is_eval_request", lambda: True)

    def go(lines, script, lang="en-mix"):
        q = list(script)
        monkeypatch.setattr(agent_loop, "_post", lambda m, d: q.pop(0))
        cl = app.app.test_client()
        sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
        return [cl.post("/turn", json={"session_id": sid, "text": t}).get_json() for t in lines]
    return go


ASK = "Please tell me how much you were paid per day so I can work it out."
FACTS = [T("save_fact", facts={"days": 6, "rate": 700, "rate_unit": "daily", "advance": 0, "payments": 0})]


def test_repeat_detector():
    assert loop_guard.is_repeat(ASK, ["x", ASK + "."])
    assert not loop_guard.is_repeat(ASK, ["How many days did you work?"])


def test_a_repeated_question_after_a_fact_runs_calculate_and_names_whats_missing(run):
    out = run(["no money received", "no money received"],
              [T("ask", question=ASK), T("ask", question=ASK)])
    assert out[0]["agent_text"] == ASK
    line = out[1]["agent_text"]
    assert line != ASK and "I need" in line and "wage rate" in line   # never claims it is done


def test_a_repeat_after_a_fact_with_all_facts_gives_the_number(run):
    out = run(["6 din roz 700", "advance nahi, kuch nahi mila"],
              FACTS + [T("ask", question=ASK), T("ask", question=ASK)])
    assert "work out the amount" in out[1]["agent_text"] and "outstanding ₹4,200" in out[1]["agent_text"]


def test_whatsapp_three_times_runs_the_action_then_the_menu(run):
    say = "I can make a WhatsApp message for you once the numbers are ready."
    out = run(["6 din roz 700, advance nahi, kuch nahi mila"] + ["I want to send a WhatsApp message"] * 3,
              FACTS + [T("calculate"), T("ask", question="₹4,200 is owed. Shall I make a WhatsApp message?"),
                       T("send_whatsapp"), T("ask", question=say), T("ask", question=say), T("ask", question=say)])
    assert out[1]["actions_checked"] == ["message"] and out[1]["whatsapp_url"].startswith("https://wa.me/")
    assert "Understood" in out[2]["agent_text"] and out[2]["actions_checked"] == ["message"]
    assert "Tell me" in out[3]["agent_text"] and len(out[3]["options"]) == 3
    texts = [o["agent_text"] for o in out]
    assert len(texts) == len(set(texts))


def test_a_repeat_on_a_government_request_gives_contacts(run):
    say = "I can help you with that."
    out = run(["hello", "I want to contact the government"],
              [T("ask", question=say), T("ask", question=say)])
    assert "1800-833-9020" in out[1]["agent_text"] and "Understood" in out[1]["agent_text"]


def test_a_repeat_with_nothing_to_act_on_is_the_menu(run):
    say = "Could you tell me more about your problem?"
    out = run(["tell me", "okay then"], [T("ask", question=say), T("ask", question=say)])
    assert "Tell me" in out[1]["agent_text"] and len(out[1]["options"]) == 3


def test_hindi_recovery_is_devanagari(run):
    out = run(["नमस्ते", "6 दिन"], [T("ask", question=ASK), T("ask", question=ASK)], lang="hi")
    assert "हिसाब के लिए मुझे" in out[1]["agent_text"]
