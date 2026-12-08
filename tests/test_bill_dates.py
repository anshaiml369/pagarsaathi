"""bill_dates.py: the work period on the bill, a line per month, the payment and summary lines, and the three
calendar uses (§45 filing deadline, §17 due date, follow-up countdown). No date is ever made up."""
from datetime import date

import bill_dates as b
import conversation as c


def run(lang, lines):
    s = c.new_session()
    s["language"] = lang
    for t in lines:
        if s.get("case"):
            break
        c.step(s, t, c.local_extract)
    return s, s["case"]


def test_a1_with_dates_has_six_month_lines_that_add_up():
    s, case = run("hi", ["1 July 2026 se 31 December 2026 tak kaam kiya, hafte mein 5 din, roz 700, advance nahi, 90,300 mila.",
                         "haan", "haan"])
    assert case["outstanding"] == 2100 and case["work_start"] == "2026-07-01" and case["work_end"] == "2026-12-31"
    days = [p["days"] for p in case["period_breakdown"]]
    assert days == [23, 21, 22, 22, 21, 23] and sum(days) == case["days"] == 132
    assert sum(p["amount"] for p in case["period_breakdown"]) == 92400
    lines = b.bill_lines(case, key="roman")
    assert lines[0] == "Kaam ki tareekh: 1 July 2026 se 31 December 2026 tak"
    assert "July 2026: 23 din × ₹700 = ₹16,100" in lines
    assert lines[-2].startswith("Sab payments") and "₹90,300" in lines[-2]
    assert lines[-1].startswith("Kul kamaai ₹92,400 (1 July 2026 se 31 December 2026 tak) − mila ₹90,300 = baaki ₹2,100")
    assert b.complaint_sentence(case, key="roman") == "Yeh raashi 1 July 2026 se 31 December 2026 tak ke kaam ki hai."


def test_a_named_month_gives_one_line():
    s, case = run("hi", ["February 2026, Somvaar se Shukravaar, roz 700, advance nahi, kuch nahi mila.", "haan", "haan"])
    assert case["work_month"] == "2026-02" and case["work_start"] is None
    assert b.breakdown_lines(case, "roman") == ["February 2026: 20 din × ₹700 = ₹14,000"]


def test_no_dates_says_so_and_adds_no_deadline_or_due_date():
    s, case = run("en-mix", ["This week I worked 6 days", "They pay me ₹5,000 a week", "6 days a week normally",
                             "I also did 7 hours of overtime at ₹500 per hour", "I took ₹3,000 advance, I got nothing else", "Yes"])
    assert case["outstanding"] == 5498 and case["period_breakdown"] == [] and case["work_start"] is None
    assert b.period_line(case, "roman") == "Kaam ki tareekh: worker ne exact tareekh nahi batayi"
    assert b.deadline_line(case, "en-mix") is None and b.due_line(case, "en-mix") is None
    assert b.complaint_sentence(case, "en-mix") is None


def test_filing_deadline_is_three_years_from_the_last_day_of_work():
    assert b.filing_deadline({"work_end": "2026-12-31"}) == date(2029, 12, 31)
    assert b.filing_deadline({"work_month": "2026-02"}) == date(2029, 2, 28)
    assert b.filing_deadline({"work_end": "2028-02-29"}) == date(2031, 2, 28)     # a leap day
    assert b.filing_deadline({}) is None


def test_due_date_only_from_the_workers_own_dates():
    assert b.due_date({"wage_unit": "month", "dispute_scope": "month", "work_month": "2026-02"}) == (date(2026, 3, 7), "due_month")
    assert b.due_date({"wage_unit": "month", "dispute_scope": "month", "work_month": "2026-12"}) == (date(2027, 1, 7), "due_month")
    # 1-5 December 2026, Monday to Friday: the 5th is a Saturday, so the last working day is Friday the 4th
    assert b.due_date({"wage_unit": "week", "work_start": "2026-12-01", "work_end": "2026-12-05",
                       "work_weekdays": [0, 1, 2, 3, 4]}) == (date(2026, 12, 4), "due_week")
    assert b.due_date({"wage_unit": "day", "work_end": "2026-12-31"}) is None      # a daily wage: never assumed
    assert b.due_date({"wage_unit": "week"}) is None


def test_follow_up_countdown_uses_the_stage_two_date():
    log = [{"stage": 2, "at": "2026-12-08T10:00:00+00:00"}]
    assert b.followup_line({}, log, key="roman", today=date(2026, 12, 8)) == "Agla follow-up: 15 December 2026 · 7 din baaki"
    log.append({"stage": 2, "at": "2026-12-08T10:05:00+00:00", "calendar": "2026-12-16"})
    assert b.followup_line({}, log, key="en", today=date(2026, 12, 16)) == "Next follow-up: 16 December 2026 · today"
    assert "2 days ago" in b.followup_line({}, log, key="en", today=date(2026, 12, 18))
    assert b.followup_line({}, [], key="en") is None


def test_beta_languages_get_no_date_lines():
    assert b.bill_lines({"days": 6, "rate": 700}, "ta") == [] and b.key_for("bn") is None


def test_stage_two_says_a_monthly_wage_as_a_monthly_wage():
    import ladder
    full = {"wage_unit": "month", "dispute_scope": "month", "days": 1, "rate": 20000, "wage_amount": 20000,
            "dispute_month": 2, "monthly_wage": 20000, "expected": 20000, "advance": 2000, "payments": 0, "outstanding": 18000}
    text = ladder._facts(full)[1]
    assert text.startswith("Month: February. Monthly wage: ₹20,000. Total earned: ₹20,000.") and "Days worked: 1" not in text
    part = {"wage_unit": "month", "dispute_scope": "month", "days": 20, "rate": 15000, "wage_amount": 15000, "agreed_days": 26,
            "days_worked": 20, "monthly_wage": 15000, "expected": 11538, "advance": 0, "payments": 0, "outstanding": 11538}
    assert "Days worked: 20 of 26 agreed: ₹15,000 ÷ 26 × 20 = ₹11,538." in ladder._facts(part)[1]
    daily = {"days": 6, "rate": 833, "expected": 8498, "advance": 3000, "payments": 0, "outstanding": 5498}
    assert ladder._facts(daily)[1].startswith("Days worked: 6. Daily rate: ₹833.")
