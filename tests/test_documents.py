"""The compliance view, the calendar file, the portfolio PDF and the gated complaint draft."""
import json
import pathlib
import re
from datetime import date, timedelta

import pytest

import agent_llm
import app as A
import audit
import case_pdf
import compliance
import database
import drafts
import reminders

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOGIN = {"email": "ca@example.com", "password": "demo1234"}


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "env_key", lambda name: None)
    return A.app.test_client()


def say(cl, lang, *lines, sid=None):
    sid = sid or cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    for line in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": line}).get_json()
    return r


def saved(cl, lang="hi", paid="3000 mile"):
    r = say(cl, lang, "6 din kaam kiya", "roz 700", "advance nahi", paid, "haan")
    ref = cl.post("/actions", json={"session_id": r["session_id"], "actions": ["save", "message"]}).get_json()["reference_id"]
    return r["session_id"], ref, database.get_case(r["session_id"])


# ---------- /compliance ----------

def test_compliance_needs_the_demo_sign_in(cl):
    saved(cl)
    assert "case-list" not in cl.get("/compliance").get_data(as_text=True)
    assert cl.post("/compliance/login", data={**LOGIN, "password": "x"}).status_code == 401
    assert cl.get("/compliance/case/SAMPLE-1/audit.pdf").status_code == 303
    cl.set_cookie("ps_ca", "0" * 64)
    assert "case-list" not in cl.get("/compliance").get_data(as_text=True)


def test_compliance_lists_samples_and_this_browsers_cases_only(cl):
    _, ref, row = saved(cl)
    cl.post("/compliance/login", data=LOGIN)
    page = cl.get("/compliance").get_data(as_text=True)
    assert ref in page and row["case_hash"][:16] in page and "Daily ₹700" in page and "₹1,200" in page and "Name not collected" in page
    assert {"SAMPLE-1", "SAMPLE-2", "SAMPLE-3"} <= set(re.findall(r"SAMPLE-\d", page)) and "₹5,500" in page
    cl.get("/compliance")
    assert len(database.list_cases(compliance.SAMPLES)) == 3                    # made once
    other = A.app.test_client()                                                # the same public password, another browser
    other.post("/compliance/login", data=LOGIN)
    assert ref not in other.get("/compliance").get_data(as_text=True)
    assert other.get(f"/compliance/case/{ref}").status_code == 404 and other.get(f"/compliance/case/{ref}/audit.pdf").status_code == 404


def test_compliance_case_shows_everything_and_gives_a_pdf(cl):
    _, ref, row = saved(cl)
    cl.post("/compliance/login", data=LOGIN)
    page = cl.get(f"/compliance/case/{ref}").get_data(as_text=True)
    assert row["case_hash"] in page and "matches this hash" in page and "Code on Wages 2019 §17" in page and "roz 700" in page
    assert "Section 55(3)" in page and "50 or more contract workers" in page and "not proof by itself" in page
    pdf = cl.get(f"/compliance/case/{ref}/audit.pdf")
    assert pdf.mimetype == "application/pdf" and pdf.data.startswith(b"%PDF-") and len(pdf.data) > 10_000


# ---------- the calendar ----------

@pytest.mark.parametrize("text,days", [("manager ne kal dega", 1), ("agle hafte dega", 7), ("parson denge", 2), ("he will pay in 3 days", 3),
                                       ("मालिक कल देगा", 1), ("ठेकेदार उद्या देईल", 1), ("કોન્ટ્રાક્ટર કાલે આપશે", 1),
                                       ("kal 500 diya tha", None), ("kal nahi dega", None), ("roz 700", None), ("pata nahi", None)])
def test_promised_dates(text, days):
    now = date(2026, 12, 4)
    assert reminders.promised(text, now) == (now + timedelta(days=days) if days else None)


def test_weekday_and_date_promises():
    now = date(2026, 12, 4)                                                    # a Friday
    assert reminders.promised("somvaar ko dega", now) == date(2026, 12, 7) and reminders.promised("Friday ko dega", now) == date(2026, 12, 11)
    assert reminders.promised("10 tarikh ko dega", now) == date(2026, 12, 10) and reminders.promised("2 tarikh ko dega", now) == date(2027, 1, 2)


def unfold(data):
    text = data.decode("utf-8")
    assert "\n" not in text.replace("\r\n", "") and all(len(x.encode()) <= 75 for x in text.split("\r\n"))          # RFC 5545: CRLF, 75 bytes
    return text.replace("\r\n ", "").split("\r\n")


