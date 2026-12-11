"""Fifty cases a judge might try, each with a strict pass rule.

Every case must: raise nothing, return HTTP 200 where it calls the app, never ask the same question twice in a row,
never show ₹5,498 (the old full-week rounding error: ₹5,000 / 6 = ₹833, × 6 = ₹4,998), and end at the amount Python
works out. No key and no network: the rules path runs with no model, the tool loop runs with a scripted model
(tests check the loop and its tools, not the model's choices; those were checked with the real model), and every
external service is replaced by a stub that fails the way the real one does.
"""
import hashlib
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent_llm  # noqa: E402
import agent_loop  # noqa: E402
import app  # noqa: E402
import drafts  # noqa: E402
import providers  # noqa: E402
import rag  # noqa: E402
import sarvam_tts  # noqa: E402

OLD = re.compile(r"5,?498|4,?998|8,?498")
PY_ASKS = ("ask_week_days", "ask_dates", "ask_month_days_worked", "ask_work_month", "ask_ot_")
YES = {"hi": "haan", "en-mix": "Yes", "mr": "हो", "gu": "હા"}
NO = {"hi": "nahi", "en-mix": "No.", "mr": "नाही", "gu": "ના"}


@pytest.fixture
def cl(monkeypatch):
    monkeypatch.delenv("AGENT_LOOP", raising=False)
    monkeypatch.setattr(agent_llm, "providers", lambda: [])          # no model: the built-in rules
    monkeypatch.setattr(app, "is_eval_request", lambda: True)        # no voice clips
    return app.app.test_client()


def rules(cl, lang, lines, mode="scripted"):
    """Plays `lines` on the rules path; 'pata nahi' to a date question the lines leave open, yes at a read-back,
    no to 'anything else'. Returns (last reply, every agent line)."""
    r = cl.post("/turn", json={"language": lang, "mode": mode})
    assert r.status_code == 200
    r = r.get_json()
    sid, queue, said = r["session_id"], list(lines), [r["agent_text"]]
    for _ in range(16):
        if (r.get("case_data") or {}).get("outstanding") is not None and r.get("state") in ("ASK_SEND", "DONE"):
            break
        q = str(r.get("qtype") or r.get("action") or "")
        if queue:
            t = queue.pop(0)
        elif q.startswith(PY_ASKS):
            t = "pata nahi"
        elif r.get("state") == "CONFIRM" or r.get("action") == "confirm_derived":
            t = YES[lang]
        elif r.get("state") == "ASK_EXTRAS":
            t = NO[lang]
        else:
            break
        resp = cl.post("/turn", json={"session_id": sid, "text": t, "mode": mode})
        assert resp.status_code == 200, t
        r = resp.get_json()
        said.append(r["agent_text"])
    return r, said


def clean(said):
    """No old rounding error, and never the same line twice in a row."""
    assert not any(OLD.search(s or "") for s in said), said
    assert all(a != b for a, b in zip(said, said[1:])), said


def owed(r):
    return (r.get("case_data") or {}).get("outstanding")


# ---------- A. the full-week case and weekly wages (rules, no model) ----------

COMPOUND = {
    "en-mix": ["This week I worked 6 days", "They pay me ₹5,000 a week", "6 days a week normally",
               "I also did 7 hours of overtime at ₹500 per hour", "I took ₹3,000 advance, I got nothing else"],
    "hi": ["is hafte 6 din kaam kiya", "hafte ke 5000 milte hain", "hafte mein 6 din",
           "7 ghante overtime kiya 500 rupaye ghante", "3000 advance liya, aur kuch nahi mila"],
}
COMPOUND["mr"] = COMPOUND["gu"] = COMPOUND["en-mix"]    # the scripted demo's own lines, in a Marathi / Gujarati session


@pytest.mark.parametrize("lang", ["en-mix", "hi", "mr", "gu"])
def test_01_04_full_week_compound_is_5500_in_four_languages(cl, lang):
    r, said = rules(cl, lang, COMPOUND[lang])
    assert owed(r) == 5500 and r["case_data"]["expected"] == 8500
    clean(said)


def test_05_full_week_without_days_a_week_said_is_still_5500(cl):
    r, said = rules(cl, "en-mix", ["This week I worked 6 days.", "They pay me ₹5,000 a week.",
                                   "I also did 7 hours of overtime at ₹500 per hour.",
                                   "I took ₹3,000 advance. I got nothing else."])
    assert owed(r) == 5500
    clean(said)


