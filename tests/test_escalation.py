"""The live transcript of 7 December: "I want medical leave for 5 days" got "How much advance do you need?", and "I want to
contact the NGO" / "I want to contact with government" got "Which ones — message, complaint, save, or all three?" twice.
Now: conversation.detect_escalation opens Stage Two from any state (escalate.py), the third re-ask in a row is a
three-way menu, and medical leave is a law question (router.medical)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402
import conversation as c  # noqa: E402
import escalate  # noqa: E402

CASE = "I worked 6 days at 700 rupees a day. I took 1000 advance and got 3000."


@pytest.fixture
def cl():
    return app.app.test_client()


def start(cl, lang="en-mix"):
    return cl.post("/turn", json={"language": lang, "mode": "scripted"}).get_json()["session_id"]


def say(cl, sid, text):
    return cl.post("/turn", json={"session_id": sid, "text": text, "mode": "scripted"}).get_json()


def at_menu(cl, lang="en-mix"):
    sid = start(cl, lang)
    say(cl, sid, CASE)
    r = say(cl, sid, "yes")
    assert r["state"] == c.ASK_SEND
    return sid


# ---------- detect_escalation ----------

@pytest.mark.parametrize("text", [
    "I want to contact the government.", "I want to contact the NGO right now", "NGO se baat karni hai",
    "sarkari madad chahiye", "labour office jaana hai", "labour commissioner se milna hai", "union se baat karunga",
    "legal aid chahiye", "help me", "1800-833-9020 pe call karna hai", "सरकारी मदद चाहिए", "कामगार आयुक्त",
    "मला मदत हवी", "युनियन", "સરકારી મદદ જોઈએ", "યુનિયન", "ફરિયાદ કરવી છે"])
def test_escalation_words(text):
    assert c.detect_escalation(text)


@pytest.mark.parametrize("text", ["6 din kaam kiya 700 roz", "1800 rupaye mile", "haan", "teeno karo",
                                  "madad ke liye dhanyavaad", ""])
def test_not_escalation(text):
    assert not c.detect_escalation(text)


def test_word_counts_per_language():
    n = escalate.counts()
    assert n["en"] >= 14 and n["hi"] >= 20 and n["mr"] >= 6 and n["gu"] >= 5


# ---------- Stage Two from any state ----------

def test_stage_two_from_the_opening_without_a_wage(cl):
    sid = start(cl)
    r = say(cl, sid, "I want to contact the government.")
    assert r["state"] == c.STAGE_TWO_OFFERED and r["action"] == "escalate_stage_2"
    assert r["agent_text"].startswith("Understood. You want NGO or government help.")
    p = r["ladder"]
    assert p["stage"] == 2 and p["unsaved"] and p["incomplete"] and p["helpline"]["phone"].startswith("1800-833-9020")
    assert p["department"] and p["ngo"]
    assert p["note"] == "The calculation is not finished, but the contacts for a complaint are above."
    assert "not worked out yet" in p["complaint"]
    assert r["options"] == [{"id": "hisaab", "label": "Finish the calculation"}]


def test_hindi_note_and_finish_button(cl):
    sid = start(cl, "hi")
    r = say(cl, sid, "sarkari madad chahiye")
    assert r["ladder"]["note"] in ("Hisaab adhura hai, par shikayat ke liye contact upar hain.",
                                   "हिसाब अधूरा है, पर शिकायत के लिए संपर्क ऊपर हैं।")
    assert r["options"][0]["label"] == "Hisaab poora karein"


def test_stage_two_from_the_action_menu(cl):
    sid = at_menu(cl)
    r = say(cl, sid, "The manager is not giving me the emergency fund. I want to contact the NGO right now.")
    assert r["state"] == c.STAGE_TWO_OFFERED and r["ladder"]["stage"] == 2
    assert not r["ladder"].get("note")                       # the wage is worked out: no "not finished" note
    r = say(cl, sid, "I want to contact with government.")
    assert r["state"] == c.STAGE_TWO_OFFERED and "Which ones" not in r["agent_text"]


def test_stage_two_from_done(cl):
    sid = start(cl, "hi")
    say(cl, sid, "6 din kaam kiya 700 roz, advance nahi liya, 4200 mil gaye")
    assert say(cl, sid, "haan")["state"] == c.DONE                # nothing owed: the case is saved and the talk is done
    r = say(cl, sid, "sarkari madad chahiye")
    assert r["state"] == c.STAGE_TWO_OFFERED and r["ladder"]["reference_id"].startswith("PS-") and r["ladder"]["pdf"]


def test_stage_two_after_the_actions_were_done(cl):
    sid = at_menu(cl, "hi")
    cl.post("/actions", json={"session_id": sid, "actions": ["save", "message"]})
    r = say(cl, sid, "NGO se baat karni hai")
    assert r["state"] == c.STAGE_TWO_OFFERED and r["ladder"]["reference_id"].startswith("PS-")


def test_stage_two_mid_flow_then_back_to_the_first_missing_number(cl):
    sid = start(cl, "hi")
    say(cl, sid, "6 din kaam kiya")
    r = say(cl, sid, "government se baat karni hai")
    assert r["state"] == c.STAGE_TWO_OFFERED and r["ladder"]["incomplete"]
    r = say(cl, sid, "Hisaab poora karein")
    assert r["state"] == c.ASK_RATE and r["facts"] == {"days": 6}


def test_stage_two_from_the_edit_panel(cl):
    sid = start(cl)
    say(cl, sid, CASE)
    assert say(cl, sid, "no")["edit_open"]
    r = say(cl, sid, "I want to contact the labour office")
    assert r["state"] == c.STAGE_TWO_OFFERED


def test_complaint_word_in_the_menu_is_still_the_complaint_action(cl):
    sid = at_menu(cl, "hi")
    assert say(cl, sid, "shikayat ka draft banao")["actions_checked"] == ["complaint"]


def test_questions_about_the_government_keep_their_answers(cl):
    sid = start(cl)
    assert say(cl, sid, "Are you a government app?")["state"] != c.STAGE_TWO_OFFERED


def test_danger_comes_first(cl):
    sid = start(cl, "hi")
    r = say(cl, sid, "thekedar mujhe maar raha hai, thana jaana hai")
    assert r["action"] == "danger"


# ---------- the two-strike rule ----------

def test_third_reask_is_the_menu_and_its_buttons_work(cl):
    sid = at_menu(cl)
    r1, r2, r3 = (say(cl, sid, "blue sky") for _ in range(3))
    assert r1["state"] == r2["state"] == c.ASK_SEND and "Which ones" in r1["agent_text"]
    assert r3["action"] == "path_menu" and r3["agent_text"].startswith("It seems you want something else.")
    assert [o["id"] for o in r3["options"]] == ["hisaab", "shikayat", "ngo"]
    assert say(cl, sid, "NGO/government help")["state"] == c.STAGE_TWO_OFFERED


@pytest.mark.parametrize("pick,state", [("Complaint", c.STAGE_TWO_OFFERED), ("Wage calculation", c.ASK_SEND)])
def test_menu_by_voice(cl, pick, state):
    sid = at_menu(cl)
    for _ in range(3):
        r = say(cl, sid, "blue sky")
    assert r["action"] == "path_menu"
    assert say(cl, sid, pick)["state"] == state


def test_the_count_resets_when_the_state_changes(cl):
    sid = start(cl)
    say(cl, sid, CASE)                                        # CONFIRM
    say(cl, sid, "blue sky")
    say(cl, sid, "blue sky")
    r = say(cl, sid, "yes")                                   # moves to the action menu
    assert r["state"] == c.ASK_SEND
    assert say(cl, sid, "blue sky")["action"] != "path_menu"


# ---------- medical leave ----------

def test_medical_leave_is_a_law_question_then_the_advance_goes_to_the_wage_flow(cl):
    sid = start(cl, "en-mix")
    r = say(cl, sid, "Actually, I want a medical leave for 5 days.")
    assert r["action"] == "legal_qa" and "advance" not in r["agent_text"].lower().split("?")[-1]
    assert [x["section"] for x in r["citations"] if x["cited"]] == ["32"]
    assert r["agent_text"].rstrip().endswith("Shall we work out your money?")
    r = say(cl, sid, "I need ₹2,000 advance")
    assert r["state"] == c.ASK_DAYS and r["facts"] == {"advance": 2000}
    assert "Asked about medical leave" in r["context_notes"]


def test_hindi_medical_leave_ends_with_the_hisaab_line(cl):
    sid = start(cl, "hi")
    r = say(cl, sid, "medical leave for 5 days")
    assert r["action"] == "legal_qa" and r["agent_text"].rstrip().endswith(("पैसों का हिसाब करें?", "Paise ka hisaab karein?"))
    r = say(cl, sid, "₹2,000 advance chahiye")
    assert r["state"] == c.ASK_DAYS and r["facts"] == {"advance": 2000}


def test_an_emergency_advance_request_is_unchanged(cl):
    sid = start(cl, "hi")
    r = say(cl, sid, "beti hospital mein hai, 5000 advance chahiye")
    assert r["action"] != "legal_qa"
