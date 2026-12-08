"""Fix 8: the one loop, shown now. Case saved → "Simulate 24h Follow-Up (Demo)" → "he refused" is logged →
the escalation draft with India Labourline 1800-833-9020 and the case hash."""
import pytest

import agent_llm
import app as app_module
import database

A1 = ["meri pagar poori nahi mili", "kuch 5-6 mahine, hafte mein 5 din", "pata nahi", "pata nahi", "haan", "roz 700", "advance nahi mila",
      "90300 mile", "haan"]


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def saved_case(cl, lang="hi"):
    sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    for t in A1:
        cl.post("/turn", json={"session_id": sid, "text": t})
    d = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    assert d["reference_id"]
    return sid, d["reference_id"]


@pytest.mark.parametrize("lang,question,refusal", [
    ("hi", "24 घंटे बीत गए — ठेकेदार ने क्या कहा?", "Usne paise dene se mana kar diya"),
    ("en-mix", "24 hours have passed — what did the contractor say?", "He refused to pay"),
])
def test_saved_case_demo_followup_refusal_gives_the_labourline_draft(cl, lang, question, refusal):
    sid, ref = saved_case(cl, lang)
    # step 1: the demo button opens the follow-up now (no 24-hour wait, no "sent" needed)
    r = cl.post("/turn", json={"language": lang, "prior_session": sid, "demo_followup": True}).get_json()
    assert r["agent_text"] == question and r["state"] == "FOLLOWUP"
    # step 2: the contractor refused; it is logged and the draft comes back
    r = cl.post("/turn", json={"session_id": r["session_id"], "text": refusal}).get_json()
    row = database.get_case(sid)
    assert row["followup_log"][-1]["text"] == refusal and row["followup_log"][-1]["unpaid"] is True
    draft = r["followup_draft"]
    assert "1800-833-9020" in draft and row["case_hash"][:16] in draft and "1800-833-9020" in r["agent_text"]
    assert row["escalation_draft"] == draft
    assert "1800 1800 999" not in draft + r["agent_text"]


def test_without_the_demo_flag_an_unsent_case_gets_the_normal_greeting(cl):
    sid, _ = saved_case(cl)
    r = cl.post("/turn", json={"language": "hi", "prior_session": sid}).get_json()
    assert r["state"] != "FOLLOWUP"


def test_case_page_has_the_demo_button(cl):
    sid, ref = saved_case(cl, "en-mix")
    body = cl.get(f"/case/{ref}").get_data(as_text=True)
    assert "Simulate 24h Follow-Up (Demo)" in body and f'data-sid="{sid}"' in body
    assert 'href="tel:18008339020"' in body and "1800-833-9020" in body
