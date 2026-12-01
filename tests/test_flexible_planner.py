"""The flexible planner: an advance request (next month's salary, a medical emergency) never asks for past
days or a daily rate; a general employment question gets a short answer, not the wage form; weekly overtime
in a month is per week × weeks, shown on the card and /case/<ref>. Language held throughout."""
import pytest

import agent
import agent_llm
import app as app_module
import database
import lock

MONTH_OT = ["My problem is about my monthly income.", "I worked 5 days every week this month.", "February.",
            "₹10,000 monthly.", "₹2,000 advance, nothing else.", "Yes, and I also did overtime.",
            "3 hours overtime every week, ₹100 per hour.", "Yes."]


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def run(cl, lang, lines):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, said = r["session_id"], []
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
        said.append(r["agent_text"])
    return sid, r, said


def asks_days_or_rate(line):
    return bool(agent._asks_total_days(line)) or any(w in line.lower() for w in ("per day", "a day", "daily"))


def check_actions(cl, sid, amount, reason):
    d = cl.post("/actions", json={"session_id": sid, "actions": ["message", "complaint", "save"]}).get_json()
    assert all(x["ok"] for x in d["results"])
    row = database.get_case(sid)
    assert row["intent"] == "advance_request" and row["requested_amount"] == amount
    assert amount_text(amount) in d["message"] and reason in d["message"] and row["case_hash"][:12] in d["message"]
    assert "1800-833-9020" in d["escalation_draft"] and row["case_hash"][:16] in d["escalation_draft"]
    assert d["reference_id"] in cl.get("/cases").get_data(as_text=True)
    return d


def amount_text(n):
    return f"₹{n:,}"


def test_next_month_salary_advance(cl):
    sid, r, said = run(cl, "en-mix", ["I want ₹8,000 advance for next month's salary", "Yes."])
    assert "You are requesting ₹8,000 advance from your manager for next month's salary. Is that correct?" in said
    assert not any(asks_days_or_rate(s) for s in said) and all(not lock.violates(s, "en-mix") for s in said)
    assert r["state"] == "ASK_SEND" and r["case_data"]["requested_amount"] == 8000
    assert r["case_data"]["request_reason"] == "next_month"
    d = check_actions(cl, sid, 8000, "next month's salary")
    body = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    assert "Requested Advance: ₹8,000" in body and "Reason: next month salary advance" in body


@pytest.mark.parametrize("lang,lines,confirm,reason", [
    ("en-mix", ["I need ₹5,000 urgently for hospital expenses", "Yes."],
     "You are requesting ₹5,000 advance from your manager for a medical emergency. Is that correct?",
     "a medical emergency"),
    ("hi", ["Mujhe hospital ke kharche ke liye turant 5000 rupaye chahiye", "Haan."],
     "आप मैनेजर से मेडिकल इमरजेंसी के लिए ₹5,000 एडवांस माँग रहे हैं। सही है?", "मेडिकल इमरजेंसी"),
])
def test_medical_emergency_advance_never_asks_worked_days(cl, lang, lines, confirm, reason):
    sid, r, said = run(cl, lang, lines)
    assert confirm in said and r["state"] == "ASK_SEND"
    assert not any(asks_days_or_rate(s) or "कितने दिन" in s for s in said)
    assert all(not lock.violates(s, lang) for s in said)
    check_actions(cl, sid, 5000, reason)


def test_weekly_overtime_in_a_month_is_12_hours_on_card_and_case_page(cl):
    sid, r, said = run(cl, "en-mix", MONTH_OT)
    assert any("3 hours of overtime a week × 4 weeks = about 12 hours." in s for s in said)
    case = r["case_data"]
    assert case["overtime_hours"] == 12 and case["outstanding"] == 9200
    assert ("Overtime", "12 hrs × ₹100", "+ ₹1,200") in [(b["label"], b["math"], b["amount"]) for b in case["breakdown"]]
    d = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    body = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    assert "+ Overtime: 12 hrs × ₹100 = ₹1,200" in body and "Outstanding ₹9,200" in body


@pytest.mark.parametrize("lang,question,expect", [
    ("en-mix", "Can my employer cut my pay for coming late?", "only for reasons the law allows"),
    ("en-mix", "What is the minimum wage?", "fixed by each state"),
    ("hi", "Kya maalik der se aane par paise kaat sakta hai?", "क़ानून में दी गई वजह"),
])
def test_out_of_box_question_gets_a_helpful_non_looping_answer(cl, lang, question, expect):
    sid, r, said = run(cl, lang, [question])
    assert expect in said[0] and "1800-833-9020" in said[0] and all(not lock.violates(s, lang) for s in said)
    assert not agent._asks_total_days(said[0])                          # not trapped in the wage form
    _, r2, said2 = None, *run_more(cl, sid, ["I worked 6 days, 700 per day."])
    assert said2[0] != said[0] and r2["facts"].get("days") == 6           # the sum still works afterwards


def run_more(cl, sid, lines):
    said = []
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
        said.append(r["agent_text"])
    return r, said
