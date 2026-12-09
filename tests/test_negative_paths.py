"""Twenty conversations where the worker does something that must not break the flow. All on the rules path (no model)."""
import pathlib
import re

import pytest

import agent_llm
import app as A
import database

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ("6 din kaam kiya", "roz 700", "advance nahi", "3000 mile")


@pytest.fixture()
def talk(monkeypatch):
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "env_key", lambda name: None)
    cl = A.app.test_client()

    def run(lang, *lines):
        sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
        out = []
        for line in lines:
            r = cl.post("/turn", json={"session_id": sid, "text": line})
            assert r.status_code == 200
            out.append(r.get_json())
        return out
    run.client = cl
    return run


def owed(r):
    return r["case_data"]["outstanding"]


def test_01_no_at_the_read_back_opens_the_edit_panel(talk):
    r = talk("hi", *BASE, "nahi")[-1]
    assert r["state"] == "CONFIRM" and r["edit_open"] and r["case_data"] is None


def test_02_a_contradiction_is_asked_about_never_overwritten(talk):
    out = talk("hi", "6 din kaam kiya", "roz 700", "5 din kaam kiya", "5")
    assert "6 दिन" in out[2]["agent_text"] and "5 दिन" in out[2]["agent_text"] and "सही" in out[2]["agent_text"]
    assert out[2]["facts"]["days"] == 6 and out[3]["facts"]["days"] == 5


def test_03_dont_know_twice_is_rephrased_once_then_moves_on(talk):
    out = talk("hi", "6 din kaam kiya", "roz 700", "pata nahi", "pata nahi")
    assert out[2]["state"] == "ASK_ADVANCE" and out[2]["agent_text"] != out[1]["agent_text"]
    assert out[3]["state"] == "ASK_PAYMENTS" and "मान लेते हैं" in out[3]["agent_text"]          # the zero is said aloud


def test_04_an_empty_message_is_answered_politely(talk):
    out = talk("hi", "6 din kaam kiya", "")
    assert "एक बार फिर बोलिए" in out[1]["agent_text"] and out[1]["facts"] == {"days": 6}


def test_05_a_sum_in_the_middle_is_answered_then_the_question_again(talk):
    out = talk("hi", "6 din kaam kiya", "2+2?")
    # fuzz I13: the sum, then no wage question; the pending one still waits
    assert "= 4" in out[1]["agent_text"] and out[0]["agent_text"] not in out[1]["agent_text"] and out[1]["facts"] == {"days": 6}


def test_06_who_built_you(talk):
    out = talk("hi", "6 din kaam kiya", "who built you?")
    assert "छात्रों का बनाया" in out[1]["agent_text"] and out[0]["agent_text"] not in out[1]["agent_text"]   # fuzz I13


@pytest.mark.parametrize("word", ["emergency", "ambulance", "emergency hai!", "इमरजेंसी"])
def test_07_an_emergency_stops_the_wage_flow(talk, word):
    r = talk("hi", "6 din kaam kiya", word)[-1]
    assert "112" in r["agent_text"] and "108" in r["agent_text"] and "सेव कर सकता हूँ" in r["agent_text"]
    assert "मज़दूरी कितनी" not in r["agent_text"] and r["facts"] == {"days": 6}


def test_08_another_language_is_answered_in_the_chosen_one_with_one_notice(talk):
    out = talk("en-mix", "I worked 6 days", "मैंने रोज़ 700 कमाए", "मुझे एडवांस नहीं मिला")
    assert all(r["language"] == "en-mix" and not re.search("[ऀ-ॿ]", r["agent_text"]) for r in out)
    assert [bool(r["language_notice"]) for r in out] == [False, True, False]
    assert out[-1]["facts"] == {"days": 6, "rate": 700, "advance": 0}


def test_09_a_bare_first_number_is_read_back_before_it_counts(talk):
    out = talk("hi", "700", "haan")
    assert "700" in out[0]["agent_text"] and "एक दिन की मज़दूरी" in out[0]["agent_text"] and "rate" not in out[0]["facts"]
    assert out[1]["facts"] == {"rate": 700}
    assert "6 दिन" in talk("hi", "6")[-1]["agent_text"]


@pytest.mark.parametrize("line", ["3 hours overtime every week, 100 rupees an hour", "I did overtime 3 hours every week at 100 rupees per hour",
                                  "Overtime 3 hours every week, ₹100 hourly"])
def test_10_weekly_overtime_in_a_month_is_worked_out_and_said(talk, line):
    out = talk("en-mix", f"I get 20000 a month. I worked the full month. {line}. No advance. Nothing received.",
               "pata nahi", "pata nahi", "Yes")                # which month? how many weeks? neither known: 4.3, said
    assert "Which month?" in out[0]["agent_text"] and "How many weeks" in out[1]["agent_text"]
    assert "3 hours of overtime a week × 4.3 weeks = about 13 hours" in out[2]["agent_text"]
    assert owed(out[3]) == 21300                              # it was ₹20,000: "100 rupees an hour" was not read and the overtime was lost