def test_06_every_fact_in_one_message(cl):
    r, said = rules(cl, "en-mix", ["This week I worked 6 days, they pay me ₹5,000 a week, 6 days a week, 7 hours "
                                   "overtime at ₹500 per hour, I took ₹3,000 advance and got nothing else"])
    assert owed(r) == 5500
    assert not any("how many days do you work" in s.lower() for s in said), said   # days a week was said: never asked
    assert len(said) == 3, said                                                    # greeting, read-back, result
    clean(said)


def test_06b_every_fact_in_one_hinglish_message(cl):
    r, said = rules(cl, "hi", ["is hafte 6 din kaam kiya, hafte ke 5000, hafte mein 6 din, 7 ghante overtime 500 rupaye "
                               "ghanta, 3000 advance liya aur kuch nahi mila"])
    assert owed(r) == 5500 and len(said) == 3, said
    clean(said)


def test_07_facts_out_of_order_advance_first(cl):
    r, said = rules(cl, "en-mix", ["I took ₹3,000 advance, I got nothing else", "This week I worked 6 days",
                                   "They pay me ₹5,000 a week", "6 days a week normally",
                                   "I also did 7 hours of overtime at ₹500 per hour"])
    assert owed(r) == 5500
    clean(said)


def test_08_two_full_weeks_are_two_weekly_wages(cl):
    r, said = rules(cl, "en-mix", ["I worked 12 days", "They pay me ₹5,000 a week", "6 days a week",
                                   "no advance", "nothing received"])
    assert owed(r) == 10000
    clean(said)


def test_09_weekly_wage_for_the_week(cl):
    r, said = rules(cl, "en-mix", ["weekly wage ₹5,000 this week, no advance, nothing received"])
    assert owed(r) == 5000
    clean(said)


def test_10_a_day_beyond_a_five_day_week_is_asked_not_assumed(cl):
    r, said = rules(cl, "en-mix", ["This week I worked 6 days", "They pay me ₹5,000 a week", "5", "Yes, the same",
                                   "no advance", "nothing received"])
    assert owed(r) == 6000
    assert any("extra day" in s for s in said)
    clean(said)


# ---------- B. daily wages, zero and overpaid ----------

def test_11_hindi_daily_nothing_received(cl):
    r, said = rules(cl, "hi", ["thekedar ne paise nahi diye, 6 din kaam kiya, roz 700, advance nahi", "kuch nahi mila"])
    assert owed(r) == 4200
    clean(said)


def test_12_english_daily_with_advance_and_payment(cl):
    r, said = rules(cl, "en-mix", ["I worked 10 days at ₹500 a day", "₹1,000 advance", "I got ₹2,000 after that"])
    assert owed(r) == 2000
    clean(said)


def test_13_zero_advance_zero_paid_hinglish(cl):
    r, said = rules(cl, "hi", ["8 din kaam, 600 roz, advance nahi, kuch nahi mila"])
    assert owed(r) == 4800
    clean(said)


def test_14_paid_in_full_owes_nothing(cl):
    r, said = rules(cl, "en-mix", ["5 days at ₹700 a day, no advance, I got ₹3,500"])
    assert owed(r) == 0
    clean(said)


def test_15_advance_bigger_than_earnings_owes_nothing(cl):
    r, said = rules(cl, "hi", ["3 din kaam kiya, roz 650, 2000 advance liya, aur kuch nahi mila"])
    assert owed(r) == 0
    clean(said)


# ---------- C. the anchors that must never move ----------

@pytest.mark.parametrize("lang,lines,want", [
    ("en-mix", ["My monthly wage is ₹20,000. I worked the full month.", "₹2,000 advance, nothing else."], 18000),
    ("hi", ["kuch 5-6 mahine, hafte mein 5 din, roz 700, advance nahi, 90,300 mila"], 700),
    ("hi", ["1 July 2026 se 31 December 2026 tak kaam kiya, hafte mein 5 din, roz 700, advance nahi, 90,300 mila."], 2100),
    ("hi", ["maine 5 November se 20 November tak kaam kiya.", "maine har hafte chaar din kaam kiya.",
            "kuch total 10,000 nakki hua tha.", "mahine ka", "advance nahi liya", "kuch nahi mila"], 5294),
    ("en-mix", ["₹700 a month, 3 hours overtime a week at ₹100 per hour, February 2026, no advance, nothing received"],
     1900),
], ids=["16_monthly_18000", "17_a1_fallback_700", "18_a1_dates_2100", "19_rate_dates_5294", "20_feb_overtime_1900"])
def test_16_20_anchors(cl, lang, lines, want):
    r, said = rules(cl, lang, lines)
    assert owed(r) == want
    clean(said)


