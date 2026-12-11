"""Wispr Flow as the main input: every turn records whether its words came from the Wispr Flow board or the microphone
button, the sealed case counts each path, /health reports the latest, and the saved case shows it per turn."""
import hashlib
import io
import json
import pathlib
import re

import pytest

import agent_llm
import app as A
import providers
import sarvam_tts

AUDIO = pathlib.Path(__file__).resolve().parent / "audio"
HEARD = json.loads((AUDIO / "transcripts.json").read_text(encoding="utf-8"))
BY_HASH = {hashlib.sha256((AUDIO / name).read_bytes()).hexdigest(): words for name, words in HEARD.items()}
FLOW = ["This week I worked 6 days.", "They pay me 5000 a week.", "Yes.", "I also did 7 hours of overtime at 500 per hour.",
        "I took 3000 advance. I got nothing else.", "Yes."]


@pytest.fixture
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(providers.SarvamSTT, "transcribe", lambda self, audio, *a, **k: BY_HASH[hashlib.sha256(audio).hexdigest()])
    monkeypatch.setattr(sarvam_tts, "synthesize", lambda *a, **k: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "env_key", lambda name: "test" if name == "SARVAM_API_KEY" else None)
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    database.init_db()
    return A.app.test_client()


def board(cl, sid, text):
    return cl.post("/turn", json={"session_id": sid, "text": text, "input_source": "wispr_flow"}).get_json()


def mic(cl, sid, name, lang="hi"):
    return cl.post("/voice", data={"audio": (io.BytesIO((AUDIO / name).read_bytes()), name, "audio/webm"), "session_id": sid,
                                   "language": lang, "seconds": "3.0", "input_source": "microphone"}).get_json()


def test_a_case_entirely_through_the_wispr_flow_board(cl):
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    for text in FLOW:
        r = board(cl, sid, text)
        assert r["input_source"] == "wispr_flow"
    assert r["case_data"]["outstanding"] == 5500
    assert r["input_sources"] == {"wispr_flow": 6, "microphone": 0}
    assert cl.get("/health").get_json()["last_input_source"] == "wispr_flow"
    done = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    import database
    record = json.loads(database.get_case(sid)["case_json"])
    assert record["input_sources"] == {"wispr_flow": 6, "microphone": 0}
    assert [t.get("input_source") for t in record["transcript"] if t.get("worker")] == ["wispr_flow"] * 6
    page = cl.get(f"/case/{done['reference_id']}").get_data(as_text=True)
    assert page.count('data-source="wispr_flow">via Wispr Flow</span>') == 6


def test_a_mixed_case_counts_both(cl):
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    r = mic(cl, sid, "compound_hi_1.webm")
    assert r["input_source"] == "microphone" and cl.get("/health").get_json()["last_input_source"] == "microphone"
    r = mic(cl, sid, "compound_hi_2.webm")
    for text in ("हाँ", "7 घंटे ओवरटाइम किया, ₹500 घंटा।", "3000 एडवांस लिया था और कुछ नहीं मिला।", "हाँ"):
        r = board(cl, sid, text)
    assert r["case_data"]["outstanding"] == 5500
    assert r["input_sources"] == {"wispr_flow": 4, "microphone": 2}
    assert cl.get("/health").get_json()["last_input_source"] == "wispr_flow"
    done = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    page = cl.get(f"/case/{done['reference_id']}").get_data(as_text=True)
    assert len(re.findall(r'data-source="microphone">माइक से<', page)) == 2
    assert len(re.findall(r'data-source="wispr_flow">Wispr Flow से<', page)) == 4


def test_a_turn_without_a_source_is_not_counted(cl):
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    r = cl.post("/turn", json={"session_id": sid, "text": "I worked 6 days"}).get_json()
    assert r["input_source"] == "typed" and r["input_sources"] == {"wispr_flow": 0, "microphone": 0}


def test_the_main_page_opens_on_the_wispr_flow_board():
    page = A.app.test_client().get("/").get_data(as_text=True)
    assert 'id="flow-in"' not in page and 'id="flow-open"' not in page          # no hidden field, no link to it
    board_at, mic_at = page.index('id="answer-form"'), page.index('id="bolo"')
    assert board_at < mic_at and 'data-i18n="board_label"' in page and 'data-i18n="board_sub"' in page
    import flow_words
    assert flow_words.words("en-mix")["board_label"] == "Speak here — Wispr Flow"
    assert all(set(flow_words.W[k]) == set(flow_words.LANGS) for k in flow_words.W) and len(flow_words.LANGS) == 9
