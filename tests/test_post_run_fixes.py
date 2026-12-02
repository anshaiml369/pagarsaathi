"""The fixes after the 100-case live run (docs/ROUND3_RESULTS.md, "Post-run fixes"). C: the live agent loses the agreed
days of a month, and cuts a private loan. A: only questions about the app get the identity line. B: an insult gets the
calm line and the pending question once. D: labour questions, a sick parent and a joke get Python's line."""
import pytest

import agent
import conversation as c
import lock
import observe
import worker_help
from tests.agent_script import ScriptedModel, fact, say
from tests.test_round3_fresh import respond, started
from tests.test_round3_open_bugs import cl, play  # noqa: F401 - cl is a fixture


class NeverCalled:
    def __call__(self, *a, **k):
        raise AssertionError("Python answers this; the model is not asked")


def shown(r, lang):
    return r["speak_text"] if lang == "hi" else r["agent_text"]


# ---------- C: agreed days of a month ----------

@pytest.mark.parametrize("text,days", [
    ("25 din ka mahina", 25), ("mahina 25 din ka hai", 25), ("a 30-day month", 30), ("the month is 28 days", 28),
    ("महीना 30 दिन का", 30), ("30 दिवसांचा महिना", 30), ("30 દિવસનો મહિનો", 30),
])
def test_agreed_days_are_read(text, days):
    got = [(o["type"], o.get("value")) for o in observe.extract(text)]
    assert ("agreed_days", days) in got and ("explicit_days", days) not in got


@pytest.mark.parametrize("text", ["is mahine 25 din kaam kiya", "this month 25 days worked", "pichhla mahina 22 din kaam kiya",
                                  "last month 25 days I worked", "mahina 25 din ka kaam kiya"])
def test_days_worked_are_not_agreed_days(text):
    assert not any(o["type"] == "agreed_days" for o in observe.extract(text))


@pytest.mark.parametrize("lines,owed", [
    (["Mahina 25 din ka hai. Mahine ka 8,000 milta hai. 25 din kaam kiya. Kuch nahi mila.", "advance nahi", "haan"], 8000),
    (["Mahina 30 din ka hai. Mahine ka 12,000. 15 din kaam kiya.", "advance nahi", "kuch nahi mila", "haan"], 6000),
])
def test_agreed_days_on_the_rules_path(cl, lines, owed):
    assert play(cl, "hi", lines)[-1]["case_data"]["outstanding"] == owed


@pytest.mark.parametrize("wrong_kind", [None, "regular_days", "period_months"])
@pytest.mark.parametrize("lang,first,q,monthly,second,worked,owed", [
    ("hi", "mahine ke 10000, 25 din ka mahina", "25 din ka mahina", 10000, "20 din kaam kiya", 20, 8000),       # W045
    ("en-mix", "My monthly wage is ₹14000, a 28-day month", "a 28-day month", 14000, "I worked 14 days", 14, 7000),   # W046
    ("hi", "Mahina 30 din ka hai. Mahine ka 12,000.", "Mahina 30 din ka hai", 12000, "15 din kaam kiya", 15, 6000),
])
def test_agreed_days_survive_the_agent_whatever_it_records(wrong_kind, lang, first, q, monthly, second, worked, owed):
    s, ask = started(lang), ("Advance mila tha?" if lang == "hi" else "Did you get any advance?")
    hi = "एडवांस मिला था?" if lang == "hi" else None
    n = int("".join(ch for ch in q if ch.isdigit()))
    extra = [fact(wrong_kind, n, q)] if wrong_kind else []
    agent.turn(s, first, chat=ScriptedModel([[[fact("monthly_rate", monthly, first), *extra], [say(ask, hi=hi)]]]))
    agent.turn(s, second, chat=ScriptedModel([[[fact("regular_days", worked, second)], [say(ask + " ", hi=hi)]]]))
    no = "advance nahi, kuch nahi mila" if lang == "hi" else "no advance, nothing received"
    r = agent.turn(s, no, chat=ScriptedModel([[[fact("advance", 0, no), fact("payment", 0, no)],
                                              [say("Theek hai." if lang == "hi" else "All right.", ready=True, hi="ठीक है।" if lang == "hi" else None)]]]))
    assert f"{owed:,}" in r["agent_text"].replace("₹", "") and s["state"] == c.CONFIRM


