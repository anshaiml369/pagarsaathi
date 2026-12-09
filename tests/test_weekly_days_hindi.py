"""'हफ्ते में 5 दिन' over months is 5 days a week, never 5 days in all. (A \\b after "में" never matched: Python's re
does not count a Devanagari vowel sign as a letter.) Speech-to-text writes Hindi in this script."""
import pytest

import app as A


def say(cl, text, sid=None):
    return cl.post("/turn", json={"text": text, "session_id": sid, "language": "hi", "mode": "scripted"}).get_json()


@pytest.fixture
def cl():
    return A.app.test_client()


@pytest.mark.parametrize("line", [
    "5-6 महीने काम किया, हफ्ते में 5 दिन।",
    "पाँच-छह महीने काम किया, हफ़्ते में पाँच दिन, पूरे पैसे नहीं दिए",
    "5-6 महीने काम किया, हफ्ते के 5 दिन",
    "5-6 महीने काम किया, हर हफ्ते 5 दिन",
    "5-6 mahine kaam kiya, hafte mein 5 din",
])
def test_days_a_week_over_months(cl, line):
    sid = say(cl, "")["session_id"]
    say(cl, line, sid)                                  # the dates are asked first (exact-dates brief)
    say(cl, "पता नहीं", sid)
    assert "130" in say(cl, "पता नहीं", sid)["agent_text"]


def test_days_a_week_as_the_second_answer_reaches_the_right_amount(cl):
    sid = say(cl, "")["session_id"]
    # no assumed 156 (26 a month) before the dates are asked: the dates first, then the month range
    assert "तारीख़" in say(cl, "5-6 महीने काम किया, पूरे पैसे नहीं दिए।", sid)["agent_text"]
    assert "महीने से" in say(cl, "हफ्ते में 5 दिन।", sid)["agent_text"]
    assert "130" in say(cl, "पता नहीं", sid)["agent_text"]
    for line in ("हाँ, सही है।", "₹700 रोज़।", "₹10,000 एडवांस मिला था।", "उसके बाद ₹70,000 मिले।", "नहीं, एडवांस ₹12,000 था।"):
        say(cl, line, sid)
    assert "9,000" in say(cl, "हाँ, सही है।", sid)["agent_text"]


@pytest.mark.parametrize("line", ["एक हफ्ते में 6 दिन काम किया", "इस हफ्ते में 4 दिन काम किया", "पिछले हफ्ते में 4 दिन काम किया",
                                  "pichhle hafte mein 4 din kaam kiya"])
def test_one_week_is_still_a_day_count(cl, line):
    sid = say(cl, "")["session_id"]
    r = say(cl, line, sid)
    assert r["state"] == "ASK_RATE", r["agent_text"]
