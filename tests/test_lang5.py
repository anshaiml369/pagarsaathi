"""Bengali, Kannada, Punjabi, Tamil, Telugu (lang5/): every fixed line in the language's own script, the compound case to
₹5,498 on the built-in rules, and the picker at nine. The lines were written by the build; no native speaker has checked
them, and no live LLM conversation has run in these five."""
import re

import pytest

import lang5
import lock

RANGE = {c: lang5.T[c]["range"] for c in lang5.CODES}
DEVANAGARI = re.compile("[\u0900-\u0963\u0966-\u097F]")        # the danda "।" is Bengali and Punjabi punctuation too
PLACEHOLDER = re.compile(r"\{\w*\}|<[^>]+>|\bUPI\b|\bSHA-256\b")     # names, like WhatsApp


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from strings(v)


def has_script(text, code):
    lo, hi = RANGE[code]
    return any(lo <= ch <= hi for ch in text)


@pytest.mark.parametrize("code", lang5.CODES)
def test_every_line_is_in_its_own_script(code):
    t = {k: v for k, v in lang5.T[code].items() if k not in ("words", "range", "name")}
    bad = []
    for s in strings(t):
        bare = PLACEHOLDER.sub("", s)
        if not re.search(r"[^\W\d_]", bare):                # numbers, "₹", "WhatsApp" alone: nothing to check
            continue
        if not has_script(bare, code) and bare.strip() not in ("WhatsApp",):
            bad.append(s)
        elif DEVANAGARI.search(bare):
            bad.append(s)
        elif lock.violates(bare, code):
            bad.append(s)
    assert not bad, bad[:5]


def page_keys(lang):
    js = open("static/app.js", encoding="utf-8").read()
    block = re.search(r"\n    %s: \{(.*?)\n    \w+: \{" % lang, js, re.S).group(1)
    extra = re.search(r"Object\.assign\(UI\.%s, \{(.*?)\}\);" % lang, js, re.S).group(1)
    return {k for k, *_ in re.findall(r"(\w+): (?:'((?:[^'\\]|\\.)*)'|\"([^\"]*)\")", block + extra)}


@pytest.mark.parametrize("code", lang5.CODES)
def test_the_page_has_every_label(code):
    assert set(lang5.T[code]["ui"]) == page_keys("hi")


@pytest.mark.parametrize("code", lang5.CODES)
def test_the_same_keys_as_marathi_and_gujarati(code):
    import drafts
    import i18n
    t = lang5.T[code]
    assert set(t["page"]) == set(drafts.PAGE["gu"]) and set(t["message"]) == set(drafts.MESSAGE["gu"])
    assert set(t["case_lines"]) == set(drafts.CASE_LINES["gu"]) and len(t["office"]) == len(drafts.OFFICE["gu"])
    assert set(t["W"]) == set(i18n._W["gu"]) and set(t["monthly"]) == set(i18n._MONTHLY["gu"])
    assert len(t["more"]) == len(i18n._MORE) and len(t["months"]) == 12


COMPOUND = {
    "bn": ["এই সপ্তাহে আমি 6 দিন কাজ করেছি।", "সপ্তাহে 5000 টাকা পাই।", "7 ঘণ্টা ওভারটাইম করেছি, ঘণ্টায় 500 টাকা।",
           "3000 টাকা অ্যাডভান্স নিয়েছিলাম, আর কিছু পাইনি।", "হ্যাঁ"],
    "ta": ["இந்த வாரம் 6 நாள் வேலை செய்தேன்.", "வாரத்துக்கு 5000 ரூபாய் கிடைக்கும்.", "7 மணி நேரம் ஓவர்டைம் செய்தேன், மணிக்கு 500 ரூபாய்.",
           "3000 ரூபாய் அட்வான்ஸ் வாங்கினேன், வேறு எதுவும் கிடைக்கவில்லை.", "ஆம்"],
    "te": ["ఈ వారం నేను 6 రోజులు పని చేశాను.", "వారానికి 5000 రూపాయలు వస్తాయి.", "7 గంటలు ఓవర్‌టైమ్ చేశాను, గంటకు 500 రూపాయలు.",
           "3000 రూపాయలు అడ్వాన్స్ తీసుకున్నాను, ఇంకేమీ రాలేదు.", "అవును"],
    "kn": ["ಈ ವಾರ ನಾನು 6 ದಿನ ಕೆಲಸ ಮಾಡಿದೆ.", "ವಾರಕ್ಕೆ 5000 ರೂಪಾಯಿ ಸಿಗುತ್ತದೆ.", "7 ಗಂಟೆ ಓವರ್‌ಟೈಮ್ ಮಾಡಿದೆ, ಗಂಟೆಗೆ 500 ರೂಪಾಯಿ.",
           "3000 ರೂಪಾಯಿ ಅಡ್ವಾನ್ಸ್ ತೆಗೆದುಕೊಂಡಿದ್ದೆ, ಬೇರೆ ಏನೂ ಸಿಕ್ಕಿಲ್ಲ.", "ಹೌದು"],
    "pa": ["ਇਸ ਹਫ਼ਤੇ ਮੈਂ 6 ਦਿਨ ਕੰਮ ਕੀਤਾ।", "ਹਫ਼ਤੇ ਦੇ 5000 ਰੁਪਏ ਮਿਲਦੇ ਹਨ।", "7 ਘੰਟੇ ਓਵਰਟਾਈਮ ਕੀਤਾ, 500 ਰੁਪਏ ਘੰਟਾ।",
           "3000 ਰੁਪਏ ਐਡਵਾਂਸ ਲਿਆ ਸੀ, ਹੋਰ ਕੁਝ ਨਹੀਂ ਮਿਲਿਆ।", "ਹਾਂ"],
}


