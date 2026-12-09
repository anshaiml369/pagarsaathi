"""Dates the worker gave always reach the bill (and every output that reads the case's work_start / work_end), even
when the confirmed day count did not come from them: a corrected count, or "12 din" said before the dates. Before,
the bill said "काम की तारीख़: मज़दूर ने सही तारीख़ नहीं बताई" (the founder's report)."""
import pytest

import bill_dates
import drafts
from tests.test_round3_open_bugs import cl, play  # noqa: F401 - cl is a fixture

DATES = "maine 5 November se 20 November tak kaam kiya."


@pytest.mark.parametrize("lines", [
    [DATES, "maine har hafte chaar din kaam kiya.", "500 roz", "advance nahi", "kuch nahi mila", "nahi, 10 din", "haan"],
    ["12 din kaam kiya 500 roz", "5 November se 20 November tak", "advance nahi", "kuch nahi mila", "haan"],
    [DATES, "maine har hafte chaar din kaam kiya.", "kuch total 10,000 nakki hua tha.", "ji, ₹2,000 advance bhej dein.",
     "mahine ka", "kuch nahi mila", "haan"],
    [DATES, "maine har hafte chaar din kaam kiya.", "kuch total 10,000 nakki hua tha.", "ji, ₹2,000 advance bhej dein.",
     "poore kaam ka", "kuch nahi mila", "haan"],
])
def test_the_dates_the_worker_gave_are_on_the_bill(cl, lines):
    case = play(cl, "hi", lines)[-1]["case_data"]
    assert (case["work_start"], case["work_end"]) == ("2026-11-05", "2026-11-20")
    assert bill_dates.date_lines(case, key="roman")[0] == "Kaam ki tareekh: 5 November 2026 se 20 November 2026 tak"
    assert bill_dates.bill_lines(case, "hi")[0] == "काम की तारीख़: 5 नवंबर 2026 से 20 नवंबर 2026 तक"
    assert "5 नवंबर 2026" in drafts.whatsapp_message(case, "hi")
    assert "5 नवंबर 2026" in drafts.complaint(case, "hi", "x" * 64, "2026-12-08")


def test_no_dates_still_says_so(cl):
    case = play(cl, "hi", ["12 din kaam kiya 500 roz", "advance nahi", "kuch nahi mila", "haan"])[-1]["case_data"]
    assert case["work_start"] is None
    assert "सही तारीख़ नहीं बताई" in bill_dates.bill_lines(case, "hi")[0]


def test_the_agent_paths_monthly_wage_keeps_its_dates():
    # the AI path keeps dates in its own memory (session["dates"]["obs"]) and its plan may name no month: the monthly
    # branch found no month and returned no dates
    session = {"observations": [], "ledger": [], "wage_plan": {"unit": "month"},
               "dates": {"obs": [{"type": "date_range", "start": "2026-11-05", "end": "2026-11-20"}]}}
    case = {"wage_unit": "month", "dispute_scope": "month", "days": 1, "rate": 10000, "months": 1}
    assert bill_dates._work_period(session, case)["work_start"] is None          # the old answer
    out = bill_dates.work_period(session, case)
    assert (out["work_start"], out["work_end"], out["work_month"]) == ("2026-11-05", "2026-11-20", "2026-11")


# ---------- a number never touches the danda that ends its sentence (textsep.py); a full stop is left alone ----------
import re  # noqa: E402

import textsep  # noqa: E402

JOINED = re.compile(r"\d।")


@pytest.mark.parametrize("text,want", [
    ("बाकी ₹8,000।", "बाकी ₹8,000 ।"), ("Outstanding ₹8,000. Is that correct?", "Outstanding ₹8,000. Is that correct?"),
    ("Advance 3000.", "Advance 3000."), ("Call 1800-833-9020.", "Call 1800-833-9020."),
    ("1800-833-9020।", "1800-833-9020 ।"), ("4.3 hafte", "4.3 hafte"), ("20.11.2026 ko", "20.11.2026 ko"),
    ("1. Naam\n2. Pata", "1. Naam\n2. Pata"),
])
def test_sep(text, want):
    assert textsep.sep(text) == want and textsep.sep(want) == want


def test_the_february_bill_has_no_number_joined_to_a_danda(cl):
    out = play(cl, "hi", ["February 2026 mein kaam kiya, hafte mein 5 din", "mahine ke 10,000", "2000 advance liya",
                          "kuch nahi mila", "haan", "haan"])
    assert out[-1]["case_data"]["outstanding"] == 8000
    sid = out[-1]["session_id"]
    d = cl.post("/actions", json={"session_id": sid, "actions": ["save", "message", "complaint"]}).get_json()
    page = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    for text in (page, d.get("escalation_draft") or "", drafts.whatsapp_message(out[-1]["case_data"], "hi"),
                 *(r["agent_text"] for r in out)):
        assert not JOINED.search(re.sub(r"(?s)<(script|style).*?</\1>", "", text)), JOINED.search(text)
    assert "₹8,000 ।" in page or "₹8,000 ।" in page


# ---------- the amount to claim: one highlighted bar, and one bold WhatsApp line ----------
import urllib.parse  # noqa: E402