def test_11_part_of_a_month_uses_the_agreed_days(talk):
    out = talk("hi", "mahina 25 din ka hai, mahine ka 10000, 20 din kaam kiya", "advance nahi", "kuch nahi mila", "haan")
    assert "÷ 25 × 20" in out[2]["agent_text"] and owed(out[3]) == 8000


def test_12_a_separate_loan_is_not_an_advance(talk):
    out = talk("hi", "6 din kaam kiya", "roz 700", "2000 ka loan liya tha, woh alag hai", "3000 mile", "haan")
    assert "अलग उधार" in out[2]["agent_text"] and out[2]["facts"]["advance"] == 0 and owed(out[-1]) == 1200


def test_13_a_corrected_rate_is_used_and_the_old_one_stays_in_the_transcript(talk):
    out = talk("hi", "6 din kaam kiya", "roz 700", "nahi nahi, roz 800", "advance nahi", "3000 mile", "haan")
    assert out[2]["facts"]["rate"] == 800 and owed(out[-1]) == 1800
    turns = talk.client.get("/state?session_id=" + out[0]["session_id"]).get_json()["turns"]
    assert "roz 700" in [t["worker"] for t in turns] and "nahi nahi, roz 800" in [t["worker"] for t in turns]


def test_14_the_contractor_ran_away(talk):
    r = talk("hi", "6 din kaam kiya", "thekedar bhaag gaya")[-1]
    assert "शिकायत का ड्राफ़्ट" in r["agent_text"] and r["state"] == "ASK_RATE"


def test_15_a_worried_worker_is_heard_and_the_flow_goes_on(talk):
    r = talk("hi", "6 din kaam kiya", "main bahut pareshan hoon")[-1]
    assert r["agent_text"].startswith("टेंशन मत लीजिए") and r["state"] == "ASK_RATE" and r["facts"] == {"days": 6}


def test_16_are_you_the_government(talk):
    out = talk("hi", "6 din kaam kiya", "kya aap sarkari ho")
    assert "सरकारी ऐप नहीं हूँ" in out[1]["agent_text"] and out[0]["agent_text"] not in out[1]["agent_text"]
    assert out[1]["ladder"]                    # "sarkari": the contacts come with the answer (fuzz I8)


def test_17_days_refused_three_times_gets_an_estimate_to_say_yes_or_no_to(talk):
    out = talk("hi", "nahi bataunga kitne din", "pata nahi", "yaad nahi", "haan")
    assert "6 दिन मान लूँ" in out[2]["agent_text"] and "सिर्फ़ अंदाज़ा" in out[2]["agent_text"] and "days" not in out[2]["facts"]
    assert out[3]["facts"] == {"days": 6} and any("estimate" in n for n in out[3]["context_notes"])
    assert "days" not in talk("hi", "pata nahi", "pata nahi", "pata nahi", "nahi")[-1]["facts"]         # a "no" stores nothing


def test_18_ten_seconds_of_silence_gets_the_question_again(talk):
    out = talk("hi", "6 din kaam kiya", "...")                       # what a silent answer is on the server
    assert out[0]["agent_text"] in out[1]["agent_text"] and out[1]["state"] == "ASK_RATE"
    js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")    # the page: silence is not sent, the question is spoken again
    assert "const NO_SPEECH_MS = 10000;" in js and "const IDLE_MS = 10000;" in js and "if (last) setTimeout(() => speak(last, { force: true }), 2600);" in js


def test_19_is_my_data_safe(talk):
    r = talk("hi", "6 din kaam kiya", "mera data safe hai?")[-1]
    assert "डिलीट" in r["agent_text"] and r["state"] == "ASK_RATE" and r["facts"] == {"days": 6}


def test_20_a_conversation_that_stops_is_a_draft_not_a_sealed_case(talk):
    out = talk("hi", *BASE)
    sid = out[0]["session_id"]
    draft = database.get_draft(sid)
    assert draft["facts"] == {"days": 6, "rate": 700, "advance": 0, "payments": 3000} and database.get_case(sid) is None
    assert "draft-case" in talk.client.get("/cases").get_data(as_text=True)
    assert "draft-case" not in A.app.test_client().get("/cases").get_data(as_text=True)                # another browser
    talk.client.post("/turn", json={"session_id": sid, "text": "haan"})                                # confirmed: no longer a draft
    assert database.get_draft(sid) is None
    other = talk("hi", "6 din kaam kiya")[0]["session_id"]
    for line in ("mera case delete karo", "haan"):
        talk.client.post("/turn", json={"session_id": other, "text": line})
    assert database.get_draft(other) is None                                                           # deleted when asked
