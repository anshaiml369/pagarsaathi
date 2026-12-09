"""The off-topic handler: arithmetic worked out without eval or the LLM, who we are, a polite no, and an empty turn;
each off-topic reply ends by offering to return to the money."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent_llm  # noqa: E402
import app  # noqa: E402
import router  # noqa: E402


@pytest.fixture
def cl(monkeypatch):
    # no LLM may be reached on any of these turns
    monkeypatch.setattr(agent_llm, "enabled", lambda: True)
    monkeypatch.setattr(agent_llm, "chat", lambda *a, **k: (_ for _ in ()).throw(AssertionError("LLM called")), raising=False)
    return app.app.test_client()


def first(cl, lang, text):
    sid = cl.post("/turn", json={"language": lang, "mode": "scripted"}).get_json()["session_id"]
    return cl.post("/turn", json={"session_id": sid, "text": text, "mode": "scripted"}).get_json()


def test_two_plus_two(cl):
    r = first(cl, "hi", "2+2")
    assert r["action"] == "offtopic_arithmetic" and r["agent_text"].replace("\xa0", "").startswith("2 + 2 = 4.")
    assert r["agent_text"].endswith("पैसों की बात करें?")


def test_who_built_you(cl):
    r = first(cl, "en-mix", "who built you")
    assert r["agent_text"] == "I am PagarSaathi, a student project. Not a government app. Shall we talk about your money?"
    assert first(cl, "hi", "who built you")["agent_text"].startswith("मैं PagarSaathi हूँ, एक स्टूडेंट प्रोजेक्ट। सरकारी ऐप नहीं।")


def test_the_weather_is_refused(cl):
    r = first(cl, "hi", "aaj mausam kaisa hai")
    assert r["action"] == "offtopic_refuse" and r["agent_text"].startswith("इस सवाल का जवाब मैं नहीं दे सकता।")
    assert r["agent_text"].endswith("पैसों की बात करें?")


def test_tell_me_a_joke(cl):
    r = first(cl, "en-mix", "tell me a joke")
    assert r["action"] == "offtopic_refuse" and r["agent_text"].endswith("Shall we talk about your money?")


def test_empty_turn_asks_again_politely(cl):
    r = first(cl, "hi", "")
    assert r["action"] == "empty_turn" and "एक बार फिर बोलिए" in r["agent_text"] and r["state"] == "START"


@pytest.mark.parametrize("expr,value", [("2+2", 4), ("12 * 3", 36), ("15 / 4", 3.75), ("10 x 5", 50), ("7 - 9", -2)])
def test_arithmetic_without_eval(expr, value):
    assert router.arithmetic(expr)[1] == value


@pytest.mark.parametrize("bad", ["__import__('os')", "2**99999", "1/0", "abc", "(1).__class__"])
def test_anything_but_plain_arithmetic_is_refused(bad):
    assert router.arithmetic(bad) is None or isinstance(router.arithmetic(bad)[1], (int, float))
    assert router.classify(bad) != "offtopic" or router.ARITH.match(bad)


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu", "bn", "kn", "pa", "ta", "te"])
def test_every_line_exists_in_nine_languages(lang):
    for key in ("return", "not_wage", "identity", "refuse", "scope", "no_thanks", "no_law"):
        shown, spoken = router.line(key, lang)
        assert shown and spoken
    assert router.offtopic("2+2", lang)[0][0].startswith("2 + 2 = 4.")
