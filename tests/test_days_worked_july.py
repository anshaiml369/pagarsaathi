"""THE JULY DAYS-WORKED BUG, end to end on the rules path.

Live transcript: "maine ek july se 20 july tak kam kiya", "rate kuch 2000 rupoaye tha mahine ka",
"5000rs advance liye th" was answered with a weekday question, the monthly wage read as a daily one, and
₹24,000 / ₹19,000 owed. The app must ask HOW MANY days were worked in the range, keep ₹2,000 a month monthly,
warn that the advance is bigger than the earnings, and settle at ₹1,200 earned, ₹0 owed, ₹3,800 advance excess.
"""
import agent_llm
import app as app_module
import conversation as c
import drafts
import pytest

LINES = ["hi mujhe is mahine ka pagar nahi mil hai", "maine ek july se 20 july tak kam kiya",
         "rate kuch 2000 rupoaye tha mahine ka", "5000rs advance liye th", "12 din", "kuch nahi mila", "haan"]


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def talk(cl, lines, lang="hi"):
    """Every line once; returns (session_id, replies)."""
    sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    out = []
    for text in lines:
        out.append(cl.post("/turn", json={"session_id": sid, "text": text}).get_json())
    return sid, out


def said(out):
    return [r["agent_text"].replace("\xa0", "") for r in out]


def test_the_july_case_asks_how_many_days_not_which_weekdays(cl):
    sid, out = talk(cl, LINES)
    texts = said(out)
    assert "कितने दिन" in texts[1] and "कौन-से दिन" not in texts[1] and "सोमवार" not in texts[1]
    assert "महीने की मज़दूरी ₹2,000" in texts[2] and "77" not in texts[2]      # monthly, never the daily split
    assert "₹5,000" in texts[5] and "₹1,200" in texts[5] and "ज़्यादा" in texts[5]   # warned before the read-back
    assert "₹2,000 ÷ 20 × 12 = ₹1,200" in texts[6] and "बाकी ₹0" in texts[6] and "₹3,800" in texts[6]


def test_the_july_case_settles_at_1200_earned_and_no_money_owed(cl):
    sid, out = talk(cl, LINES + ["haan"])
    case = out[-1]["case_data"]
    assert (case["expected"], case["advance"], case["received"], case["outstanding"]) == (1200, 5000, 5000, 0)
    assert (case["wage_unit"], case["days_worked"], case["agreed_days"]) == ("month", 12, 20)
    everything = " ".join(said(out)) + " " + str(case) + " " + str(case.get("bill_dates"))
    assert "924" not in everything and "23" not in everything          # not 12 × ₹77, not July's 23 weekdays
    assert "जुलाई 2026: 20 दिन काम" not in everything                   # 20 days was never claimed


def test_the_bill_complaint_and_whatsapp_carry_the_same_four_lines(cl):
    sid, out = talk(cl, LINES + ["haan"])
    case = out[-1]["case_data"]
    assert case["bill_dates"] == [
        "काम की तारीख़: 1 जुलाई 2026 से 20 जुलाई 2026 तक",
        "आपने 12 दिन काम किया (जैसा आपने बताया)",
        "₹2,000 ÷ 20 × 12 = ₹1,200",
        "एडवांस ₹5,000 − कमाई ₹1,200 = बाकी ₹0, एडवांस ₹3,800 ज़्यादा"]
    whatsapp = drafts.whatsapp_message(case, "hi")
    assert "1 जुलाई 2026 से 20 जुलाई 2026 तक" in whatsapp and "₹2,000 ÷ 20 × 12 = ₹1,200" in whatsapp
    assert "आपने 12 दिन काम किया (जैसा आपने बताया)" in whatsapp and "एडवांस कमाई से ₹3,800 ज़्यादा है।" in whatsapp
    assert "₹2,000 ÷ 20 × 12 = ₹1,200" in drafts.case_lines(case, "hi")[1]
    done = cl.post("/actions", json={"session_id": sid, "actions": ["save", "complaint"]}).get_json()
    page = cl.get(f"/case/{done['reference_id']}").get_data(as_text=True)
    for line in case["bill_dates"]:
        assert line in page
    assert "20 दिन काम" not in page
    for line in case["bill_dates"][:3]:
        assert line in done["escalation_draft"]


def test_the_advance_warning_blocks_the_read_back_and_no_opens_the_edit_panel(cl):
    _, out = talk(cl, LINES[:6])
    warning = said(out)[5]
    assert warning.endswith("सही है?") and "₹5,000" in warning and "₹1,200" in warning   # the warning is the question
    assert out[5]["state"] == c.ASK_PAYMENTS                                   # not yet at the read-back
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    for text in LINES[:6]:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    r = cl.post("/turn", json={"session_id": sid, "text": "nahi"}).get_json()
    assert r["edit_open"] is True and r["state"] == c.CONFIRM                  # "no": no silent override
    assert r["case_data"] is None                                              # nothing was calculated


def test_two_pata_nahi_simpler_words_then_the_calendar_days_with_a_yes(cl):
    sid, out = talk(cl, ["kuch mahine kaam kiya", "1 se 14 July 2026", "pata nahi", "pata nahi"])
    texts = said(out)
    assert "कुल कितने दिन" in texts[2]                        # asked once more, in simpler words
    assert "14 दिन मान रहा हूँ" in texts[3] and texts[3].endswith("सही है?")
    assert "days" not in (out[3].get("facts") or {})          # the calendar count is not a fact before the yes
    r = cl.post("/turn", json={"session_id": sid, "text": "haan"}).get_json()
    assert r["facts"]["days"] == 14                           # 1–14 July: the range's calendar days
