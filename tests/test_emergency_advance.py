"""Emergency advance intent, weekly overtime in a month, the fallback overwrite guard, and the overtime
line on the card and /case/<ref>."""
import pytest

import agent
import app as app_module
import conversation as c
import database
import derive
import lock

EN = ["I need ₹5,000 advance from my manager for a medical emergency.", "Yes."]
HI = ["Mujhe hospital ke liye paise chahiye, advance.", "5000 rupaye.", "Haan."]
MONTH_OT = ["My problem is about my monthly income.", "I worked 5 days every week this month.", "February.",
            "₹10,000 monthly.", "₹2,000 advance, nothing else.", "Yes, and I also did overtime.",
            "3 hours overtime every week, ₹100 per hour.", "Yes."]


@pytest.fixture()
def cl(monkeypatch):
    import agent_llm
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


def actions(cl, sid):
    return cl.post("/actions", json={"session_id": sid, "actions": ["message", "complaint", "save"]}).get_json()


@pytest.mark.parametrize("lang,lines,confirm,reason,page", [
    ("en-mix", EN, "You are requesting ₹5,000 advance from your manager for a medical emergency. Is that correct?",
     "medical emergency", ("Requested Advance: ₹5,000", "Reason: medical emergency")),
    ("hi", HI, "आप मैनेजर से मेडिकल इमरजेंसी के लिए ₹5,000 एडवांस माँग रहे हैं। सही है?",
     "मेडिकल इमरजेंसी", ("माँगा गया एडवांस: ₹5,000", "कारण: मेडिकल इमरजेंसी")),
])
def test_emergency_advance_skips_days_and_rate_and_runs_all_three_actions(cl, lang, lines, confirm, reason, page):
    sid, r, said = run(cl, lang, lines)
    assert confirm in said and r["state"] == "ASK_SEND"
    assert not any(agent._asks_total_days(s) or "per day" in s or "रोज़" in s for s in said)   # no days, no rate
    assert all(not lock.violates(s, lang) for s in said)                                    # the language lock
    case = r["case_data"]
    assert case["intent"] == "emergency_advance" and case["requested_amount"] == 5000 and case["outstanding"] == 5000
    d = actions(cl, sid)
    assert all(x["ok"] for x in d["results"])
    row = database.get_case(sid)
    assert row["intent"] == "emergency_advance" and row["requested_amount"] == 5000
    assert "₹5,000" in d["message"] and reason in d["message"] and row["case_hash"][:12] in d["message"]
    assert "1800 1800 999" in d["escalation_draft"] and row["case_hash"][:16] in d["escalation_draft"]
    assert "1916" not in d["escalation_draft"] + d["message"]
    assert d["reference_id"] in cl.get("/cases").get_data(as_text=True)
    body = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    assert page[0] in body and page[1] in body


def test_a_past_advance_for_treatment_stays_a_wage_dispute():
    import emergency
    assert emergency.detect("Maine ilaaj ke liye 2000 advance liya tha") is None
    assert emergency.detect("Mujhe is mahine ka pagar nahi mila hai") is None


def test_weekly_overtime_in_february_is_12_hours_not_3(cl):
    assert derive.monthly_overtime_hours(3, 2) == (12, 4.0)
    sid, r, said = run(cl, "en-mix", MONTH_OT)
    assert any("3 hours of overtime a week × 4 weeks = about 12 hours." in s for s in said)
    case = r["case_data"]
    assert case["overtime_hours"] == 12 and case["overtime"] == 1200 and case["outstanding"] == 9200


def test_monthly_overtime_card_and_case_page_show_the_overtime_line(cl):
    sid, r, _ = run(cl, "en-mix", MONTH_OT)
    labels = [(b["label"], b["math"], b["amount"]) for b in r["case_data"]["breakdown"]]
    assert ("Overtime", "12 hrs × ₹100", "+ ₹1,200") in labels
    assert [b["label"] for b in r["case_data"]["breakdown"]] == ["Monthly wage", "Overtime", "Total earned", "Advance",
                                                                 "Received", "Outstanding"]
    d = actions(cl, sid)
    body = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    assert ("Monthly wage ₹10,000 + Overtime: 12 hrs × ₹100 = ₹1,200 = Earned ₹11,200 − Advance ₹2,000 "
            "− Received ₹0 = Outstanding ₹9,200") in body


def test_a_rules_fallback_never_wipes_known_overtime_or_wage():
    s = c.new_session()
    s["extras"], s["facts"] = {"overtime_hours": 10, "overtime_rate": 100}, {"rate": 10000}
    before = c.overwrite_snapshot(s)
    s["extras"] = {"overtime_hours": 1}
    s["facts"]["rate"] = None
    assert sorted(c.guard_overwrite(s, before, "haan")) == ["overtime_hours", "overtime_rate", "rate"]
    assert s["extras"]["overtime_hours"] == 10 and s["facts"]["rate"] == 10000
    s["extras"] = {}
    assert c.guard_overwrite(s, before, "nahi, overtime nahi tha") == [] and s["extras"] == {}