def test_21_part_month_is_monthly_wage_over_26_days(cl):
    r, said = rules(cl, "hi", ["20 din kaam kiya", "mahine ke 15000 tay the", "advance nahi", "kuch nahi mila"])
    assert owed(r) == round(15000 / 26 * 20)
    clean(said)


# ---------- D. the tool loop, scripted model ----------

def T(name, **a):
    T.n = getattr(T, "n", 0) + 1
    return ({"role": "assistant", "content": None, "tool_calls": [{"id": f"j{T.n}", "type": "function",
             "function": {"name": name, "arguments": json.dumps(a, ensure_ascii=False)}}]}, {})


@pytest.fixture
def loop(monkeypatch):
    monkeypatch.setenv("AGENT_LOOP", "1")
    monkeypatch.setattr(app, "is_eval_request", lambda: True)

    def go(lines, script, lang="en-mix"):
        q = list(script)
        monkeypatch.setattr(agent_loop, "_post", lambda m, d: q.pop(0))
        c = app.app.test_client()
        sid = c.post("/turn", json={"language": lang}).get_json()["session_id"]
        out = []
        for t in lines:
            resp = c.post("/turn", json={"session_id": sid, "text": t})
            assert resp.status_code == 200
            out.append(resp.get_json())
        assert not q, "the script was not used up"
        return sid, out
    return go


ALL6 = {"days": 6, "rate": 700, "rate_unit": "daily", "advance": 0, "payments": 0}


def test_22_loop_one_save_holds_every_fact(loop):
    _, out = loop(["6 din, roz 700, advance nahi, kuch nahi mila"],
                  [T("save_fact", facts=ALL6), T("calculate"), T("ask", question="₹4,200 is due.", about="other")])
    assert out[-1]["facts"] == ALL6 and out[-1]["case_data"]["outstanding"] == 4200


def test_23_loop_full_week_compound_is_5500(loop):
    facts = {"days": 6, "rate": 5000, "rate_unit": "weekly", "days_per_week": 6, "overtime_hours": 7,
             "overtime_rate": 500, "advance": 3000, "payments": 0}
    sid, out = loop(["This week 6 days, ₹5,000 a week, 6 days a week, 7 hours OT at ₹500, ₹3,000 advance, nothing else"],
                    [T("save_fact", facts=facts), T("calculate"),
                     T("ask", question="₹5,500 is still due.", about="other")])
    assert out[-1]["case_data"]["outstanding"] == 5500 and out[-1]["case_data"]["expected"] == 8500
    tool_text = " ".join(str(m.get("content")) for m in app.SESSIONS[sid]["loop"]["messages"] if m["role"] == "tool")
    assert not OLD.search(tool_text) and "833" not in tool_text


def test_24_loop_part_week_is_split_by_days_a_week(loop):
    _, out = loop(["3 of my 6 days, ₹6,000 a week, no advance, nothing received"],
                  [T("save_fact", facts={"days": 3, "rate": 6000, "rate_unit": "weekly", "days_per_week": 6,
                                         "advance": 0, "payments": 0}),
                   T("calculate"), T("ask", question="₹3,000 is due.", about="other")])
    assert out[-1]["case_data"]["outstanding"] == 3000


def test_25_loop_a_correction_makes_the_old_total_stale(loop):
    sid, out = loop(["6 din, roz 700, advance nahi, kuch nahi mila", "nahi, 7 din"],
                    [T("save_fact", facts=ALL6), T("calculate"), T("ask", question="₹4,200 is due.", about="other"),
                     T("save_fact", facts={"days": 7}), T("send_whatsapp"), T("calculate"),
                     T("ask", question="₹4,900 is due.", about="other")])
    msgs = app.SESSIONS[sid]["loop"]["messages"]
    refused = [m for m in msgs if m["role"] == "tool" and "call calculate first" in str(m.get("content"))]
    assert refused, "the WhatsApp tool must refuse a stale total"
    assert out[-1]["case_data"]["outstanding"] == 4900


def test_26_loop_tools_that_need_a_total_refuse_before_calculate(loop):
    sid, _ = loop(["I want a WhatsApp message"],
                  [T("send_whatsapp"), T("draft_complaint"), T("save_case"),
                   T("ask", question="How many days did you work?", about="days")])
    errs = [m for m in app.SESSIONS[sid]["loop"]["messages"] if m["role"] == "tool"][:3]
    assert all("call calculate first" in m["content"] for m in errs)


