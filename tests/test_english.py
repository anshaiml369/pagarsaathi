"""English (app code en-mix): every fixed string is Latin with no Devanagari or Gujarati, first-message
detection picks English only on clear English, and A1 reaches ₹700 on the rules path in English."""
import pytest

import i18n
import language
from test_gujarati import DEV, GU, has, page_strings

ENGLISH_A1 = ["I worked 5-6 months, 5 days a week.", "I don't know the dates.", "I don't know.", "700 per day.", "No advance.", "90,300 received.", "Yes."]


def latin_ok(text):
    return any("a" <= ch.lower() <= "z" for ch in text) and not has(text, DEV) and not has(text, GU)


def english_server_strings():
    table = [v[0] for v in i18n._table("en-mix").values()]
    f = {"days": 130, "rate": 700, "advance": 500, "payments": 90300}
    rb = i18n.readback_en(f, True, {"overtime_hours": 2, "overtime_rate": 100, "deductions": 50})
    case = {"expected": 91000, "advance": 0, "payments": 90300, "received": 90300, "outstanding": 700}
    w = i18n._W["en-mix"]
    templates = [w[k] for k in ("freq", "both", "month_only", "week_only", "period_only", "rate_month",
                                "rate_week", "rate_trip", "generic")] + list(w["rate"].values()) + \
        list(w["said"].values()) + list(w["also"].values())
    return table + [rb[0], i18n.result_en(case)[0],
                    i18n.result_en({**case, "received": 0, "outstanding": 0})[0]] + templates


def test_english_server_strings_are_latin_only():
    bad = [s for s in english_server_strings() if not latin_ok(s)]
    assert not bad, bad


def test_every_hindi_fixed_line_has_an_english_line():
    assert set(i18n._table("en-mix")) == set(i18n._table("mr"))


def test_english_page_labels_are_latin_only_and_complete():
    en, hi = page_strings("en"), page_strings("hi")
    assert set(hi) - set(en) == set(), sorted(set(hi) - set(en))
    bad = {k: v for k, v in en.items() if v and not latin_ok(v)}
    assert not bad, bad
    assert "Bolo" not in en["bolo_word"] + en["idle"]


def test_the_check_catches_devanagari_in_english():
    assert not latin_ok("Total earned 91000 रुपये.")
    assert latin_ok("Total earned 91000 rupees.")


@pytest.mark.parametrize("text,code", [
    ("I worked 5-6 months, 5 days a week.", "en-mix"),
    ("I worked 6 days and received 3000", "en-mix"),
    ("maine 6 din kaam kiya", "hi"),          # Hinglish stays Hindi
    ("advance nahi mila", "hi"),
    ("700", "hi"),                            # ambiguous: Hindi
    ("ok", "hi"),
])
def test_first_message_detection(text, code):
    assert language.choose(text) == code


@pytest.fixture()
def cl(tmp_path, monkeypatch):
    import agent_llm
    import app as app_module
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    monkeypatch.setattr(app_module, "E2E_CODES", {"hi", "mr", "gu", "en-mix"})
    database.init_db()
    return app_module.app.test_client()


def test_english_a1_reaches_700_on_the_rules_path(cl):
    r = cl.post("/turn", json={"language": "en-mix"}).get_json()
    agent, sid = [r["agent_text"]], r["session_id"]
    for text in ENGLISH_A1:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        agent.append(r["agent_text"])
    assert r["case_data"]["outstanding"] == 700 and r["case_data"]["days"] == 130, agent
    assert all(latin_ok(a) for a in agent), agent
    assert r["language"] == "en-mix"


# ---------- BUG 2: a full English session, to the closing line, is Latin only ----------

def test_full_english_session_to_the_closing_line_is_latin_only(cl):
    r = cl.post("/turn", json={"language": "en-mix"}).get_json()
    lines, sid = [r["agent_text"]], r["session_id"]
    for text in ENGLISH_A1 + ["Do three of them"]:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        lines.append(r["agent_text"])
    d = cl.post("/actions", json={"session_id": sid, "actions": r["actions_checked"]}).get_json()
    lines += [x["status"] for x in d["results"]] + [d["closing"]]
    assert d["closing"] == "Thank you. All three actions are done."
    bad = [x for x in lines if has(x, DEV) or has(x, GU)]
    assert not bad, bad
    assert all(language.hinglish_words(x) < 2 for x in lines), lines


@pytest.mark.parametrize("lang,want", [("hi", "धन्यवाद. तीनों काम हो गए."), ("mr", "धन्यवाद. तीनही कामं झाली."),
                                       ("gu", "આભાર. ત્રણેય કામ થઈ ગયાં."), ("en-mix", "Thank you. All three actions are done.")])
def test_closing_line_in_each_language(lang, want):
    assert i18n.closing_line(["save", "message", "complaint"], ["save", "message", "complaint"], lang) == want


def test_a_hinglish_policy_line_never_reaches_an_english_worker():
    import conversation as c
    s = {"language": "en-mix", "language_locked": True}
    assert language.hinglish_words("Agar aapko aage bhi madad chahiye to batayega.") >= 2
    line, lang = c._mix(s, ("Agar aapko aage bhi madad chahiye to batayega. ",) * 2, c.STATES[c.ASK_SEND]["simpler"])
    assert "madad" not in line[0] and line[0] == "Which ones — message, complaint, save, or all three?"
