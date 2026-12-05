"""Part 4: the escalation ladder. Resources from the one index, Stage Two and Three as the worker's choice, two calendar
files, voice triggers, the CA view's stage and history, and no English in a Hindi flow."""
import json
import re

import pytest

import ladder
import rag

LOGIN = {"email": "ca@example.com", "password": "demo1234"}
CASE = {"hi": ["Karjat mein site par 6 din kaam kiya, 700 roz", "Advance kuch nahi", "Kuch nahi mila", "Haan"],
        "en-mix": ["I worked 6 days at a site in Dadar, 700 a day", "No advance", "Nothing received", "Yes"],
        "mr": ["कर्जतला 6 दिवस काम केलं, रोज 700", "ॲडव्हान्स नाही", "काहीच मिळाले नाही", "हो"],
        "gu": ["મેં 6 દિવસ કામ કર્યું, રોજ 700", "એડવાન્સ નહીં", "કંઈ મળ્યું નથી", "હા"]}


@pytest.fixture
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    import agent_llm
    import app as A
    monkeypatch.setattr(A, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    database.init_db()
    return A.app.test_client()


def saved_case(cl, lang="hi"):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid = r["session_id"]
    for t in CASE[lang]:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
    assert r["case_data"]["outstanding"] == 4200, (lang, r["agent_text"])
    done = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    return sid, done


def test_the_resource_corpus_is_sourced_and_invents_no_number():
    entries = json.load(open("resources_corpus.json", encoding="utf-8"))["entries"]
    assert len(entries) >= 12 and all(e["source_url"].startswith("https://") and e["last_checked"] for e in entries)
    assert {e["category"] for e in entries} >= {"department", "helpline", "ngo"}
    for e in entries:
        assert re.search(r"\d{3}", e["phone"]) or e["phone"] == "number not verified — see URL", e["id"]
    assert next(e for e in entries if e["id"] == "india-labourline")["phone"] == "1800-833-9020"


def test_where_to_complain_returns_law_a_labour_office_and_an_ngo():
    hits = rag.retrieve("thekedar paisa nahi de raha, kahan complain karun", k=8, kinds=("law", "resource"))
    kinds = {h.get("kind") or h["category"] for h in hits}
    assert {"law", "department", "ngo"} <= kinds, [(h["category"], h.get("kind")) for h in hits]
    assert all(h["source_url"].startswith("https://") for h in hits)
    assert all(h["category"] == "law" for h in rag.retrieve("thekedar paisa nahi de raha"))      # the default is law only


def test_stage_one_offers_the_ladder_and_never_moves_on(cl):
    sid, done = saved_case(cl)
    assert done["ladder"]["stage"] == 1 and done["ladder"]["words"]["q"] == "ठेकेदार मना करे तो क्या करें?"
    assert done["ladder"]["words"]["next"] == "आगे बढ़ाइए" and done["escalation_stage"] == 1
    assert "calendar" not in done["ladder"]                                  # no calendar at stage one


def test_stage_two_and_three_by_tapping(cl):
    sid, _ = saved_case(cl)
    assert cl.post("/ladder", json={"session_id": sid, "stage": 3}).status_code == 409      # three needs two first
    two = cl.post("/ladder", json={"session_id": sid, "stage": 2}).get_json()
    p = two["ladder"]
    assert two["state"] == "STAGE_TWO_OFFERED" and p["district"] == "Raigad"
    assert len(p["law"]) == 2 and p["law"][0]["source_url"].startswith("https://indiacode.gov.in")
    assert "रायगड" in p["department"]["name"] and p["department"]["tel"] == "tel:02227452835"
    assert p["helpline"]["tel"] == "tel:18008339020" and p["ngo"]["source_url"].startswith("https://")
    assert p["calendar"]["days"] == 7 and p["calendar"]["ask"] == "अगले हफ़्ते फिर पूछूँ?"
    ref = p["reference_id"]
    txt = cl.get(f"/ladder/{ref}/2.txt").get_data(as_text=True)
    assert txt.startswith("To: ") and "Section 17" in txt and "Section 45" in txt and "Case hash (SHA-256)" in txt
    assert cl.get(f"/ladder/{ref}/2.pdf").data[:4] == b"%PDF"
    three = cl.post("/ladder", json={"session_id": sid, "stage": 3}).get_json()["ladder"]
    assert three["header"] == ladder.DRAFT_HEADER and three["calendar"]["days"] == 30 and three["calendar"]["assumed"]
    court = cl.get(f"/ladder/{ref}/3.txt").get_data(as_text=True)
    assert court.startswith(ladder.DRAFT_HEADER) and "appropriate authority for Raigad — see https://" in court
    assert "Transcript of the conversation:" in court and "Worker: Karjat mein" in court and "Section 45" in court


def test_the_two_calendar_files(cl):
    from icalendar import Calendar
    import reminders
    from datetime import timedelta
    sid, _ = saved_case(cl)
    ref = cl.post("/ladder", json={"session_id": sid, "stage": 2}).get_json()["ladder"]["reference_id"]
    cl.post("/ladder", json={"session_id": sid, "stage": 3})
    for stage, days in ((2, 7), (3, 30)):
        r = cl.get(f"/ladder/{ref}/{stage}.ics")
        assert r.headers["Content-Type"].count("charset") == 1
        ev = Calendar.from_ical(r.data).walk("VEVENT")[0]
        assert ev.decoded("dtstart") == reminders.today() + timedelta(days=days)
        assert str(ev["summary"]) == f"PagarSaathi {ref}" and "1800-833-9020" in str(ev["description"])
    assert "assumed" in str(Calendar.from_ical(cl.get(f"/ladder/{ref}/3.ics").data).walk("VEVENT")[0]["description"])


@pytest.mark.parametrize("lang,next_words,still_words", [
    ("hi", "aagey", "ab bhi nahi hua"), ("hi", "contractor nahi de raha", "court jaana hai"),
    ("hi", "ठेकेदार नहीं दे रहा, आगे क्या", "अब भी नहीं हुआ"),
    ("en-mix", "next step", "still not paid"), ("en-mix", "the contractor is not paying", "I want to go to court"),
    ("mr", "पुढे", "अजूनही झालं नाही"), ("gu", "આગળ", "હજી પણ નથી થયું")])
def test_voice_triggers_move_the_state(cl, lang, next_words, still_words):
    sid, _ = saved_case(cl, lang)
    r = cl.post("/turn", json={"session_id": sid, "text": next_words}).get_json()
    assert r["state"] == "STAGE_TWO_OFFERED" and r["ladder"]["stage"] == 2, r["agent_text"]
    r = cl.post("/turn", json={"session_id": sid, "text": still_words}).get_json()
    assert r["state"] == "STAGE_THREE_OFFERED" and r["ladder"]["stage"] == 3, r["agent_text"]


def test_still_not_paid_before_stage_two_is_not_stage_three(cl):
    sid, _ = saved_case(cl)
    r = cl.post("/turn", json={"session_id": sid, "text": "ab bhi nahi hua"}).get_json()
    assert r["state"] != "STAGE_THREE_OFFERED" and not r.get("ladder")


LATIN_OK = re.compile(r"PagarSaathi|WhatsApp|PDF|YUVA|Code on Wages 2019|https?://\S+|tel:\S+|PS-\d{4}-\d{4}|§")


def test_no_english_in_the_hindi_ladder(cl):
    sid, done = saved_case(cl)
    r2 = cl.post("/turn", json={"session_id": sid, "text": "aagey"}).get_json()
    r3 = cl.post("/turn", json={"session_id": sid, "text": "ab bhi nahi hua"}).get_json()
    shown = [r2["agent_text"], r3["agent_text"], *done["ladder"]["words"].values(), r2["ladder"]["department"]["name"],
             r2["ladder"]["department"]["address"], r2["ladder"]["helpline"]["name"], r3["ladder"]["authority_shown"]]
    leaks = [s for s in shown if re.search(r"[A-Za-z]{3,}", LATIN_OK.sub("", s))]
    assert not leaks, leaks


def test_every_ladder_line_in_all_nine_languages():
    import lang5
    nine = {"hi", "en-mix", "mr", "gu", *lang5.CODES}
    for key, by_lang in ladder.W.items():
        assert set(by_lang) == nine, key


def test_the_ca_view_shows_the_stage_and_the_history(cl):
    sid, _ = saved_case(cl)
    ref = cl.post("/ladder", json={"session_id": sid, "stage": 2}).get_json()["ladder"]["reference_id"]
    cl.get(f"/ladder/{ref}/2.ics")
    cl.post("/ladder", json={"session_id": sid, "stage": 3})
    assert cl.post("/compliance/login", data=LOGIN).status_code == 303
    page = cl.get("/compliance").get_data(as_text=True)
    assert "<th>Stage</th>" in page and re.search(rf"{ref}</a>.*?<td class=\"num\">3</td>", page, re.S)
    case = cl.get(f"/compliance/case/{ref}").get_data(as_text=True)
    assert "Escalation (stage 3)" in case and "Stage 2 entered. District: Raigad" in case and "NGO offered: YUVA" in case
    assert "calendar file downloaded" in case and "Stage 3 reached" in case and "UTC" in case


def test_another_browser_gets_nothing(cl):
    import app as A
    sid, _ = saved_case(cl)
    ref = cl.post("/ladder", json={"session_id": sid, "stage": 2}).get_json()["ladder"]["reference_id"]
    other = A.app.test_client()
    assert other.post("/ladder", json={"session_id": sid, "stage": 2}).status_code == 404
    assert other.get(f"/ladder/{ref}/2.pdf").status_code == 404 and other.get(f"/ladder/{ref}/2.ics").status_code == 404
