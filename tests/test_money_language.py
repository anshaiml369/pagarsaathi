"""BUG 3: every amount is formatted by i18n.format_money in the session language, and a chosen language
is spoken by that language's voice with the same text as the screen (English is no longer read in Hindi)."""
import re
from pathlib import Path

import pytest

import app as app_module
import conversation
import database
import i18n
import sarvam_tts

ROOT = Path(__file__).resolve().parents[1]
DEV, GU = ("ऀ", "ॿ"), ("઀", "૿")
ENGLISH_A1 = ["I worked 5-6 months, 5 days a week.", "I don't know the dates.", "I don't know.", "700 per day.", "No advance.", "90,300 received.", "Yes."]


def has(text, rng):
    return any(rng[0] <= ch <= rng[1] for ch in text)


@pytest.mark.parametrize("lang,want", [("en-mix", "833 rupees"), ("hi", "833 रुपये"), ("mr", "833 रुपये"),
                                       ("gu", "833 રૂપિયા")])
def test_format_money_in_each_language(lang, want):
    assert i18n.format_money(833, lang) == want


def test_no_inline_rupee_amounts_outside_i18n():
    for name in ("app.py", "conversation.py", "drafts.py", "agent.py", "lock.py", "language.py"):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert not re.search(r"₹\{", src), name


F = {"days": 6, "rate": 833, "advance": 3000, "payments": 0}
X = {"overtime_hours": 7, "overtime_rate": 500}
CASE = {"expected": 8498, "advance": 3000, "payments": 0, "received": 3000, "outstanding": 5498}


def test_english_number_lines_are_english_only():
    for line in (i18n.readback_en(F, extras=X)[0], i18n.result_en(CASE)[0]):
        assert not has(line, DEV) and not has(line, GU) and "5498 rupees" in line or "833 rupees" in line, line
        assert "रुपये" not in line and "rupaye" not in line


@pytest.mark.parametrize("lang,fn,word", [("mr", (i18n.readback_mr, i18n.result_mr), "रुपये"),
                                          ("gu", (i18n.readback_gu, i18n.result_gu), "રૂપિયા")])
def test_marathi_and_gujarati_number_lines_use_their_own_words(lang, fn, word):
    for line in (fn[0](F, extras=X)[0], fn[1](CASE)[0]):
        assert word in line and "rupees" not in line and "rupaye" not in line, line


def test_hindi_number_lines_are_devanagari():
    spoken = conversation.result_line(CASE, "hi")[1]
    assert "बाकी 5498 रुपये" in spoken and "rupees" not in spoken


def test_english_is_spoken_by_the_english_voice():
    assert sarvam_tts.voice("en-mix")[0] == "en-IN"
    assert sarvam_tts.voice("mr")[0] == "mr-IN" and sarvam_tts.voice("hi")[0] == "hi-IN"


def test_an_english_session_speaks_exactly_what_it_shows(monkeypatch):
    import agent_llm
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    monkeypatch.setattr(app_module, "E2E_CODES", {"hi", "mr", "gu", "en-mix"})
    database.init_db()
    cl = app_module.app.test_client()
    r = cl.post("/turn", json={"language": "en-mix"}).get_json()
    sid, seen = r["session_id"], [r]
    for text in ENGLISH_A1:
        seen.append(cl.post("/turn", json={"session_id": sid, "text": text}).get_json())
    for r in seen:
        assert r["voice_lang"] == "en-mix" and r["speak_text"] == r["agent_text"].replace("\xa0", ""), r["agent_text"]   # the shown line only adds textsep's no-break space
        assert not has(r["speak_text"], DEV) and not has(r["speak_text"], GU), r["speak_text"]
    assert "700 rupees" in seen[-1]["agent_text"]
