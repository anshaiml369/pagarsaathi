"""Corrections said at the read-back that are not a plain number (found by the fuzz run, not flagged by any invariant):
"एडवांस नहीं" sets the advance to 0 instead of opening the edit panel with the advance unchanged; "har hafte chaar din"
is days a week, so the day count is asked again ("how many weeks?"), never replaced by 4. Under a monthly wage it changes
nothing."""
import pytest

from tests.test_round3_open_bugs import cl, play  # noqa: F401 - cl is a fixture

FIRST = {"hi": "20 din kaam kiya 400 roz ke hisaab se, advance 1000 liya, 3000 mil gaye",
         "en-mix": "I worked 20 days at 400 a day, took 1000 advance, got 3000",
         "mr": "20 दिवस काम केलं, रोज 400, ॲडव्हान्स 1000, 3000 मिळाले"}


@pytest.mark.parametrize("lang,no_advance", [
    ("hi", "एडवांस नहीं"), ("hi", "advance nahi tha"), ("hi", "nahi, advance nahi liya"),
    ("en-mix", "no advance"), ("mr", "ॲडव्हान्स नाही"),
])
def test_no_advance_at_the_readback_sets_it_to_zero(cl, lang, no_advance):
    out = play(cl, lang, [FIRST[lang], no_advance, "haan" if lang == "hi" else "yes" if lang == "en-mix" else "हो"])
    assert out[0]["state"] == "CONFIRM" and out[0]["facts"]["advance"] == 1000
    assert out[1]["state"] == "CONFIRM" and out[1]["facts"] == {"days": 20, "rate": 400, "advance": 0, "payments": 3000}
    assert out[2]["case_data"]["outstanding"] == 5000


@pytest.mark.parametrize("lang,weekly,weeks,ask", [
    ("hi", "har hafte chaar din kaam kiya", "5 hafte", "कितने हफ़्ते"),
    ("en-mix", "every week 4 days", "5 weeks", "how many weeks"),
    ("mr", "आठवड्यात 4 दिवस", "5 आठवडे", "किती आठवडे"),
])
def test_days_a_week_at_the_readback_asks_the_weeks(cl, lang, weekly, weeks, ask):
    yes = {"hi": "haan", "en-mix": "yes", "mr": "हो"}[lang]
    out = play(cl, lang, [FIRST[lang], weekly, weeks, yes, yes])
    assert out[1]["facts"].get("days") != 4 and ask in out[1]["agent_text"]
    assert "days" not in out[1]["facts"] and out[1]["facts"]["advance"] == 1000
    assert out[3]["state"] == "CONFIRM" and out[3]["facts"]["days"] == 20
    assert out[4]["case_data"]["outstanding"] == 20 * 400 - 1000 - 3000


def test_days_a_week_under_a_monthly_wage_changes_nothing(cl):
    out = play(cl, "hi", ["mahine ke 10000, 2 mahine kaam kiya, advance 1000, 3000 mile", "har hafte chaar din kaam kiya",
                          "haan"])
    assert out[1]["state"] == "CONFIRM" and out[1]["facts"] == out[0]["facts"]
    assert "385" not in out[1]["agent_text"]
    assert out[2]["case_data"]["outstanding"] == 16000


def test_a_monthly_wage_is_never_split_into_a_daily_rate(cl):
    # "mahine ke 10000" over 1–14 July: the monthly wage is said back as monthly and the days are asked; the
    # ₹385-a-day split is never proposed at all (the live July bug: "2000 mahine ka" read as "₹77 roz")
    out = play(cl, "hi", ["एडवांस नहीं", "1 July se 14 July tak kaam kiya", "mahine ke 10000", "नहीं", "10000",
                          "Somvaar se Shanivaar", "kuch nahi mila", "haan"])
    assert "महीने की मज़दूरी ₹10,000" in out[2]["speak_text"] and "कितने दिन" in out[2]["speak_text"]
    for r in out:
        assert "385" not in r["agent_text"] and "385" not in r["speak_text"] and r["facts"].get("rate") != 385
    assert out[5]["facts"]["rate"] == 10000 and out[5]["wage_plan"]["unit"] == "month"


def test_the_payments_angle_keeps_the_hindi_lock(cl):
    out = play(cl, "hi", ["20 din, 400 roz, advance nahi", "haan"])
    assert "एक बार फिर से बताइए" not in out[-1]["agent_text"]