def test_manager_ne_kal_dega_gives_a_calendar_file_for_tomorrow(cl):
    sid, ref, _ = saved(cl)
    r = say(cl, "hi", "manager ne kal dega", sid=sid)
    tomorrow = reminders.today() + timedelta(days=1)
    assert r["calendar"] == {"date": tomorrow.isoformat(), "url": f"/reminder/{sid}.ics"} and "कैलेंडर" in r["agent_text"]
    f = cl.get(r["calendar"]["url"])
    lines = unfold(f.data)
    assert f.headers["Content-Type"] == "text/calendar; charset=utf-8" and lines[0] == "BEGIN:VCALENDAR" and lines[-2] == "END:VCALENDAR"
    assert f"DTSTART;VALUE=DATE:{tomorrow:%Y%m%d}" in lines and f"DTEND;VALUE=DATE:{tomorrow + timedelta(days=1):%Y%m%d}" in lines
    assert f"SUMMARY:PagarSaathi {ref}" in lines and any(x.startswith("UID:") for x in lines) and any(x.startswith("DTSTAMP:") for x in lines)
    assert database.get_case(sid)["commitment_date"] == tomorrow.isoformat()
    assert 'id="calendar"' in cl.get(f"/case/{ref}").get_data(as_text=True)


def test_remind_me_is_a_week_on_a_saved_case_and_asks_to_save_first_otherwise(cl):
    r = say(cl, "hi", "6 din kaam kiya", "roz 700", "advance nahi", "3000 mile", "haan", "mujhe yaad dilana")
    assert r["calendar"] is None and r["actions_checked"] == ["save"]
    sid, _, _ = saved(cl)
    r = say(cl, "hi", "mujhe yaad dilana", sid=sid)
    assert r["calendar"]["date"] == (reminders.today() + timedelta(days=7)).isoformat() and database.get_case(sid)["commitment_date"] is None


def test_a_promise_before_the_sum_is_kept_and_offered_with_the_result(cl):
    r = say(cl, "hi", "6 din kaam kiya", "manager kal dega")
    assert r["calendar"] is None and r["state"] == "ASK_RATE" and "मज़दूरी कैसे तय" in r["agent_text"]
    r = say(cl, "hi", "roz 700", "advance nahi", "3000 mile", "haan", sid=r["session_id"])
    assert r["calendar"]["date"] == (reminders.today() + timedelta(days=1)).isoformat()


def test_no_calendar_file_without_a_date(cl):
    sid, _, _ = saved(cl)
    assert cl.get(f"/reminder/{sid}.ics").status_code == 404 and cl.get("/reminder/nothing.ics").status_code == 404


# ---------- the portfolio PDF ----------

def test_portfolio_is_a_pdf_for_the_browser_that_saved_the_case(cl, monkeypatch):
    _, ref, row = saved(cl)
    seen = []
    build = case_pdf._build
    monkeypatch.setattr(case_pdf, "_build", lambda title, parts, footer: seen.append((title, parts, footer)) or build(title, parts, footer))
    r = cl.get(f"/case/{ref}/portfolio.pdf")
    assert r.status_code == 200 and r.data.startswith(b"%PDF-") and ref in r.headers["Content-Disposition"]
    title, parts, _ = seen[0]
    text = json.dumps(parts, ensure_ascii=False)
    assert title == "PagarSaathi case record" and parts[0] == ("qr", f"https://pagarsaathi.up.railway.app/verify/{ref}?k={row['case_hash'][:12]}") \
        and parts[1][1] == f"Case ID: {ref}" and parts[2][1] == f"Case hash (SHA-256): {row['case_hash']}"
    for want in ("₹1,200", "roz 700", "Code on Wages 2019, Section 17", "Case saved", "WhatsApp message prepared", "1800-833-9020"):
        assert want in text, want
    assert "1800 1800 999" not in text                                         # that number is Aajeevika Bureau's, not India Labourline's
    assert A.app.test_client().get(f"/case/{ref}/portfolio.pdf").status_code == 404


def test_a_hash_is_never_set_with_joined_letters(monkeypatch):
    """"ff" in a hash drawn as one sign copies out of the PDF as a different hash."""
    import reportlab.platypus as rp
    used, real = [], rp.Paragraph
    monkeypatch.setattr(rp, "Paragraph", lambda text, style: used.append((text, style.shaping)) or real(text, style))
    case_pdf._build("x", [("p", "ff" * 32), ("p", "हाँ, 700"), ("kv", [("Case hash", "ffi" * 5)])], "x")
    assert [s for t, s in used if "ff" in t] == [0, 0] and [s for t, s in used if "हाँ" in t] == [1]


