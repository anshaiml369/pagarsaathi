"""Gujarati and Marathi: every fixed string is in the language's own script, and the A1 case reaches
₹700 on the rules path with every agent line in that script.

The Gujarati check is the one that catches the real failure mode: a "Gujarati" line that is
actually Hindi in Devanagari must fail (Gujarati block U+0A80-U+0AFF, no U+0900-U+097F)."""
import re
from pathlib import Path

import pytest

import i18n

ROOT = Path(__file__).resolve().parent.parent
GU = ("઀", "૿")
DEV = ("ऀ", "ॿ")


def has(text, rng):
    return any(rng[0] <= ch <= rng[1] for ch in text)


def gujarati_ok(text):
    return has(text, GU) and not has(text, DEV)


def server_strings(lang):
    table = [v[0] for v in i18n._table(lang).values()]
    f = {"days": 130, "rate": 700, "advance": 500, "payments": 90300}
    rb = (i18n.readback_gu if lang == "gu" else i18n.readback_mr)(f, True, {"overtime_hours": 2, "overtime_rate": 100,
                                                                              "deductions": 50})
    case = {"expected": 91000, "advance": 0, "payments": 90300, "received": 90300, "outstanding": 700}
    res = (i18n.result_gu if lang == "gu" else i18n.result_mr)(case)
    nodue = (i18n.result_gu if lang == "gu" else i18n.result_mr)({**case, "received": 0, "outstanding": 0})
    w = i18n._W[lang]
    templates = [w[k] for k in ("freq", "both", "month_only", "week_only", "period_only", "rate_month",
                                "rate_week", "rate_trip", "generic")] + list(w["rate"].values()) + \
        list(w["said"].values()) + list(w["also"].values())
    return table + [rb[0], res[0], nodue[0]] + templates


def page_strings(lang):
    js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    block = re.search(r"\n    " + lang + r": \{(.*?)\n    \w[\w-]*: \{", js, re.S).group(1)
    pairs = re.findall(r"""(\w+): (?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")""", block)
    return {k: a or b for k, a, b in pairs}


def test_gujarati_server_strings_are_gujarati_script():
    bad = [s for s in server_strings("gu") if not gujarati_ok(s)]
    assert not bad, bad


def test_gujarati_page_labels_are_gujarati_script():
    labels = page_strings("gu")
    assert len(labels) >= 40
    bad = {k: v for k, v in labels.items() if v and not gujarati_ok(v)}
    assert not bad, bad


def test_the_check_catches_hindi_posing_as_gujarati():
    assert not gujarati_ok("रोज की मजदूरी कितनी तय हुई थी?")
    assert not gujarati_ok("Roz ki mazdoori kitni thi?")
    assert gujarati_ok("મજૂરી કેવી રીતે નક્કી થઈ હતી — મહિનાની, અઠવાડિયાની, કે રોજની?")


def test_marathi_strings_are_devanagari():
    bad = [s for s in server_strings("mr") if not has(s, DEV)]
    assert not bad, bad
    labels = {k: v for k, v in page_strings("mr").items() if v and not has(v, DEV)}
    assert not labels, labels


@pytest.fixture()
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    import agent_llm
    import app as app_module
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu"})
    database.init_db()
    return app_module.app.test_client()


A1 = {
    "gu": (GU, ["મારા પગાર પૂરા મળ્યા નથી.", "લગભગ 5-6 મહિના, અઠવાડિયે 5 દિવસ કામ કર્યું.", "ખબર નથી", "ખબર નથી", "હા", "રોજ 700",
                "એડવાન્સ નહીં", "90,300 મળ્યા", "હા"]),
    "mr": (DEV, ["मला पूर्ण पैसे मिळाले नाहीत.", "साधारण 5-6 महिने, आठवड्यात 5 दिवस काम केलं.", "माहीत नाही", "माहीत नाही", "हो", "रोज 700",
                 "ॲडव्हान्स नाही", "90,300 मिळाले", "हो"]),
}


A1["gu-words"] = (GU, ["મારા પગાર પૂરા મળ્યા નથી.", "લગભગ પાંચ-છ મહિના, અઠવાડિયે પાંચ દિવસ કામ કર્યું.", "ખબર નથી", "ખબર નથી", "રોજ 700",
                       "એડવાન્સ નહીં", "90,300 મળ્યા", "હા"])          # the exact live lines (Phase 58)
A1["mr-words"] = (DEV, ["मला पूर्ण पैसे मिळाले नाहीत.", "साधारण पाच-सहा महिने, आठवड्यात पाच दिवस काम केलं.", "माहीत नाही", "माहीत नाही", "रोज 700",
                        "अ‍ॅडव्हान्स नाही", "90,300 मिळाले", "हो"])


@pytest.mark.parametrize("lang", ["gu", "mr", "gu-words", "mr-words"])
def test_a1_reaches_700_in_the_language_on_the_rules_path(cl, lang):
    rng, lines = A1[lang]
    lang = lang.split("-")[0]
    r = cl.post("/turn", json={"language": lang}).get_json()
    agent, sid = [r["agent_text"]], r["session_id"]
    for text in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        agent.append(r["agent_text"])
    assert r["case_data"]["outstanding"] == 700 and r["case_data"]["days"] == 130
    assert all(has(a, rng) for a in agent), [a for a in agent if not has(a, rng)]
    assert any("130" in a for a in agent[:6])     # the derived days were said and asked (after the two date questions)


def test_gujarati_yes_no_and_detection():
    from hinglish_numbers import parse_yes_no
    import language
    assert parse_yes_no("હા") is True and parse_yes_no("ના") is False
    assert language.choose("મારા પગાર પૂરા મળ્યા નથી, મેં છ દિવસ કામ કર્યું") == "gu"


@pytest.mark.parametrize("lang", ["gu", "mr"])
def test_the_button_word_is_translated(lang):
    labels = page_strings(lang)
    assert labels["bolo_word"] and "Bolo" not in labels["bolo_word"] + labels["idle"]