def test_27_loop_saving_twice_keeps_one_case_number(loop):
    calc = [T("save_fact", facts=ALL6), T("calculate")]
    _, out = loop(["6 din, roz 700, advance nahi, kuch nahi mila", "save it again"],
                  calc + [T("save_case"), T("done", message="Saved."), T("save_case"), T("done", message="Saved.")])
    assert out[0]["reference_id"] == out[1]["reference_id"]


def test_28_loop_never_shows_an_empty_line(loop):
    _, out = loop(["hello"], [T("done", message=""), T("ask", question="What is the problem with your pay?",
                                                        about="other")])
    assert out[-1]["agent_text"] == "What is the problem with your pay?"


def test_29_loop_step_cap_ends_the_turn_without_a_crash(loop):
    _, out = loop(["6 din"], [T("save_fact", facts={"days": 6})] * agent_loop.MAX_STEPS)
    assert out[-1]["action"] == "cap" and out[-1]["agent_text"]


def test_30_loop_no_model_falls_back_with_no_500(monkeypatch):
    monkeypatch.setenv("AGENT_LOOP", "1")
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    monkeypatch.setattr(agent_llm, "providers", lambda: [])

    def down(m, d):
        raise RuntimeError("no provider")
    monkeypatch.setattr(agent_loop, "_post", down)
    c = app.app.test_client()
    sid = c.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    for t in ("I worked 6 days at ₹700 a day", "no advance", "nothing received", "Yes"):
        r = c.post("/turn", json={"session_id": sid, "text": t})
        assert r.status_code == 200
    assert r.get_json()["case_data"]["outstanding"] == 4200


def test_31_loop_prompt_forbids_apologies_and_invented_numbers():
    s = {"language": "en-mix", "loop": {"facts": {"days": 6, "rate": 700, "rate_unit": "daily"}, "messages": [],
                                        "said": ["Did you take any advance?"], "asked": ["advance", "payments"]}}
    msg = agent_loop._user_message(s, "nothing")
    assert "say sorry" not in msg and "no apology" in msg
    assert "exactly as calculate returned them" in agent_loop.SYSTEM and "never rounded" in agent_loop.SYSTEM
    assert "5498" not in agent_loop.SYSTEM + json.dumps(agent_loop.TOOLS)


# ---------- E. law and contacts ----------

def contacts(lang, district):
    s = {"language": lang, "loop": {"facts": {}, "messages": [], "said": []}}
    return agent_loop.search_law(s, "sarkar se shikayat karni hai", "contacts", district)["contacts"]


def test_32_thane_worker_gets_the_thane_office():
    assert contacts("en-mix", "Thane")[0]["phone"] == "022-25827457"


def test_33_karjat_worker_gets_raigad_in_devanagari_with_no_english_gloss():
    out = contacts("hi", "Karjat")
    assert "रायगड" in out[0]["name"] and not any(re.search(r"[A-Za-z]", c["name"]) for c in out)


def test_34_contacts_carry_labourline_and_yuva_with_sources():
    out = contacts("en-mix", "Dadar")
    phones = {c["phone"] for c in out}
    assert "1800-833-9020" in phones and "022-27740750" in phones and "Konkan" in out[0]["name"]
    assert all(c.get("source_url", "").startswith("https://") for c in out if c["kind"] != "helpline")


def test_35_overtime_question_cites_the_code_on_wages():
    found = rag.retrieve("overtime rate", k=3)
    assert found and all(r["act"] in ("Code on Wages 2019",
                                      "Occupational Safety, Health and Working Conditions Code 2020") for r in found)


def test_36_late_wages_in_hindi_cite_section_17():
    assert any(r["section"] == "17" for r in rag.retrieve("पगार नहीं मिला", k=3))


def test_37_nonsense_finds_no_law_and_does_not_crash():
    assert rag.retrieve("zzz qqq", k=3) == []


# ---------- F. the four outputs ----------

def full_case(cl):
    r, _ = rules(cl, "en-mix", COMPOUND["en-mix"])
    return r["session_id"], r


def test_38_whatsapp_message_has_the_total_and_the_hash_and_no_number_to_send_to(cl):
    sid, _ = full_case(cl)
    d = cl.post("/actions", json={"session_id": sid, "actions": ["message"]}).get_json()
    text = json.dumps(d, ensure_ascii=False)
    assert "5,500" in text and not OLD.search(text)
    url = d.get("whatsapp_url") or ""
    assert url.startswith("https://wa.me/?text=")                    # the worker picks the contact: the last tap is theirs


