"""FIX C: the case hash is in the message and the complaint draft whether or not the case is saved,
and the draft follows templates/complaint.md line by line."""
import re

import pytest

import agent_llm
import database
import bill_dates
import drafts
from scripts.live_e2e import CASES


@pytest.fixture()
def cl(monkeypatch):
    import app as A
    monkeypatch.setattr(A, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    return A.app.test_client()


def result_card(cl, lang="en-mix", lines=CASES["en"]["lines"]):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid = r["session_id"]
    for text in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    assert r["state"] == "ASK_SEND"
    return sid, r


def act(cl, sid, actions):
    return cl.post("/actions", json={"session_id": sid, "actions": actions}).get_json()


def test_i_message_and_complaint_without_save_carry_the_hash_and_the_unsaved_line(cl):
    sid, card = result_card(cl)
    d = act(cl, sid, ["message", "complaint"])
    h = d["case_hash_used"]
    assert re.fullmatch(r"[0-9a-f]{64}", h) and database.get_case(sid) is None
    assert f"Case hash: {h[:16]}" in d["escalation_draft"].split("\n")
    assert d["escalation_draft"].split("\n")[-1] == \
        f"(Unsaved draft. Case hash: {h[:12]}… Save the case to keep this record.)"
    assert d["message"].endswith(f"Case ID (sha256): {h[:12]}") and h[:12] in card["message_draft"]
    # saving later keeps the same hash: the record the draft named is the one stored
    assert act(cl, sid, ["save"])["case_hash"] == h == database.get_case(sid)["case_hash"]


def test_ii_all_three_the_draft_hash_equals_the_saved_hash(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["save", "message", "complaint"])
    row = database.get_case(sid)
    assert row["case_hash"] == d["case_hash"] == d["case_hash_used"]
    assert f"Case hash: {row['case_hash'][:16]}" in d["escalation_draft"].split("\n")
    assert row["case_hash"][:12] in d["message"] and "Unsaved draft" not in d["escalation_draft"]
    assert row["escalation_draft"] == d["escalation_draft"]


@pytest.mark.parametrize("lang,key", [("en-mix", "en"), ("hi", "mirror-hindi"), ("mr", "mr"), ("gu", "gu")])
def test_iii_the_draft_matches_the_template_line_by_line(cl, lang, key):
    sid, _ = result_card(cl, lang, CASES[key]["lines"])
    d = act(cl, sid, ["save", "complaint"])
    template = drafts.load_template()[lang]["lines"]
    lines = d["escalation_draft"].split("\n")
    # 8 December 2026: the work period (bill_dates.py) follows the Period line; here no date was given, so one line
    assert lines.pop(4) == bill_dates.period_line({}, bill_dates.key_for(lang))
    # saved first: the case number sits under the case hash
    assert lines.pop(6) == drafts.REF_LINE[lang].format(x=d["reference_id"])
    assert len(template) == 7 and len(lines) == 7
    for want, got in zip(template, lines):
        pattern = re.escape(want)
        for field in re.findall(r"\{(\w+)\}", want):
            pattern = pattern.replace(re.escape("{%s}" % field), r"(.+)")
        got = got.replace("\xa0", "")       # textsep.py: "9020 ." on screen; the template's words are unchanged
        assert re.fullmatch(pattern, got), (want, got)


def test_english_draft_text(cl):
    sid, _ = result_card(cl)
    d = act(cl, sid, ["save", "complaint"])
    h = database.get_case(sid)["case_hash"]
    assert d["escalation_draft"].replace("\xa0", "").split("\n") == [
        "Complaint — wage dispute (draft)",
        "Worker statement: I worked 130 days and ₹700 of my wages is still unpaid.",
        "Employer / contractor: not stated",
        "Period: 130 working days, this period",
        "Work period: the worker did not give exact dates",
        "Amount outstanding: ₹700 (earned ₹91,000, received ₹90,300)",
        f"Case hash: {h[:16]}",
        f"Case number: {d['reference_id']}",
        "Prepared with PagarSaathi. Labour helpline: India Labourline 1800-833-9020.",
    ]
