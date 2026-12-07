"""The five external cases (7 December). On the live build: "I want medical leave" got the model's words with no
section, "₹2,000 advance from the manager" got no draft, "the manager is not giving me the money" got no contacts,
and "which government websites help me fight the manager..." got the 112 emergency line ("help me" read as a cry for
help). Run here on the rules path (the escalation, legal and advance checks come before the model on every path)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402
import conversation as c  # noqa: E402
import danger  # noqa: E402

PORTAL = "https://grievances.maharashtra.gov.in/en"


@pytest.fixture
def cl():
    return app.app.test_client()


def first(cl, text, lang="en-mix"):
    sid = cl.post("/turn", json={"language": lang, "mode": "scripted"}).get_json()["session_id"]
    return cl.post("/turn", json={"session_id": sid, "text": text, "mode": "scripted"}).get_json()


def contacts_ok(p):
    assert p["helpline"]["phone"].startswith("1800-833-9020") and p["helpline"]["tel"] == "tel:18008339020"
    assert "Mumbai headquarters" in p["department"]["name_en"] and p["department"]["tel"]     # no district: the state HQ
    assert p["ngo"]["tel"] and p["ngo"]["source_url"].startswith("https://")
    assert p["complaint"] and p["portal"]["url"] == PORTAL


def test_1_medical_leave_has_its_section_and_no_wage_question(cl):
    r = first(cl, "I want medical leave")
    assert r["action"] == "legal_qa" and [x["section"] for x in r["citations"] if x["cited"]] == ["32"]
    assert "How many days" not in r["agent_text"] and "advance" not in r["agent_text"].lower()


def test_2_an_advance_from_the_manager_gets_the_request_path_and_the_draft(cl):
    r = first(cl, "I want ₹2,000 advance from the manager")
    assert r["agent_text"].startswith("All right, ₹2,000 advance from your manager.")
    assert "I need an advance of ₹2,000." in r["advance_draft"] and "How many days" not in r["agent_text"]


def test_2b_a_bare_advance_amount_still_fills_the_wage_slot(cl):
    r = first(cl, "₹2,000 advance chahiye", "hi")
    assert r["facts"] == {"advance": 2000} and not r.get("advance_draft")


def test_3_not_paying_shows_the_contacts_and_draft_with_the_first_question(cl):
    r = first(cl, "The manager is not giving me the money")
    assert r["state"] == c.ASK_DAYS and r["agent_text"] == "How many days did you work?"
    contacts_ok(r["ladder"])
    assert r["ladder"]["note"].startswith("Understood. The labour office, India Labourline and an NGO are below")


def test_3b_a_wage_story_with_numbers_gets_no_card(cl):
    r = first(cl, "Thekedar ne paise nahi diye, 6 din kaam kiya 700 roz", "hi")
    assert not r.get("ladder")


def test_4_contact_the_government_never_claims_to_send_it(cl):
    r = first(cl, "I want to contact the government")
    assert r["state"] == c.STAGE_TWO_OFFERED
    contacts_ok(r["ladder"])
    assert f"This is a complaint draft. You can send it yourself. Here is the link: {PORTAL}" in r["agent_text"]
    w = r["ladder"]["words"]
    assert w["copy_complaint"] == "Copy the complaint text" and w["copy_portal"] == "Copy the portal link"


def test_5_which_websites_lists_the_pages_and_is_not_an_emergency(cl):
    r = first(cl, "Which government websites help me fight the manager not paying me the money?")
    assert r["action"] == "escalate_stage_2" and "112" not in r["agent_text"]
    assert "https://mahakamgar.maharashtra.gov.in/Site/1690/Contact-Us" in r["agent_text"]
    assert PORTAL in r["agent_text"] and "India Labourline 1800-833-9020 (https://" in r["agent_text"]


@pytest.mark.parametrize("text", ["help me", "please help me", "help me, he fell from the roof", "bachao, help me!"])
def test_help_me_alone_is_still_danger(text):
    assert danger.detect(text)


@pytest.mark.parametrize("text", ["websites that help me fight the manager", "help me get my money back",
                                  "can you help me file a complaint", "help me calculate my wages"])
def test_help_me_with_a_task_is_not_danger(text):
    assert not danger.detect(text)


def test_hindi_copy_words_are_devanagari(cl):
    r = first(cl, "sarkari madad chahiye", "hi")
    assert r["ladder"]["words"]["copied_complaint"] == "कंप्लेंट कॉपी हो गई।"
