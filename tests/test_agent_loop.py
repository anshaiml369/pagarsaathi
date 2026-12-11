"""The tool-using loop (agent_loop.py, AGENT_LOOP=1) with a scripted model: the tools, the 20-step cap, the page
reply. This checks the loop and its tools, not the model's choices (those are checked with the real model)."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent_loop  # noqa: E402
import app  # noqa: E402


def T(name, **a):
    T.n = getattr(T, "n", 0) + 1
    return ({"role": "assistant", "content": None, "tool_calls": [{"id": f"c{T.n}", "type": "function",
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
        out = [cl.post("/turn", json={"session_id": sid, "text": t}).get_json() for t in lines]
        assert not q, "the script was not used up"
        return sid, out
    return go


DAILY = [T("save_fact", key="days", value=6), T("save_fact", key="rate", value=700),
         T("save_fact", key="rate_unit", value="daily"), T("save_fact", key="advance", value=0),
         T("save_fact", key="payments", value=0), T("calculate")]


def test_the_loop_is_off_unless_the_flag_is_set(monkeypatch):
    monkeypatch.delenv("AGENT_LOOP", raising=False)
    assert not agent_loop.enabled()


def test_monthly_case_with_a_month_and_days(run):
    _, out = run(["₹10,000 a month, October 2026, 20 days, ₹2,000 advance, nothing else"], [
        T("save_fact", key="rate", value=10000), T("save_fact", key="rate_unit", value="monthly"),
        T("save_fact", key="work_month", value="2026-10"), T("save_fact", key="days", value=20),
        T("save_fact", key="advance", value=2000), T("save_fact", key="payments", value=0), T("calculate"),
        T("ask", question="Shall I make a WhatsApp message?")])
    r = out[0]
    assert r["action"] == "ask" and r["text_source"] == "loop" and r["loop"]["tools"][-2:] == ["calculate", "ask"]
    assert r["case_data"]["expected"] == 9091 and r["case_data"]["outstanding"] == 7091   # 10,000 ÷ 22 × 20
    assert r["facts"]["work_month"] == "2026-10"
    import agent_loop as al, conversation as c
    sess = c.new_session()
    sess["language"] = "en-mix"
    sess["loop"] = {"facts": {"days": 6, "rate": 700, "rate_unit": "daily", "advance": 0, "payments": 0}, "said": []}
    out = al.calculate(sess)                                   # what the model reads back: the numbers and the sum
    assert out["ok"] and out["outstanding"] == 4200 and "₹4,200" in out["arithmetic"] and "complete" in out["next"]


def test_calculate_refuses_and_names_what_is_missing():
    s = {"loop": {"facts": {"rate": 700, "rate_unit": "daily"}}}
    out = agent_loop.calculate(s)
    assert out["ok"] is False and out["missing"] == ["days", "advance", "payments"] and "save it with save_fact" in out["next"]
    s["loop"]["facts"] = {"rate": 5000, "rate_unit": "weekly", "days": 4, "advance": 0, "payments": 0}
    assert agent_loop.calculate(s)["missing"] == ["days_per_week"]


def test_whatsapp_and_save_need_a_calculation_then_work(run):
    sid, out = run(["I want a WhatsApp message", "6 days, ₹700 a day, no advance, nothing received", "save it too"], [
        T("send_whatsapp"), T("ask", question="How many days did you work, and at what rate?"),
        *DAILY, T("send_whatsapp"), T("ask", question="Here is your message. Anything else?"),
        T("save_case"), T("done", message="Saved your case.")])
    assert "whatsapp_url" not in out[0] or not out[0]["whatsapp_url"]
    assert out[1]["whatsapp_url"].startswith("https://wa.me/?text=") and out[1]["case_data"]["outstanding"] == 4200
    assert out[2]["done"] and out[2]["reference_id"].startswith("PS-")
    import database
    assert database.get_case(sid)["outstanding"] == 4200


def test_search_law_returns_contacts_with_the_helpline(run):
    _, out = run(["I want to contact the government"], [
        T("search_law", query="labour office complaint unpaid wages", want="contacts"), T("ask", question="Shall I write a complaint?")])
    contacts = out[0]["loop"]["contacts"]
    assert [c["kind"] for c in contacts] == ["department", "helpline", "ngo"] and all(c.get("source_url") for c in contacts)
    assert any("1800-833-9020" in str(c.get("phone")) for c in contacts) and out[0]["state"] != "STAGE_TWO_OFFERED"


def test_the_cap_ends_a_turn_that_never_asks(run):
    _, out = run(["hello"], [T("search_law", query="x")] * agent_loop.MAX_STEPS)
    assert out[0]["action"] == "cap"


def test_a_bad_fact_goes_back_to_the_model():
    s = {"loop": {"facts": {}}}
    assert agent_loop.save_fact(s, "rate", "seven hundred")["ok"] is False
    assert agent_loop.save_fact(s, "rate_unit", "per day")["ok"] is False
    assert agent_loop.save_fact(s, "rate_unit", "day") == {"ok": True, "facts": {"rate_unit": "daily"}}


def test_danger_still_goes_to_python(run, monkeypatch):
    monkeypatch.setattr(agent_loop, "_post", lambda m, d: pytest.fail("the model was called"))
    cl = app.app.test_client()
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    r = cl.post("/turn", json={"session_id": sid, "text": "the contractor beat me, I am bleeding"}).get_json()
    assert r["text_source"] != "loop"
