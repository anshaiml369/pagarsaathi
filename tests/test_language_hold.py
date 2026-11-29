"""FIX 1: the language is chosen on the first screen and held for the whole session."""
import re

import pytest

from scripts.live_e2e import CASES, share

import language

GU, DEVA, LATIN = ("઀", "૿"), ("ऀ", "ॿ"), ("a", "z")


@pytest.fixture()
def cl(monkeypatch):
    import agent_llm
    import app as app_module
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    return app_module.app.test_client()


def talk(cl, lang, lines):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, out = r["session_id"], [r]
    for text in lines:
        out.append(cl.post("/turn", json={"session_id": sid, "text": text}).get_json())
    return sid, out


def test_gujarati_chosen_hindi_typed_stays_gujarati_with_one_notice(cl):
    import database
    sid, out = talk(cl, "gu", CASES["mirror-hindi"]["lines"])
    assert out[-1]["case_data"]["outstanding"] == 1200
    assert all(r["language"] == "gu" and r["voice_lang"] == "gu" for r in out)
    notices = [r["language_notice"] for r in out if r.get("language_notice")]
    # the notice is in the worker's script (Devanagari Hindi), shown once, and never part of the spoken line
    assert len(notices) == 1 and notices[0].startswith("(आप हिंदी में लिख रहे हैं; मैं गुजराती में")
    for r in out:
        assert r["language_notice"] is None or r["language_notice"] not in r["agent_text"]
        assert share(r["agent_text"], *GU) > 0.6, r["agent_text"]
    assert database.get_language(sid)["language"] == "gu" and database.get_language(sid)["how"] == "chosen"


def test_english_chosen_a1_in_english_reaches_700(cl):
    sid, out = talk(cl, "en-mix", CASES["en"]["lines"])
    assert out[-1]["case_data"]["outstanding"] == 700
    for r in out:
        assert share(r["agent_text"], *LATIN) > 0.6 and language.hinglish_words(r["agent_text"]) < 2, r["agent_text"]
        assert r["language"] == "en-mix"


def test_explicit_switch_is_honoured_for_the_rest_of_the_session(cl):
    import database
    lines = ["मेरे पैसे पूरे नहीं मिले।", "speak in English", "मैंने 6 दिन काम किया।", "रोज 700", "एडवांस नहीं मिला",
             "3000 मिले", "हाँ"]
    sid, out = talk(cl, "hi", lines)
    assert out[1]["language"] == "hi" and share(out[1]["agent_text"], *DEVA) > 0.6
    assert out[2]["agent_text"].startswith("All right, I will speak English now.")
    for r in out[2:]:                               # Hindi typed afterwards: still English, never reverts
        assert r["language"] == "en-mix" and share(r["agent_text"].split("\n(")[0], *LATIN) > 0.6, r["agent_text"]
    assert out[-1]["case_data"]["outstanding"] == 1200
    assert database.get_language(sid)["how"] == "requested"


@pytest.mark.parametrize("text,code", [("speak in English", "en-mix"), ("Hindi mein bolo", "hi"),
                                       ("मराठीत बोल", "mr"), ("ગુજરાતીમાં બોલો", "gu"), ("I worked 6 days", None),
                                       ("bolo 700 roz", None)])
def test_language_requests(text, code):
    assert language.requested(text) == code


def test_no_language_chosen_the_chooser_is_the_first_screen(cl):
    html = cl.get("/").get_data(as_text=True)
    assert '<body class="choosing">' in html                   # CSS hides everything but the chooser
    assert "Jis bhasha mein baat karni hai, wo chuniye / Choose the language you want to talk in." in html
    assert re.findall(r'data-lang="([^"]+)"', html) == ["hi", "en-mix", "mr", "gu"]
    js = open("static/app.js", encoding="utf-8").read()
    # the greeting comes from start(), and start() is only called from a tap: the chooser or Bolo
    calls = [m.start() for m in re.finditer(r"\bstart\(\)", js) if not js[m.start() - 9:m.start()].endswith("function ")]
    callers = [js[max(0, i - 400):i] for i in calls]
    assert len(calls) == 2 and "lang-pick" in callers[0] + callers[1] and "el.bolo" in callers[0] + callers[1]