def test_the_claim_bar_and_the_one_bold_whatsapp_line(cl):
    out = play(cl, "hi", ["February 2026 mein kaam kiya, hafte mein 5 din", "mahine ke 10,000", "2000 advance liya",
                          "kuch nahi mila", "haan", "haan"])
    case = out[-1]["case_data"]
    assert case["claim"]["line"] == "बाकी ₹8,000 — यह आपको मैनेजर से माँगना है।" and case["claim"]["amount"] == "₹8,000" and case["claim"]["label"] == "बाकी"
    assert drafts.claim(case, "en-mix")["line"] == "Outstanding ₹8,000 — this is what you ask the contractor for."
    assert drafts.claim({**case, "outstanding": 0}, "hi") is None
    d = cl.post("/actions", json={"session_id": out[-1]["session_id"], "actions": ["save", "message"]}).get_json()
    text = urllib.parse.unquote(d["whatsapp_url"].split("text=", 1)[1])
    assert [x for x in text.split("\n") if "*" in x] == ["*बाकी: ₹8,000*"]
    page = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    assert 'id="case-claim"' in page and "मैनेजर से माँगना" in page


# ---------- a weekly wage: never labelled monthly, and the worker's dates decide the weeks ----------

def test_a_weekly_wage_line_is_never_called_monthly():
    case = {"wage_unit": "week", "period_breakdown": [{"month": 11, "year": 2026, "days": None, "amount": 10000, "unit": "week"}]}
    assert bill_dates.breakdown_lines(case, "hi") == ["नवंबर 2026: हफ़्ते की मज़दूरी ₹10,000"]
    assert bill_dates.breakdown_lines(case, "en") == ["November 2026: weekly wage ₹10,000"]
    old = {"wage_unit": "week", "period_breakdown": [{"month": 11, "year": 2026, "days": None, "amount": 10000}]}   # saved before
    assert bill_dates.breakdown_lines(old, "hi") == ["नवंबर 2026: हफ़्ते की मज़दूरी ₹10,000"]
    monthly = {"wage_unit": "month", "period_breakdown": [{"month": 11, "year": 2026, "days": None, "amount": 10000}]}
    assert bill_dates.breakdown_lines(monthly, "hi") == ["नवंबर 2026: महीने की मज़दूरी ₹10,000"]


@pytest.mark.parametrize("lang,yes", [("hi", "haan"), ("en-mix", "yes")])
def test_a_weekly_wage_over_dates_that_are_not_whole_weeks_is_paid_by_the_day(cl, lang, yes):
    # 5-20 November, 4 days a week: about 9 days; ₹10,000 a week ÷ 4 = ₹2,500 a day, said aloud, not "one week"
    out = play(cl, lang, [DATES, "maine har hafte chaar din kaam kiya.", "kuch total 10,000 nakki hua tha.",
                          "ji, ₹2,000 advance bhej dein.", "hafte ka", "kuch nahi mila", yes])
    said = next(r["speak_text"] for r in out if "2500" in r["speak_text"])
    assert ("10000 हफ़्ते के, हफ़्ते में 4 दिन: रोज़ के 2500" in said) if lang == "hi" else ("10000 a week, 4 days a week: 2500 a day" in said)
    case = out[-1]["case_data"]
    assert (case["expected"], case["outstanding"]) == (22500, 20500)
    assert (case["work_start"], case["work_end"]) == ("2026-11-05", "2026-11-20")


@pytest.mark.parametrize("dates,owed", [("1 July se 14 July tak kaam kiya", 10000), ("1 July se 7 July tak kaam kiya", 5000)])
def test_whole_weeks_of_dates_keep_the_weekly_wage(cl, dates, owed):
    case = play(cl, "hi", [dates, "sab saat din", "hafte ke 5000", "advance nahi", "kuch nahi mila", "haan"])[-1]["case_data"]
    assert case["outstanding"] == owed


def test_the_wage_label_comes_from_wage_unit_and_never_guesses():
    line = lambda unit, key: bill_dates.breakdown_lines(
        {"wage_unit": unit, "period_breakdown": [{"month": 11, "year": 2026, "days": None, "amount": 10000}]}, key)[0]
    assert line("week", "hi") == "नवंबर 2026: हफ़्ते की मज़दूरी ₹10,000" and "महीने" not in line("week", "hi")
    assert line("week", "en") == "November 2026: weekly wage ₹10,000"
    assert line("month", "hi") == "नवंबर 2026: महीने की मज़दूरी ₹10,000"
    assert line("day", "hi") == "नवंबर 2026: रोज़ की मज़दूरी ₹10,000"
    assert line(None, "hi") == "नवंबर 2026: मज़दूरी ₹10,000" and line(None, "en") == "November 2026: wage ₹10,000"
    assert (bill_dates.wage_label("week", "mr"), bill_dates.wage_label("week", "gu")) == ("आठवड्याची मजुरी", "અઠવાડિયાની મજૂરી")
    assert bill_dates.wage_label("week", "bn") == "हफ़्ते की मज़दूरी"        # the beta five: Hindi
