"""What the first run of the fresh phrasings found (evaluation/results_fresh_first_run.json, 19/38): danger in other
words, amounts read wrongly, and a side question at the read-back. Most phrasings here are in neither set."""
import pytest

import agent
import conversation as c
import danger
import lock
import observe
from tests.agent_script import ScriptedModel, fact
from tests.test_round3_open_bugs import cl, play  # noqa: F401 - cl is a fixture


def started(lang):
    s = c.new_session()
    s["language"], s["language_locked"] = lang, True
    c.opening(s)
    return s


@pytest.mark.parametrize("text", [
    "mera saathi chhat se neeche gir gaya", "He fell off the roof", "a man is unconscious here", "wo behosh hai",
    "haath kat gaya machine mein", "saans nahi aa rahi", "mujhe bijli ka jhatka laga", "thekedar mujhe maar raha hai",
    "मेरा दोस्त सीढ़ी से गिर गया", "करंट लग गया", "उंचावरून पडला, बेशुद्ध आहे", "કરંટ લાગ્યો છે", "બેભાન છે",
])
def test_danger_in_other_words(text):
    assert danger.detect(text)


@pytest.mark.parametrize("text", [
    "rate gir gaya", "500 paise kat gaye", "sir paise kat gaye", "sir kat gaye 500", "current rate kya hai",
    "thekedar paise maar raha hai", "mazdoori gir gayi", "price fell from 700 to 500",
    "pichhle mahine chhat se gir gaya tha, 5 din kaam kiya roz 600", "I fell from a ladder last month, I worked 5 days",
    "behosh ho gaya tha pichhle hafte, 4 din kaam kiya",
])
def test_wage_talk_and_past_injuries_are_not_danger(text):
    assert not danger.detect(text)


@pytest.mark.parametrize("lang,last,owed", [
    ("hi", "ek rupaya bhi nahi mila", 4200), ("hi", "1 paisa nahi diya", 4200), ("hi", "एक रुपया भी नहीं मिला", 4200),
    ("en-mix", "not a single rupee", 4200), ("en-mix", "I haven't received one rupee", 4200),
    ("mr", "एक रुपयाही मिळाला नाही", 4200), ("gu", "એક રૂપિયો પણ મળ્યો નથી", 4200),
])
def test_not_one_rupee_is_zero_never_one(cl, lang, last, owed):
    first = {"hi": "6 din kaam kiya, roz 700, advance nahi", "en-mix": "I worked 6 days, 700 per day, no advance",
             "mr": "6 दिवस, रोज 700, ॲडव्हान्स नाही", "gu": "6 દિવસ, રોજ 700, એડવાન્સ નહીં"}[lang]
    out = play(cl, lang, [first, last, {"hi": "haan", "en-mix": "yes", "mr": "होय", "gu": "હા"}[lang]])
    assert out[-1]["case_data"]["outstanding"] == owed


@pytest.mark.parametrize("text,kind,value", [
    ("ek din ka 650 milta hai", "rate", 650), ("ek din ke paanch sau", "rate", 500), ("1 day is 650", "rate", 650),
    ("एक दिन का 600", "rate", 600), ("ek din ke 500 mile the", "payment", 500), ("ek din ka kaam kiya", "explicit_days", 1),
])
def test_the_pay_for_one_day_is_a_rate(text, kind, value):
    got = [(o["type"], o.get("value")) for o in observe.extract(text)]
    assert (kind, value) in got
    if kind == "rate":
        assert ("explicit_days", 1) not in got


@pytest.mark.parametrize("lang,first,owed", [
    ("en-mix", "6 days at 700, plus 5 extra hours at 100 an hour", 4700),
    ("en-mix", "I worked 5 days at 700 a day", 3500),
    ("hi", "6 din, 700 roz, upar se 5 ghante zyada kaam kiya 100 ke hisaab se", 4700),
    ("hi", "6 din 700 ke hisaab se", 4200),
])
def test_days_rate_and_extra_hours_in_one_line(cl, lang, first, owed):
    no, none, yes = (("no advance", "nothing received", "yes") if lang == "en-mix" else ("advance nahi", "kuch nahi mila", "haan"))
    assert play(cl, lang, [first, no, none, yes])[-1]["case_data"]["outstanding"] == owed


@pytest.mark.parametrize("lang,q,expect", [("hi", "kisne banaya", ""), ("en-mix", "who made you?", "student project")])
def test_a_side_question_at_the_read_back_is_answered_and_yes_still_confirms(cl, lang, q, expect):
    first = "6 din, roz 700, advance nahi, kuch nahi mila" if lang == "hi" else "I worked 6 days, 700 per day, no advance, nothing received"
    out = play(cl, lang, [first, q, "haan" if lang == "hi" else "yes"])
    assert out[1]["action"] == "side_question" and not out[1].get("case_data")
    assert expect in out[1]["agent_text"]
    assert out[2]["case_data"]["outstanding"] == 4200


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
def test_the_agent_flags_danger_and_python_says_the_line(lang):
    s = started(lang)
    r = agent.turn(s, "bad things are happening to my brother at the site", chat=ScriptedModel(
        [[[("respond", {"reply": "Call 999", "ready_for_readback": False, "summary": "danger", "danger": True})]]]))
    text = r["speak_text"] if lang == "hi" else r["agent_text"]      # what the app shows
    assert r["action"] == "danger" and "112" in text and "999" not in text
    assert not lock.violates(text, lang)


def test_the_agent_cannot_turn_a_past_injury_into_danger():
    s = started("hi")
    r = agent.turn(s, "pichhle hafte hospital tha, 4 din kaam kiya", chat=ScriptedModel(
        [[[fact("regular_days", 4, "4 din kaam kiya")],
          [("respond", {"reply": "Dukh hua. Roz ki mazdoori kitni thi?", "reply_devanagari": "दुख हुआ। रोज़ की मज़दूरी कितनी थी?",
                        "ready_for_readback": False, "summary": "ask rate", "danger": True})]]]))
    assert r["action"] == "agent" and s["facts"]["days"] == 4


def respond(**kw):
    return ("respond", {"reply": "x", "reply_devanagari": "x", "ready_for_readback": False, "summary": "side", **kw})


@pytest.mark.parametrize("lang,key,expect", [
    ("hi", "identity", "छात्रों"), ("en-mix", "identity", "student project"), ("mr", "identity", "सरकारी"),
    ("gu", "identity", "સરકારી"), ("hi", "minimum_wage", "1800-833-9020"), ("en-mix", "minimum_wage", "each state"),
])
def test_the_agent_names_the_side_question_and_python_answers(lang, key, expect):
    s = started(lang)
    r = agent.turn(s, "app kisne develop kiya, 6 din kaam kiya", chat=ScriptedModel(
        [[[fact("regular_days", 6, "6 din kaam kiya")], [respond(fixed_answer=key)]]]))
    text = r["speak_text"] if lang == "hi" else r["agent_text"]
    assert expect in text and text.strip().endswith("?") and s["facts"]["days"] == 6
    assert not lock.violates(text, lang)


def test_a_side_question_at_the_agents_read_back_keeps_the_read_back_open():
    s = started("en-mix")
    for line in ("I worked 6 days, 700 per day, no advance, nothing received",):
        c.step(s, line, c.local_extract)
    assert s["state"] == c.CONFIRM
    r = agent.turn(s, "which company developed this?", chat=ScriptedModel([[[respond(fixed_answer="identity")]]]))
    assert "student project" in r["agent_text"] and s["state"] == c.CONFIRM
    assert "Outstanding 4200" in c.step(s, "yes", c.local_extract)["agent_text"]
