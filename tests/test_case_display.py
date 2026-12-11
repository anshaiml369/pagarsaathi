"""/case/<ref> shows the wage the way the worker stated it: per day, per week or per month.
A monthly case never shows "Days 1" or "Rate ₹10,000"."""
import sqlite3

import pytest

import app as app_module
import database

MONTHLY = ["My problem is about my monthly income.", "I worked 5 days every week this month.", "February.",
           "₹10,000 monthly.", "₹2,000 advance, nothing else.", "Yes."]
WEEKLY = ["This week I worked 6 days.", "They pay me ₹5,000 a week.", "No advance.", "Nothing received.", "Yes."]
DAILY = ["I worked 6 days.", "700 per day.", "No advance.", "Nothing received.", "Yes."]
COMPOUND = ["This week I worked 6 days.", "They pay me ₹5,000 a week.",
            "I also did 7 hours of overtime at ₹500 per hour.", "I took ₹3,000 advance. I got nothing else."]


@pytest.fixture()
def cl(monkeypatch):
    import agent_llm
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def saved_page(cl, lines, lang="en-mix"):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid = r["session_id"]
    pending = list(lines)
    for _ in range(12):                    # each line once; one "No, nothing else." / "Yes." if asked
        if r.get("state") == "ASK_SEND":
            break
        text = pending.pop(0) if pending else ("Yes." if r.get("state") == "CONFIRM" else "No, nothing else.")
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    assert r["state"] == "ASK_SEND", r["agent_text"]
    d = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    page = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    return database.get_case(sid), page


def test_monthly_case_page_shows_the_monthly_wage_not_days_and_rate(cl):
    row, page = saved_page(cl, MONTHLY)
    assert (row["wage_unit"], row["wage_amount"], row["dispute_scope"], row["dispute_month"]) == ("month", 10000, "month", 2)
    assert "Month: February · Monthly wage: ₹10,000" in page
    assert "Monthly wage ₹10,000 − Advance ₹2,000 − Received ₹0 = Outstanding ₹8,000" in page
    assert "Monthly wage: ₹10,000" in page and "Outstanding ₹8,000" in page
    assert "Rate ₹10,000" not in page and "Days 1" not in page and "Days: 1" not in page
    assert "/day" not in page and "385" not in page


def test_week_case_page_shows_the_weekly_wage(cl):
    row, page = saved_page(cl, WEEKLY)
    assert (row["wage_unit"], row["wage_amount"], row["dispute_scope"]) == ("week", 5000, "week")
    assert "Weeks: 1 · Rate: ₹5,000/week" in page and "Weekly wage ₹5,000" in page
    assert f"Outstanding ₹{row['outstanding']:,}" in page


def test_day_case_page_shows_the_daily_rate(cl):
    row, page = saved_page(cl, DAILY)
    assert (row["wage_unit"], row["dispute_scope"]) == ("day", "day")
    assert "Days: 6 · Rate: ₹700/day" in page and "₹4,200" in page


def test_compound_overtime_case_page_shows_5500_and_the_breakdown(cl):
    row, page = saved_page(cl, COMPOUND)
    assert row["outstanding"] == 5500 and row["wage_unit"] == "week"
    assert ("Weekly wage ₹5,000 + Overtime: 7 hrs × ₹500 = ₹3,500 = Earned ₹8,500 "
            "− Advance ₹3,000 − Received ₹0 = Outstanding ₹5,500") in page
    assert "₹833" not in page and "4,998" not in page and "5,498" not in page   # a full week is never split into days


def test_hindi_monthly_case_page_is_in_hindi(cl):
    _, page = saved_page(cl, ["Mahine ki kamai ka masla hai.", "Is mahine hafte mein 5 din kaam kiya.", "February.",
                              "10,000 mahina.", "2,000 advance, aur kuch nahi.", "Haan."], lang="hi")
    assert "महीना: फ़रवरी · महीने की मज़दूरी: ₹10,000" in page and "बाकी ₹8,000" in page


def test_migration_adds_the_columns_once_and_old_rows_read_as_day(tmp_path, monkeypatch):
    path = str(tmp_path / "old.db")
    with sqlite3.connect(path) as conn:                       # a database from before the columns
        conn.execute(database.SCHEMA)
        conn.execute("INSERT INTO wage_cases (session_id, days, rate, advance, payments, expected, received, "
                     "outstanding, created_at) VALUES ('old', 130, 700, 0, 90300, 91000, 90300, 700, '2026-11-01')")
    monkeypatch.setattr(database, "DB_PATH", path)
    database.init_db()
    database.init_db()                                        # twice: the guard skips existing columns
    cols = [r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(wage_cases)")]
    assert all(cols.count(c) == 1 for c in ("wage_unit", "wage_amount", "dispute_scope"))
    row = database.get_case("old")
    assert (row["wage_unit"], row["dispute_scope"], row["wage_amount"]) == ("day", "day", 700)