@pytest.fixture
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    import agent_llm
    import app as A
    monkeypatch.setattr(A, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    database.init_db()
    return A.app.test_client()


def converse(cl, code, lines):
    r = cl.post("/turn", json={"language": code}).get_json()
    sid, agent = r["session_id"], [r["agent_text"]]
    for text in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
        agent.append(r["agent_text"])
    return sid, r, agent


@pytest.mark.parametrize("code", lang5.CODES)
def test_the_compound_case_on_the_rules_path(cl, code):
    sid, r, agent = converse(cl, code, COMPOUND[code])
    assert r["case_data"]["outstanding"] == 5498 and r["state"] == "ASK_SEND"
    assert all(has_script(a, code) and not lock.violates(a, code) and not DEVANAGARI.search(a) for a in agent), agent
    assert "5498" in agent[-1] and "833" in " ".join(agent)                    # the derived daily rate was said and asked


@pytest.mark.parametrize("code", lang5.CODES)
def test_the_three_actions_and_the_saved_case_page(cl, code):
    sid, r, _ = converse(cl, code, COMPOUND[code])
    done = cl.post("/actions", json={"session_id": sid, "actions": ["save", "message", "complaint"]}).get_json()
    words = " ".join(str(v) for v in done.values())
    assert has_script(words, code) and not DEVANAGARI.search(words)
    ref = cl.get(f"/state?session_id={sid}").get_json().get("reference_id") or done.get("reference_id")
    page = cl.get(f"/case/{ref}").get_data(as_text=True)
    assert lang5.T[code]["page"]["calc"] in page and "5,498" in page


@pytest.mark.parametrize("code", lang5.CODES)
def test_a_promise_gives_a_calendar_date(cl, code):
    sid, r, _ = converse(cl, code, COMPOUND[code])
    cl.post("/actions", json={"session_id": sid, "actions": ["save"]})
    promise = {"bn": "ম্যানেজার বলেছে কাল দেবে", "ta": "மேனேஜர் நாளை தருவதாகச் சொன்னார்", "te": "మేనేజర్ రేపు ఇస్తానని చెప్పారు",
               "kn": "ಮ್ಯಾನೇಜರ್ ನಾಳೆ ಕೊಡುತ್ತೇನೆ ಎಂದರು", "pa": "ਮੈਨੇਜਰ ਨੇ ਕਿਹਾ ਕੱਲ੍ਹ ਦੇਵੇਗਾ"}[code]
    r = cl.post("/turn", json={"session_id": sid, "text": promise}).get_json()
    assert r.get("calendar") and has_script(r["agent_text"], code)


@pytest.mark.parametrize("code,font", [("bn", "NotoSansBengali"), ("pa", "NotoSansGurmukhi"), ("ta", "NotoSansTamil"),
                                       ("te", "NotoSansTelugu"), ("kn", "NotoSansKannada")])
def test_the_pdf_has_a_font_for_each_script(code, font):
    import case_pdf
    line = lang5.T[code]["lines"]["GREETING"] + " ₹5,498"
    html = case_pdf.markup(line)
    import html as H
    shown = H.unescape(re.sub(r"<[^>]+>", "", html)).replace("\u2009", "")      # a thin space where a word changes font
    assert f'name="{font}"' in html and 'name="NotoSansPlain"' in html and shown == line.replace("\u200c", "").replace("\u200d", "")
    assert "PagarSaathi" in html and "5,498" in html


def test_the_picker_offers_nine_with_native_names(cl):
    import app as A
    page = cl.get("/").get_data(as_text=True)
    names = re.findall(r'class="lang-pick" data-lang="[^"]+">([^<]+)<', page)
    assert names == ["हिन्दी", "English", "मराठी", "ગુજરાતી", "বাংলা", "ಕನ್ನಡ", "ਪੰਜਾਬੀ", "தமிழ்", "తెలుగు"]
    assert "9 भाषाएँ" in page and "9 languages" in page and "9 மொழிகள்" in page
    h = cl.get("/health").get_json()
    assert h["languages_verified"] == 9 and h["languages_supported"] == 11 and len(A.OFFERED) == 9


def test_detection_and_yes_no_in_the_five():
    import language
    from hinglish_numbers import parse_amounts, parse_yes_no
    for code, yes, no in (("bn", "হ্যাঁ", "না"), ("ta", "ஆம்", "இல்லை"), ("te", "అవును", "లేదు"), ("kn", "ಹೌದು", "ಇಲ್ಲ"), ("pa", "ਹਾਂ", "ਨਹੀਂ")):
        assert parse_yes_no(yes) is True and parse_yes_no(no) is False
        assert language.detect(COMPOUND[code][0])[0] == code
    assert parse_amounts("ஐந்தாயிரம்") == [5000] and parse_amounts("ఐదు వేలు") == [5000] and parse_amounts("ਪੰਜ ਹਜ਼ਾਰ") == [5000]