def test_every_letter_the_app_says_has_a_glyph_and_a_word_never_changes_font():
    said = {}
    for name in ("i18n", "drafts", "conversation", "worker_help", "reminders", "danger", "emergency"):
        text = (ROOT / f"{name}.py").read_text(encoding="utf-8") + (ROOT / "templates" / "complaint.md").read_text(encoding="utf-8")
        for ch in text:
            said.setdefault("hi" if "\u0900" <= ch <= "\u097F" else "gu" if "\u0A80" <= ch <= "\u0AFF" else None, set()).add(ch)
    assert "?" not in re.sub(r"<[^>]+>", "", case_pdf.markup("".join(said["hi"]))) and "?" not in re.sub(r"<[^>]+>", "", case_pdf.markup("".join(said["gu"])))
    for text in ("हफ़्ते: 1 · रेट: ₹5,000/हफ़्ता, 7 × ₹500 − ₹3,000 = ₹5,500; व्हॉट्सॲप।", "હક્ક: સ્ક્રીનશૉટ, ₹700/દિવસ × 6 − ₹500.", "Section 17 — ₹1,200 × 6 ÷ 25 · §"):
        out = case_pdf.markup(text)
        assert out.count("<font") == 1 and "?" not in re.sub(r"<[^>]+>", "", out), out


# ---------- the gated complaint draft ----------

@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
def test_the_draft_has_the_header_facts_sum_law_and_hash(cl, lang):
    lines = {"hi": ("6 din kaam kiya", "roz 700", "advance nahi", "3000 mile", "haan"), "en-mix": ("6 days", "700 a day", "no advance", "received 3000", "yes"),
             "mr": ("सहा दिवस काम केलं", "रोज 700", "ॲडव्हान्स नाही", "3000 मिळाले", "हो"), "gu": ("છ દિવસ કામ કર્યું", "રોજ 700", "એડવાન્સ નથી", "3000 મળ્યા", "હા")}[lang]
    r = say(cl, lang, *lines)
    ref = cl.post("/actions", json={"session_id": r["session_id"], "actions": ["save"]}).get_json()["reference_id"]
    text = cl.get(f"/case/{ref}/complaint-draft.txt").get_data(as_text=True)
    assert text.startswith("DRAFT — not legal advice. Have a union organiser or legal aid volunteer review before filing.")
    assert text.count(drafts.DRAFT_HEADER) == 2 and "court" not in text.lower()
    assert "₹1,200" in text and "700" in text and "Code on Wages 2019, Section 17" in text and "indiacode.gov.in" in text
    assert database.get_case(r["session_id"])["case_hash"] in text and ref in text and "1800-833-9020" in text
    assert cl.get(f"/case/{ref}/complaint-draft.pdf").data.startswith(b"%PDF-")
    assert 'id="complaint-pdf"' in cl.get(f"/case/{ref}").get_data(as_text=True)


def test_no_draft_unless_confirmed_cited_and_sealed(cl):
    sid, ref, row = saved(cl)
    assert drafts.draft_gate(row) == []
    record = json.loads(row["case_json"])

    def with_record(**change):
        text = audit.canonical_json({**record, **change})
        return {**row, "case_json": text, "case_hash": __import__("hashlib").sha256(text.encode()).hexdigest()}
    assert drafts.draft_gate(with_record(citations=[])) == ["no section of law is attached"]
    assert drafts.draft_gate(with_record(node_path=["START", "CONFIRM"])) == ["the worker has not confirmed the calculation"]
    assert drafts.draft_gate({**row, "case_json": row["case_json"].replace('"outstanding":1200', '"outstanding":9200')}) == ["the record is not sealed"]
    assert drafts.draft_gate({**row, "case_json": None, "case_hash": None}) != []
    with database.connect() as conn:                                            # an edited row: the route refuses and says why
        conn.execute("UPDATE wage_cases SET case_json = replace(case_json, '\"outstanding\":1200', '\"outstanding\":9200') WHERE session_id = ?", (sid,))
    r = cl.get(f"/case/{ref}/complaint-draft.pdf")
    assert r.status_code == 409 and r.get_json()["missing"] == ["the record is not sealed"]
    assert 'id="complaint-pdf"' not in cl.get(f"/case/{ref}").get_data(as_text=True)


def test_nothing_owed_has_no_citation_and_no_draft(cl):
    r = say(cl, "hi", "6 din kaam kiya", "roz 700", "advance nahi", "4200 mile", "haan")
    row = database.get_case(r["session_id"])
    assert "citations" not in json.loads(row["case_json"]) and drafts.draft_gate(row) == ["no section of law is attached"]


# ---------- the version ----------

def test_the_footer_and_the_changelog_name_this_version(cl):
    page = cl.get("/").get_data(as_text=True)
    assert f'<span id="version">{A.VERSION}</span>' in page and "docs/CHANGELOG.md" in page and cl.get("/health").get_json()["version"] == A.VERSION
    log = next(p for p in ROOT.glob("*/CHANGELOG.md")).read_text(encoding="utf-8")
    assert re.search(rf"^- \*\*{re.escape(A.VERSION)}\*\*", log, re.M)