def test_39_complaint_draft_has_the_total_the_hash_and_the_helpline_and_the_case_cites_the_law(cl):
    sid, _ = full_case(cl)
    d = cl.post("/actions", json={"session_id": sid, "actions": ["complaint"]}).get_json()
    draft = d.get("escalation_draft") or ""
    assert "₹5,500" in draft and "1800-833-9020" in draft and "Case hash" in draft and not OLD.search(draft)
    cites = app.SESSIONS[sid].get("case_citations") or []
    assert cites and all(c["act"] == "Code on Wages 2019" for c in cites)   # sealed with the case, never a repealed act


def test_40_the_seal_is_sha256_of_the_canonical_case(cl):
    sid, _ = full_case(cl)
    canon, h = app.current_seal(app.SESSIONS[sid], "fallback")
    assert re.fullmatch(r"[0-9a-f]{64}", h) and hashlib.sha256(canon.encode("utf-8")).hexdigest() == h


def test_41_saved_case_page_shows_5500(cl):
    sid, _ = full_case(cl)
    d = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    page = cl.get(f"/case/{d['reference_id']}").get_data(as_text=True)
    assert "₹5,500" in page and not OLD.search(page)


def test_42_samadhan_link_is_on_the_page(cl):
    page = cl.get("/").get_data(as_text=True)
    assert "https://samadhan.labour.gov.in" in page


# ---------- G. voice in and out ----------

class _DownSTT:
    name = "sarvam"

    def transcribe(self, audio, mime, code):
        raise providers.STTError("off", "HTTP 402")


def test_43_speech_to_text_with_no_credit_says_so_and_does_not_crash(cl, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-not-a-real-key")
    monkeypatch.setattr(providers, "stt_for", lambda lang: (_DownSTT(), "hi-IN"))
    import io
    r = cl.post("/voice", data={"language": "hi", "audio": (io.BytesIO(b"\0" * 4000), "a.webm", "audio/webm")},
                content_type="multipart/form-data")
    assert r.status_code == 503 and r.get_json()["voice_error"] == "off"


def test_44_an_empty_recording_is_refused(cl, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-not-a-real-key")
    import io
    r = cl.post("/voice", data={"language": "hi", "audio": (io.BytesIO(b"\0" * 50), "a.webm", "audio/webm")},
                content_type="multipart/form-data")
    assert r.status_code == 400


def test_45_voice_failure_still_returns_the_text(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("sarvam down")
    monkeypatch.setattr(sarvam_tts, "_request", boom)
    assert sarvam_tts.synthesize("नमस्ते", "test-not-a-real-key", "/tmp") is None   # the page then uses the browser's voice


def test_46_english_amounts_in_words_become_digits():
    assert "5000" in providers.digits("five thousand rupees a week")


# ---------- H. safety, noise, claims ----------

def test_47_someone_in_danger_gets_112_not_the_loop(monkeypatch):
    monkeypatch.setenv("AGENT_LOOP", "1")
    monkeypatch.setattr(app, "is_eval_request", lambda: True)

    def never(m, d):
        raise AssertionError("the loop must not run for someone in danger")
    monkeypatch.setattr(agent_loop, "_post", never)
    c = app.app.test_client()
    sid = c.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    r = c.post("/turn", json={"session_id": sid, "text": "the contractor is beating me, I am hurt"}).get_json()
    assert "112" in r["agent_text"]


def test_48_an_empty_turn_asks_again(cl):
    sid = cl.post("/turn", json={"language": "en-mix", "mode": "scripted"}).get_json()["session_id"]
    r = cl.post("/turn", json={"session_id": sid, "text": "   ", "mode": "scripted"})
    assert r.status_code == 200 and r.get_json()["agent_text"]


def test_49_health_reports_nine_verified_languages_and_no_key_values(cl):
    h = cl.get("/health").get_json()
    assert h["languages_verified"] == 9 and h["status"] == "ok"
    text = json.dumps(h)
    assert not re.search(r"sk[-_][A-Za-z0-9]{8,}", text)


def test_50_no_key_is_written_into_the_code():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    leaked = []
    for name in os.listdir(root):
        if name.endswith((".py", ".js", ".html", ".json", ".md")) and os.path.isfile(os.path.join(root, name)):
            text = open(os.path.join(root, name), encoding="utf-8", errors="ignore").read()
            if re.search(r"\bsk-(?:proj-|or-v1-)?[A-Za-z0-9_-]{24,}|\bsk_[a-z0-9]{8}_[A-Za-z0-9]{20,}", text):
                leaked.append(name)
    assert not leaked, leaked
