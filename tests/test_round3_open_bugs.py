"""The four causes behind the synthetic corpus failures (docs/ROUND3_RESULTS.md §4), plus the read-back bug that was
hidden behind one of them. Several phrasings here are deliberately not in the corpus."""
import pytest

import agent_llm
import app as app_module
import derive
import lock
import observe
import worker_help


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def play(cl, lang, turns):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, out = r["session_id"], []
    for t in turns:
        out.append(cl.post("/turn", json={"session_id": sid, "text": t}).get_json())
        assert not lock.violates(out[-1]["agent_text"], lang), out[-1]["agent_text"]
    return out


# 1. part of a week is never paid as the full week
@pytest.mark.parametrize("first,owed", [
    ("is hafte 4 din kaam kiya, hafte ke 5000", 833 * 4),
    ("pichhle hafte 3 din gaya tha, hafte ka 4200 tay tha", 700 * 3),
    ("is hafte 4 din kaam kiya, hafte ke paanch hazaar", 833 * 4),
])
def test_days_of_a_named_week_are_a_day_count(cl, first, owed):
    out = play(cl, "hi", [first, "advance nahi", "kuch nahi mila", "haan"])
    assert (out[-1]["case_data"] or {}).get("outstanding") == owed or \
        play(cl, "hi", [first, "haan", "advance nahi", "kuch nahi mila", "haan"])[-1]["case_data"]["outstanding"] == owed


@pytest.mark.parametrize("text", ["har hafte paanch din", "hafte mein 5 din", "har hafte ke paanch din"])
def test_a_real_weekly_frequency_is_still_one(text):
    assert [o["days_per_week"] for o in observe.extract(text) if o["type"] == "frequency"] == [5]


# 2 and 3. "weekly" as an adjective; Marathi and Gujarati possessives
@pytest.mark.parametrize("text,unit,amount", [
    ("Weekly wage ₹4200 for this week", "week", 4200), ("My weekly salary is 4200", "week", 4200),
    ("महिन्याचे 9000, पूर्ण महिना काम केलं", "month", 9000), ("મહિનાના 9000, આખો મહિનો કામ કર્યું", "month", 9000),
    ("महिन्याचा पगार 12000", "month", 12000), ("आठवड्याचे 4000", "week", 4000), ("અઠવાડિયાના 4000", "week", 4000),
])
def test_weekly_and_monthly_wage_words(text, unit, amount):
    plan = derive.derive(observe.extract(text))["canonical"]["wage_plan"]
    assert (plan["unit"], plan["amount"]) == (unit, amount)


def test_weekly_advance_is_not_a_weekly_wage():
    assert not any(o["type"] == "rate" for o in observe.extract("weekly 2000 advance liya"))


# 4. an insult gets a calm line and the pending question; nothing is stored from it
@pytest.mark.parametrize("lang,turns,insult,calm", [
    ("hi", ["6 din kaam kiya", "roz 700"], "Kuch kaam ka nahi hai tu", "समझ सकता हूँ"),
    ("en-mix", ["I worked 6 days", "700 per day"], "You are such a useless machine", "Let's get back to your pay"),
    ("mr", ["6 दिवस काम केलं", "रोज 700"], "हे ॲप बकवास आहे", "मी समजू शकतो"),
    ("gu", ["6 દિવસ કામ કર્યું", "રોજ 700"], "આ એપ બકવાસ છે", "હું સમજી શકું છું"),
])
def test_an_insult_is_never_an_answer(cl, lang, turns, insult, calm):
    out = play(cl, lang, turns + [insult])
    assert calm in out[-1]["agent_text"] and out[-1]["facts"] == {"days": 6, "rate": 700}


@pytest.mark.parametrize("text", ["thekedar pagal hai", "thekedar bekaar aadmi hai", "mera paisa bekaar gaya",
                                  "He is useless", "kaam nahi mila", "maine kaam kiya"])
def test_words_about_the_contractor_or_the_money_are_not_insults_at_the_app(text):
    assert worker_help.side_topic(text) is None


# 5. a different number at the read-back is a correction, with or without "nahi"
DAILY = ["6 din kaam kiya", "roz 700", "advance nahi", "kuch nahi mila"]
MONTH = ["mahine ke 10000", "poora mahina kaam kiya", "advance nahi", "kuch nahi mila"]


@pytest.mark.parametrize("before,fix,owed", [
    (DAILY, ["500 mile", "haan"], 3700), (DAILY, ["haan 500 mile", "haan"], 3700), (DAILY, ["roz 800 tha", "haan"], 4800),
    (DAILY, ["7 din", "haan"], 4900), (DAILY, ["advance 300 liya tha", "haan"], 3900), (DAILY, ["haan"], 4200),
    (DAILY, ["haan, 6 din, roz 700"], 4200),
    (MONTH, ["500 mile", "haan"], 9500), (MONTH, ["nahi, 20 din", "pata nahi", "haan"], round(10000 / 26 * 20)),
    (MONTH, ["roz 800 tha", "10 din", "haan"], 8000),          # the plan is gone: the days are asked, never 1
])
def test_a_correction_at_the_read_back(cl, before, fix, owed):
    assert play(cl, "hi", before + fix)[-1]["case_data"]["outstanding"] == owed