def test_a_private_loan_is_never_cut_by_the_agent():                                                          # W066
    s = started("hi")
    c.step(s, "7 din kaam kiya, roz 650", c.local_extract)
    assert s["state"] == c.ASK_ADVANCE
    line = "bhai se 3000 udhaar liya, woh alag hai"
    agent.turn(s, line, chat=ScriptedModel([[[fact("advance", 3000, line)], [say("Ab tak kitne mile?", hi="अब तक कितने मिले?")]]]))
    assert s["facts"]["advance"] == 0


def test_a_loan_from_the_contractor_is_still_an_advance():
    s = started("hi")
    line = "thekedar se 1000 udhaar liya tha, mazdoori se kata"
    agent.turn(s, line, chat=ScriptedModel([[[fact("advance", 1000, line)], [say("Kitne din kaam kiya?", hi="कितने दिन काम किया?")]]]))
    assert s["facts"]["advance"] == 1000


# ---------- A: identity is only about the app ----------

IDENTITY = {"hi": "छात्रों का बनाया", "en-mix": "student project"}
APP_QUESTIONS = ["Who built you?", "Who made this app?", "Yeh app kisne banaya?", "Are you a government app?"]
LABOUR_QUESTIONS = ["Who is the labour commissioner?", "Labour commissioner kaun hai?", "Minimum wage kya hai?",
                    "Labour rights kya hain?", "Where do I complain about my wages?", "Maalik paise kaat sakta hai?",
                    "Can the contractor keep my wages?", "Is overtime paid double?", "Kya overtime ka double milta hai?"]
FIRST = {"hi": "8 din kaam kiya", "en-mix": "I worked 8 days"}
PENDING = {"hi": "रोज़ की मज़दूरी कितनी तय हुई थी?", "en-mix": "What was the agreed pay per day?"}


@pytest.mark.parametrize("lang", ["hi", "en-mix"])
@pytest.mark.parametrize("q", APP_QUESTIONS)
def test_identity_fires_on_questions_about_the_app(cl, lang, q):
    out = play(cl, lang, [FIRST[lang], q])[-1]
    assert IDENTITY[lang] in out["agent_text"] and out["agent_text"].count("?") == 1 and worker_help.fixed_answer(q)


@pytest.mark.parametrize("lang", ["hi", "en-mix"])
@pytest.mark.parametrize("q", LABOUR_QUESTIONS)
def test_labour_questions_get_the_real_answer_never_identity(cl, lang, q):
    assert worker_help.fixed_answer(q)                       # the live app answers it in Python, before the agent
    out = play(cl, lang, [FIRST[lang], q])[-1]
    assert IDENTITY[lang] not in out["agent_text"] and "1800-833-9020" in out["agent_text"]
    assert out["agent_text"].endswith(PENDING[lang]) and out["facts"] == {"days": 8}


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
def test_an_official_is_never_identity_even_when_the_model_says_so(lang):
    s = started(lang)
    r = agent.turn(s, "Who is the labour commissioner?", chat=NeverCalled())
    assert "1800-833-9020" in shown(r, lang)
    r = agent.turn(s, "labour minister ka naam batao", chat=ScriptedModel([[[respond(fixed_answer="identity")]]]))
    assert "1800-833-9020" in shown(r, lang) and not lock.violates(shown(r, lang), lang)


@pytest.mark.parametrize("text", ["thekedar ne 500 kaat liye", "6 din kaam kiya, kya overtime bhi jodna hai?",
                                  "kya overtime bhi jodna hai?", "paisa kab milega?"])
def test_wage_facts_and_open_questions_still_go_to_the_agent(text):
    assert not worker_help.fixed_answer(text)


# ---------- B: an insult: the calm line, no echo, the pending question once ----------

CALM = {"hi": "समझ सकता हूँ, आप परेशान हैं।", "en-mix": "I understand you are upset."}


