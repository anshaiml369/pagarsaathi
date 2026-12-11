"""FIX 2: message, complaint draft and save are independent; each runs on its own and reports its status."""
import re

import pytest

import app as app_module
import database

A1 = ["meri pagar poori nahi mili", "kuch 5-6 mahine, hafte mein 5 din", "pata nahi", "pata nahi", "haan", "roz 700", "advance nahi mila",
      "90300 mile", "haan"]
REF = re.compile(r"^PS-20\d\d-\d{4}$")


@pytest.fixture()
def cl(monkeypatch):
    import agent_llm
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def result_card(cl):
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    for text in A1:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    assert r["state"] == "ASK_SEND" and r["case_data"]["outstanding"] == 700
    assert "बाकी: ₹700" in r["message_draft"] and database.get_case(sid) is None    # Hindi is held in Devanagari
    return sid, r


def act(cl, sid, actions, **kw):
    return cl.post("/actions", json={"session_id": sid, "actions": actions, **kw}).get_json()


def test_all_three_together(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["message", "complaint", "save"])
    assert [r["action"] for r in d["results"]] == ["save", "complaint", "message"]     # save runs first
    assert all(r["ok"] for r in d["results"])
    assert REF.match(d["reference_id"]) and d["results"][0]["status"] == f"केस सेव हो गया: {d['reference_id']}"
    assert d["whatsapp_url"].startswith("https://wa.me/?text=") and "%E2%82%B9700" in d["whatsapp_url"]
    row = database.get_case(sid)
    assert row["case_hash"][:16] in d["escalation_draft"] and row["case_hash"][:12] in d["message"]
    assert row["actions_taken"] == ["save", "complaint", "message"]
    assert row["sent_at"] is None and "sent_at" not in d or d["sent_at"] is None    # not "sent" until the tab opens
    at = cl.post("/mark-sent", json={"session_id": sid}).get_json()["sent_at"]     # the page calls this once it opened
    assert at and database.get_case(sid)["sent_at"] == at
    assert "1800-833-9020" in d["results"][1]["status"]  # complaint now runs after save, before message


def test_save_only_is_visible_in_cases_and_its_page(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["save"])
    ref = d["reference_id"]
    assert [r["action"] for r in d["results"]] == ["save"] and d["cases_url"] == "/cases"
    page = cl.get("/cases").get_data(as_text=True)
    assert ref in page and f'href="/case/{ref}"' in page and "₹700" in page and "सेव हुआ" in page
    one = cl.get(f"/case/{ref}")
    body = one.get_data(as_text=True)
    assert one.status_code == 200 and "₹91,000" in body and "₹700" in body
    assert "roz 700" in body                                       # the transcript
    assert "https://wa.me/?text=" in body and "शिकायत का मसौदा" in body and "केस सेव हो चुका है" in body
    assert 'href="tel:18008339020"' in body and "इंडिया लेबरलाइन (टोल-फ़्री)" in body


def test_message_and_complaint_without_save_write_no_row(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["message", "complaint"])
    assert [r["ok"] for r in d["results"]] == [True, True]
    assert d["whatsapp_url"] and d["escalation_draft"] and d["reference_id"] is None
    assert database.get_case(sid) is None and "PS-" not in cl.get("/cases").get_data(as_text=True)


def test_a_failed_action_does_not_block_the_others(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["save", "complaint", "message"], message="   ")     # a message that cannot become a link
    ok = {r["action"]: r for r in d["results"]}
    assert ok["save"]["ok"] and ok["complaint"]["ok"] and not ok["message"]["ok"]
    assert ok["message"]["status"] == "व्हाट्सऐप मैसेज नहीं हुआ: मैसेज खाली है, इसलिए WhatsApp लिंक नहीं बना"
    assert "whatsapp_url" not in d and database.get_case(sid)["actions_taken"] == ["save", "complaint"]
    too_long = act(cl, sid, ["message"], message="x" * 2000)
    assert "बहुत लंबा" in too_long["results"][0]["status"]


def test_cases_are_scoped_to_the_browser(cl):
    sid, _ = result_card(cl)
    ref = act(cl, sid, ["save"])["reference_id"]
    other = app_module.app.test_client()                            # another browser: no owner cookie
    assert ref not in other.get("/cases").get_data(as_text=True)
    assert other.get(f"/case/{ref}").status_code == 404
    assert other.post("/actions", json={"session_id": sid, "actions": ["save"]}).status_code == 404


def test_voice_ticks_boxes_python_decides(cl):
    sid, _ = result_card(cl)
    for text, want in [("teeno karo", ["save", "complaint", "message"]), ("message aur save", ["save", "message"]),
                       ("sirf save", ["save"]), ("sab chahiye", ["save", "complaint", "message"])]:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        assert r["actions_checked"] == want and r["state"] == "ASK_SEND"
    assert database.get_case(sid) is None                          # words tick boxes; only Do it acts


# ---------- BUG 4: the actions are ticked from the spoken intent, never offered as a menu ----------

@pytest.mark.parametrize("said,want", [("Do three of them", ["save", "complaint", "message"]),
                                       ("all three", ["save", "complaint", "message"]),
                                       ("all of them", ["save", "complaint", "message"]),
                                       ("everything", ["save", "complaint", "message"]),
                                       ("save and message", ["save", "message"]),
                                       ("message and complaint", ["complaint", "message"]),
                                       ("Message and save", ["save", "message"]),
                                       ("just save", ["save"]), ("Only save", ["save"])])
def test_english_action_intents(said, want):
    import conversation
    assert conversation.parse_actions(said) == want


def english_result(cl):
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    for text in ["I worked 5-6 months, 5 days a week.", "I don't know the dates.", "I don't know.", "700 per day.", "No advance.", "90,300 received.", "Yes."]:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    assert r["state"] == "ASK_SEND"
    return sid


@pytest.mark.parametrize("said,ticked,line", [
    ("Do three of them", ["save", "complaint", "message"], "Ticked: message, complaint, save. Press Do it."),
    ("Message and save", ["save", "message"], "Ticked: message, save. Press Do it."),
    ("Only save", ["save"], "Ticked: save. Press Do it."),
    ("None", [], "All right, nothing ticked. You can tick a box yourself."),
    ("Hmm, what do you think?", None, "Which ones — message, complaint, save, or all three?")])
def test_spoken_choice_ticks_boxes_without_a_menu(cl, monkeypatch, said, ticked, line):
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    monkeypatch.setattr(app_module, "E2E_CODES", {"hi", "mr", "gu", "en-mix"})
    sid = english_result(cl)
    r = cl.post("/turn", json={"session_id": sid, "text": said}).get_json()
    assert r["agent_text"] == line and r["actions_checked"] == ticked
    if ticked is not None:
        assert "Which" not in r["agent_text"] and "?" not in r["agent_text"]



def test_save_first_puts_the_case_number_on_the_complaint_and_the_message(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["message", "complaint", "save"])
    ref = d["reference_id"]
    assert f"केस नंबर: {ref}" in d["message"] and f"केस नंबर: {ref}" in d["escalation_draft"]
    assert d["case_hash_used"][:12] in d["message"] and "सेव कीजिए" not in d["escalation_draft"]


def test_an_unsaved_draft_has_no_case_number(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["complaint", "message"])
    assert "PS-" not in d["escalation_draft"] and "PS-" not in d["message"] and "सेव कीजिए" in d["escalation_draft"]
