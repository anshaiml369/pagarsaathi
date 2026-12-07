"""The legal handler (router.legal through conversation.route_step): a labour-law first line gets the curated answer
from legal_corpus_qa.json, its section cited and kept by the citation check, then the offer to return to the money."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402
import rag  # noqa: E402

RETURN = {"hi": "पैसों की बात करें?", "en-mix": "This is not about your wage case. Shall we talk about the money?"}
CASES = [
    ("hi", "main ek mahine medical leave par rahunga, kya naukri ja sakti hai?", "32"),
    ("hi", "emergency fund chahiye, advance mil sakta hai?", "23"),
    ("en-mix", "minimum wage in Maharashtra", "5"),
    ("en-mix", "what does the law say about sick leave?", "32"),
    ("hi", "PF ka kya niyam hai?", "60"),
]


@pytest.fixture
def cl():
    return app.app.test_client()


def first(cl, lang, text):
    sid = cl.post("/turn", json={"language": lang, "mode": "scripted"}).get_json()["session_id"]
    return cl.post("/turn", json={"session_id": sid, "text": text, "mode": "scripted"}).get_json(), sid


@pytest.mark.parametrize("lang,q,section", CASES)
def test_a_law_question_is_answered_with_its_section_and_the_return_line(cl, lang, q, section):
    r, _ = first(cl, lang, q)
    assert r["action"] == "legal_qa" and r["state"] == "START"
    cited = [c for c in r["citations"] if c["cited"]]
    assert [c["section"] for c in cited] == [section]                  # one citation, kept by rag.ground
    assert cited[0]["source_url"].startswith("https://")
    assert section in rag.mentions(r["agent_text"])[0]                 # the section is named in the reply itself
    assert r["agent_text"].rstrip().endswith(RETURN[lang])
    assert "1800-833-9020" in r["agent_text"] or section != "5"


def test_the_curated_corpus_is_in_the_same_index_and_law_retrieval_is_unchanged():
    assert rag.retrieve("overtime ka double milta hai kya", k=1)[0]["section"] == "14"
    assert rag.retrieve("overtime", kinds="law")[0]["category"] == "law"
    qa = rag.retrieve("medical leave naukri", k=2, kinds="legal_qa")
    assert qa and all(h["category"] == "legal_qa" and h["citation"] for h in qa)


def test_every_entry_cites_a_section_that_is_in_the_law_corpus():
    import json
    law = {(s["act"], s["section"]): s["source_url"] for s in json.load(open(rag.CORPUS, encoding="utf-8"))}
    entries = json.load(open(rag.LEGAL_QA, encoding="utf-8"))["entries"]
    assert len(entries) >= 20
    for e in entries:
        assert law[(e["act"], e["section"])] == e["source_url"]
        for f in ("answer", "answer_hi", "answer_hi_roman"):
            assert rag.mentions(e[f]) == (set(), set()), (e["question"], f)   # the section is named only in the cite


def test_yes_after_a_law_answer_opens_the_wage_flow(cl):
    r, sid = first(cl, "hi", "minimum wage in Maharashtra")
    r = cl.post("/turn", json={"session_id": sid, "text": "haan", "mode": "scripted"}).get_json()
    assert r["state"] == "ASK_DAYS" and r["action"] == "route_return" and "कितने दिन" in r["agent_text"]


def test_no_after_a_law_answer_thanks_and_offers_a_note(cl):
    r, sid = first(cl, "en-mix", "what does the law say about sick leave?")
    r = cl.post("/turn", json={"session_id": sid, "text": "no", "mode": "scripted"}).get_json()
    assert r["action"] == "route_decline" and "thank you" in r["agent_text"] and "save" in r["agent_text"]
    r = cl.post("/turn", json={"session_id": sid, "text": "save", "mode": "scripted"}).get_json()
    assert r["action"] == "note_saved"


def test_a_language_without_written_answers_gets_the_section_and_the_helpline(cl):
    r, _ = first(cl, "mr", "किमान वेतन किती आहे?")
    assert r["action"] == "legal_qa" and "कलम 5" in r["agent_text"] and "1800-833-9020" in r["agent_text"]
    assert [c["section"] for c in r["citations"] if c["cited"]] == ["5"]


# ---------- a question Wispr Flow typed in Hindi script finds the same section as the Roman one ----------

@pytest.mark.parametrize("q,section", [
    ("मेडिकल लीव पर नौकरी जा सकती है?", "32"),
    ("मैं एक महीने मेडिकल लीव पर रहूँगा, क्या नौकरी जा सकती है?", "32"),
    ("इमरजेंसी में एडवांस मिल सकता है क्या?", "23"),
    ("पीएफ मिलता है क्या?", "60"),
    ("महाराष्ट्र में न्यूनतम मज़दूरी कितनी है?", "5"),
    ("महाराष्ट्र में न्यूनतम मजदूरी कितनी है?", "5"),
    ("ठेकेदार कमीशन ले सकता है क्या?", "49"),
    ("घर जाने का किराया मिलता है?", "61"),
])
def test_a_devanagari_law_question_gets_its_section(cl, q, section):
    r, _ = first(cl, "hi", q)
    assert r["action"] == "legal_qa"
    assert [c["section"] for c in r["citations"] if c["cited"]] == [section]
    assert r["agent_text"].rstrip().endswith("पैसों की बात करें?")


def test_devanagari_and_roman_pick_the_same_answer():
    import router
    roman = router.legal("Medical leave par naukri ja sakti hai kya?", "hi")[1][0]
    dev = router.legal("मेडिकल लीव पर नौकरी जा सकती है?", "hi")[1][0]
    assert roman["question"] == dev["question"] == "Can I lose my job if I take a month of medical leave?"
