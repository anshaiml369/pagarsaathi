"""Fixes 6 and 7 from docs/TEST_REPORT_100.md, section 6.

6. "a 30-day month" is kept on the rules path: 12,000 ÷ 30 × 15 = 6,000, not 12,000 ÷ 26 × 15 = 6,923.
7. A bare number as the first answer is the days worked, said back at once; the read-back confirms it.
"""
import pytest

import conversation as c


def play(lang, lines):
    s = c.new_session()
    s["language"] = lang
    c.opening(s)
    out = [c.step(s, t, c.local_extract) for t in lines]
    return s, out


@pytest.mark.parametrize("lang,lines", [
    ("en-mix", ["My monthly wage is ₹12,000, a 30-day month", "I worked 15 days", "no advance", "nothing received", "Yes."]),
    ("hi", ["mahine ke 12000, 30 din ka mahina", "15 din kaam kiya", "advance nahi", "kuch nahi mila", "haan"]),
])
def test_stated_agreed_days_are_used(lang, lines):
    s, out = play(lang, lines)
    assert s["case"]["outstanding"] == 6000
    readback = out[-2]["agent_text"] + out[-2]["speak_text"]
    assert "÷ 30 × 15" in readback and "26" not in readback


@pytest.mark.parametrize("lang,lines,said", [
    ("hi", ["6", "roz 700", "advance nahi", "kuch nahi mila", "haan"], "ठीक है, 6 दिन।"),
    ("en-mix", ["6", "700 per day", "no advance", "nothing received", "Yes."], "All right, 6 days."),
])
def test_a_bare_first_number_is_the_days_said_back(lang, lines, said):
    s, out = play(lang, lines)
    assert said in out[0]["agent_text"] + out[0]["speak_text"]
    assert s["case"]["outstanding"] == 4200


@pytest.mark.parametrize("text", ["600", "45", "6 hazaar", "0"])
def test_other_bare_numbers_are_not_taken_as_days(text):
    s, out = play("hi", [text])
    assert "days" not in s["facts"]
