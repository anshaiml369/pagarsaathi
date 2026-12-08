"""BUG 1: WhatsApp returns to its chat list after Send, so PagarSaathi (a) copies the message before opening
WhatsApp, (b) asks "did you send it?" when the worker comes back to the tab, in the session language, and
(c) "Yes, sent" calls /mark-sent, which returns the time and the case reference shown on the card.
The browser half (clipboard, tab return, rendered bar) is checked by scripts/check_wa_confirm.py."""
import re
from pathlib import Path

import pytest

import app as app_module
import database

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
ENGLISH_A1 = ["I worked 5-6 months, 5 days a week.", "I don't know the dates.", "I don't know.", "700 per day.", "No advance.", "90,300 received.", "Yes."]
BAR = {"en": ("Did you send the message on WhatsApp?", "Yes, sent", "No, copy it again"),
       "hi": ("क्या आपने WhatsApp पर मैसेज भेज दिया?", "हाँ, भेज दिया", "नहीं, कॉपी करो"),
       "mr": ("तुम्ही WhatsApp वर मेसेज पाठवला का?", "हो, पाठवला", "नाही, पुन्हा कॉपी करा"),
       "gu": ("તમે WhatsApp પર મેસેજ મોકલ્યો?", "હા, મોકલ્યો", "ના, ફરી કૉપી કરો")}


def page_strings(lang):
    """The checklist strings the page adds with Object.assign(UI.<lang>, {...})."""
    block = re.search(r"Object\.assign\(UI\." + lang + r", \{(.*?)\}\);", JS, re.S).group(1)
    pairs = re.findall(r"""(\w+): (?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")""", block)
    return {k: a or b for k, a, b in pairs}


@pytest.fixture()
def cl(monkeypatch):
    import agent_llm
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    monkeypatch.setattr(app_module, "E2E_CODES", {"hi", "mr", "gu", "en-mix"})
    database.init_db()
    return app_module.app.test_client()


@pytest.mark.parametrize("lang", sorted(BAR))
def test_the_return_bar_has_its_three_lines_in_every_language(lang):
    ui = page_strings(lang)
    assert (ui["sent_q"], ui["sent_yes"], ui["sent_no"]) == BAR[lang]
    assert "{time}" in ui["sent_marked"] and "{ref}" in ui["sent_marked"] and ui["wa_copied"]


def test_english_marked_line_and_copy_toast():
    ui = page_strings("en")
    assert ui["sent_marked"] == "Marked as sent at {time}. Case ID: {ref}."
    assert ui["wa_copied"].startswith("Message copied")


def test_the_message_is_copied_before_whatsapp_opens_and_the_link_is_unchanged():
    handler = JS[JS.index("$('do-it').addEventListener"):]
    assert handler.index("copyText(message)") < handler.index("window.open(waUrl, '_blank')")
    assert "'https://wa.me/?text=' + encodeURIComponent(message)" in handler
    assert "document.visibilityState === 'visible'" in JS and "5 * 60 * 1000" in JS


def english_card(cl):
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    for text in ENGLISH_A1:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    assert r["case_data"]["outstanding"] == 700
    return sid


def test_yes_sent_on_an_unsaved_case_returns_time_and_the_case_hash(cl):
    sid = english_card(cl)
    d = cl.post("/actions", json={"session_id": sid, "actions": ["message"]}).get_json()
    assert d["whatsapp_url"].startswith("https://wa.me/?text=") and "sent_at" not in d
    m = cl.post("/mark-sent", json={"session_id": sid}).get_json()
    assert m["sent_at"] and m["case_ref"] == d["case_hash_used"][:12]


def test_yes_sent_on_a_saved_case_returns_the_reference_and_stores_the_time(cl):
    sid = english_card(cl)
    d = cl.post("/actions", json={"session_id": sid, "actions": ["message", "save"]}).get_json()
    assert database.get_case(sid)["sent_at"] is None          # opening WhatsApp is not proof it was sent
    m = cl.post("/mark-sent", json={"session_id": sid}).get_json()
    assert re.match(r"^PS-20\d\d-\d{4}$", m["case_ref"]) and m["case_ref"] == d["reference_id"]
    assert database.get_case(sid)["sent_at"] == m["sent_at"]