@pytest.mark.parametrize("lang", ["hi", "en-mix"])
@pytest.mark.parametrize("insult,echo", [
    ("Faltu hai", ("faltu", "फालतू", "फ़ालतू")), ("Bakwas hai", ("bakwas", "बकवास")), ("Kaam ka nahi hai", ("kaam ka nahi", "काम का नहीं")),
    ("This is useless", ("useless",)), ("Ye bekar hai", ("bekar", "बेकार")),
])
def test_an_insult_gets_the_calm_line_and_one_question(cl, lang, insult, echo):
    assert worker_help.fixed_answer(insult)
    out = play(cl, lang, [FIRST[lang], insult])[-1]
    text = out["agent_text"]
    assert text.startswith(CALM[lang]) and text.endswith(PENDING[lang]) and text.count("?") == 1
    assert not any(e in text.lower() for e in echo) and out["facts"] == {"days": 8}


# ---------- D: family illness, a joke; the same through the agent when only the model recognises it ----------

@pytest.mark.parametrize("q,expect", [("Papa ki dawai leni hai", "दुख हुआ"), ("Tell me something funny", "मैं सिर्फ़ मज़दूरी"),
                                      ("You are useless", "समझ सकता हूँ")])
def test_family_illness_and_jokes_get_one_line_then_the_question(cl, q, expect):
    assert worker_help.fixed_answer(q)
    text = play(cl, "hi", [FIRST["hi"], q])[-1]["agent_text"]
    assert expect in text and text.endswith(PENDING["hi"]) and text.count("?") == 1


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
@pytest.mark.parametrize("key,side", [("upset", "hostile"), ("family_ill", "empathy"), ("off_topic", "offtopic")])
def test_the_agent_names_it_and_python_says_the_line(lang, key, side):
    s = started(lang)
    c.step(s, "8 din kaam kiya" if lang != "en-mix" else "I worked 8 days", c.local_extract)
    r = agent.turn(s, "xyz abc", chat=ScriptedModel([[[respond(fixed_answer=key)]]]))
    text = shown(r, lang)
    assert text.startswith(worker_help.SIDE[lang][side]) and text.count("?") == 1 and not lock.violates(text, lang)


# ---------- found on the live retry of these fixes ----------

@pytest.mark.parametrize("lang,lines", [
    ("hi", ["Mahina 25 din ka hai. Mahine ka 8,000 milta hai. 25 din kaam kiya. Kuch nahi mila.", "advance nahi", "haan"]),
    ("en-mix", ["My monthly wage is ₹8000, a 25-day month, I worked 25 days", "no advance", "nothing received", "yes"]),
])
def test_a_full_agreed_month_is_one_month_everywhere(cl, lang, lines, monkeypatch, tmp_path):
    import database
    import drafts
    out = play(cl, lang, lines)
    assert out[-1]["case_data"]["outstanding"] == 8000
    said = " ".join(x["agent_text"] for x in out) + str(out[-1]["case_data"]["breakdown"])
    row = {**out[-1]["case_data"], "wage_unit": "month", "dispute_scope": "month"}
    row.pop("months")                                             # a saved row has no months column
    for lg in ("en-mix", "hi", "mr", "gu"):
        said += str(drafts.case_lines(row, lg)) + str(drafts._monthly(row))
    assert "2,00,000" not in said and "25 months" not in said and "25 महीने" not in said and "× 25" not in said


def test_weekly_overtime_in_a_part_month_is_per_month_not_per_day_worked(cl):
    s = started("en-mix")
    c.step(s, "My monthly wage is ₹12000, a 30-day month, I worked 15 days", c.local_extract)
    assert c._month_scope(s)[0] == 1


def test_two_side_questions_in_a_row_both_get_their_answer(cl, monkeypatch):
    s = started("hi")
    c.step(s, "8 din kaam kiya", c.local_extract)
    for key, side in (("upset", "hostile"), ("off_topic", "offtopic")):
        r = agent.turn(s, "xyz abc", chat=ScriptedModel([[[respond(fixed_answer=key)]]]))
        r = c.guard_repeat(s, r, "agent")
        assert r["speak_text"].startswith(worker_help.SIDE["hi"][side])
