"""The WhatsApp message and the complaint draft, in the session language (the language lock).

Python's numbers only. The complaint is rendered from templates/complaint.md, line by line.
"""
import os
import re

from wage_math import format_inr

TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates", "complaint.md")
LANGS = ("en-mix", "hi", "mr", "gu", "bn", "kn", "pa", "ta", "te")


def _monthly(case):
    """(months, monthly wage) for a whole-month monthly case (a live session case or a saved row), else None.
    A monthly wage over a stated partial month (dispute_scope "day") is a daily case."""
    unit = case.get("wage_unit")
    if unit not in ("month", "week") or (case.get("dispute_scope") or unit) != unit:
        return None
    if unit == "week" and case["rate"] != (case.get("wage_amount") or case["rate"]):
        return None              # a weekly wage split over the days stated ("4 days this week"): a daily case
    if _part_month(case) or _one_month(case):
        return 1, case.get("monthly_wage") or case.get("wage_amount") or case["rate"]
    return (case.get("months") or case.get("weeks") or case["days"],
            case.get("monthly_wage") or case.get("weekly_wage") or case.get("wage_amount") or case["rate"])


def _job(case):
    """The lump sum agreed for the whole job (a live case or a saved row), else None."""
    if case.get("job_total") is not None:
        return case["job_total"]
    return case.get("wage_amount") if case.get("wage_unit") == "job" else None


def _one_month(case):
    """A monthly wage with the days worked said: one month, and `days` holds the days worked, never a count of months
    ("25 din ka mahina, 25 din kaam kiya" showed as 25 months)."""
    return case.get("wage_unit") == "month" and bool(case.get("agreed_days")) and case.get("days_worked") is not None


def _part_month(case):
    """(monthly, agreed days, days worked, earned) for a monthly wage over part of a month (Fix 3), else None."""
    a, d = case.get("agreed_days"), case.get("days_worked")
    if case.get("wage_unit") != "month" or not a or d is None or d == a:
        return None
    m = case.get("monthly_wage") or case.get("wage_amount") or case["rate"]
    import wage_math
    return m, a, d, wage_math.monthly_earned(m, a, d)


def _lang(lang):
    return "en-mix" if lang in ("en", "en-mix") else (lang if lang in LANGS else "hi")


def load_template(path=TEMPLATE_PATH):
    """{lang: {"lines": [7 lines], "unsaved": str, "statement": str, "not_stated": str, "this_period": str}}"""
    text = re.sub(r"<!--.*?-->", "", open(path, encoding="utf-8").read(), flags=re.S)
    out = {}
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        head, *rows = [r for r in block.splitlines() if r.strip()]
        entry = {"lines": []}
        for r in rows:
            m = re.match(r"^(unsaved|statement|not_stated|this_period) = (.*)$", r)
            if m:
                entry[m.group(1)] = m.group(2)
            else:
                entry["lines"].append(r)
        out[head.strip()] = entry
    for code in lang5.CODES:                   # Bengali, Kannada, Punjabi, Tamil, Telugu: lang5/<code>.py
        out[code] = lang5.T[code]["complaint"]
    return out


def _n(x):
    return format_inr(x or 0)[1:]          # "₹5,498" -> "5,498"; the template writes the ₹


def complaint(case, lang, case_hash, saved, employer=None, period=None, dates=True, ref=None):
    """The 7-line draft (plus the unsaved line when the case is not saved). With the work period after the Period line
    ("Kaam ki tareekh", one line per month) and "Yeh raashi … ke kaam ki hai." when the dates are known."""
    if case.get("intent") == "advance_request":   # the formal record of an advance request
        import emergency
        return emergency.record_draft(case, lang, case_hash)
    t = load_template()[_lang(lang)]
    days = case.get("days", 0)
    if _job(case) is not None:                     # a lump sum: no day count was used
        days = "—"
    if _monthly(case):                             # a monthly case: the days worked, not the month count
        days = case.get("work_days") or "—"
    fields = {"days": days, "outstanding": _n(case.get("outstanding")), "earned": _n(case.get("expected")),
              "received": _n(case.get("received")), "hash16": (case_hash or "")[:16], "hash12": (case_hash or "")[:12]}
    fields["statement"] = t["statement"].format(**fields)
    fields["employer"] = employer or t["not_stated"]
    fields["period"] = period or t["this_period"]
    lines = [line.format(**fields) for line in t["lines"]]
    if ref and saved and _lang(lang) in REF_LINE:      # the saved reference, right under the case hash
        lines.insert(6, REF_LINE[_lang(lang)].format(x=ref))
    if dates:
        import bill_dates
        extra = bill_dates.date_lines(case, lang)
        said = bill_dates.complaint_sentence(case, lang)
        lines[4:4] = extra + ([said] if said else [])     # after "Period: N working days"
    if not saved:
        lines.append(t["unsaved"].format(**fields))
    return "\n".join(lines)


MESSAGE = {
    "en-mix": {"greet": "Hello,", "head": "My wage account:", "work": "• Work: {d} days × {r} = {w}",
               "month": "• Monthly wage: {m}", "months": "• Monthly wage: {m} × {n} months = {t}",
               "week": "• Weekly wage: {m}", "job": "• Agreed for the whole job: {m}", "weeks": "• Weekly wage: {m} × {n} weeks = {t}",
               "month_part": "• Monthly wage {m} ÷ {a} agreed days × {d} days worked = {t}",
               "ot": "• Overtime: {h} hours × {r} = {o}", "bonus": "• Bonus: {x}", "ded": "• Deductions: {x}",
               "earned": "• Total earned: {x}", "adv": "• Advance received: {x}", "paid": "• Paid so far: {x}",
               "recv": "• Total received: {x}", "out": "Outstanding: {x}",
               "ask": "Please pay the outstanding {x} soon. Thank you.", "by": "(Worked out with PagarSaathi)",
               "id": "Case ID (sha256): {x}"},
    "hi": {"greet": "नमस्ते ठेकेदार जी,", "head": "मेरी मज़दूरी का हिसाब:", "work": "• काम: {d} दिन × {r} = {w}",
           "month": "• महीने की मज़दूरी: {m}", "months": "• महीने की मज़दूरी: {m} × {n} महीने = {t}",
           "week": "• हफ़्ते की मज़दूरी: {m}", "job": "• पूरे काम के लिए तय: {m}", "weeks": "• हफ़्ते की मज़दूरी: {m} × {n} हफ़्ते = {t}",
           "month_part": "• महीने की मज़दूरी {m} ÷ {a} तय दिन × {d} काम के दिन = {t}",
           "ot": "• ओवरटाइम: {h} घंटे × {r} = {o}", "bonus": "• बोनस: {x}", "ded": "• कटौती: {x}",
           "earned": "• कुल कमाई: {x}", "adv": "• एडवांस मिला: {x}", "paid": "• अब तक मिला: {x}",
           "recv": "• कुल मिला: {x}", "out": "बाकी: {x}", "ask": "कृपया बाकी {x} जल्दी दे दीजिए। धन्यवाद।",
           "by": "(PagarSaathi से हिसाब)", "id": "केस आईडी: {x}"},
    "mr": {"greet": "नमस्कार ठेकेदार साहेब,", "head": "माझ्या मजुरीचा हिशोब:", "work": "• काम: {d} दिवस × {r} = {w}",
           "month": "• महिन्याची मजुरी: {m}", "months": "• महिन्याची मजुरी: {m} × {n} महिने = {t}",
           "week": "• आठवड्याची मजुरी: {m}", "job": "• पूर्ण कामासाठी ठरलेले: {m}", "weeks": "• आठवड्याची मजुरी: {m} × {n} आठवडे = {t}",
           "month_part": "• महिन्याची मजुरी {m} ÷ {a} ठरलेले दिवस × {d} कामाचे दिवस = {t}",
           "ot": "• ओव्हरटाइम: {h} तास × {r} = {o}", "bonus": "• बोनस: {x}", "ded": "• कपात: {x}",
           "earned": "• एकूण कमाई: {x}", "adv": "• ॲडव्हान्स मिळाला: {x}", "paid": "• आतापर्यंत मिळाले: {x}",
           "recv": "• एकूण मिळाले: {x}", "out": "बाकी: {x}", "ask": "कृपया बाकी {x} लवकर द्या. धन्यवाद.",
           "by": "(PagarSaathi ने केलेला हिशोब)", "id": "केस आयडी: {x}"},
    "gu": {"greet": "નમસ્તે ઠેકેદાર સાહેબ,", "head": "મારી મજૂરીનો હિસાબ:", "work": "• કામ: {d} દિવસ × {r} = {w}",
           "month": "• મહિનાની મજૂરી: {m}", "months": "• મહિનાની મજૂરી: {m} × {n} મહિના = {t}",
           "week": "• અઠવાડિયાની મજૂરી: {m}", "job": "• આખા કામ માટે નક્કી: {m}", "weeks": "• અઠવાડિયાની મજૂરી: {m} × {n} અઠવાડિયા = {t}",
           "month_part": "• મહિનાની મજૂરી {m} ÷ {a} નક્કી દિવસ × {d} કામના દિવસ = {t}",
           "ot": "• ઓવરટાઇમ: {h} કલાક × {r} = {o}", "bonus": "• બોનસ: {x}", "ded": "• કપાત: {x}",
           "earned": "• કુલ કમાણી: {x}", "adv": "• એડવાન્સ મળ્યો: {x}", "paid": "• અત્યાર સુધી મળ્યા: {x}",
           "recv": "• કુલ મળ્યા: {x}", "out": "બાકી: {x}", "ask": "કૃપા કરી બાકી {x} જલદી આપો. આભાર.",
           "by": "(PagarSaathi થી બનેલો હિસાબ)", "id": "કેસ આઈડી: {x}"},
}


# The amount to claim, as one highlighted bar on the result card, the bill and the PDF: the label above, then the line
# with the amount in it (drawn bold and larger). "बाकी ₹8,000 — यह आपको मैनेजर से माँगना है।"
CLAIM = {"hi": ("बाकी", "बाकी ", " — यह आपको मैनेजर से माँगना है।"),
         "en-mix": ("Outstanding", "Outstanding ", " — this is what you ask the contractor for."),
         "mr": ("बाकी", "बाकी ", " — हे पैसे तुम्हाला मॅनेजरकडून मागायचे आहेत."),
         "gu": ("બાકી", "બાકી ", " — આ પૈસા તમારે મેનેજર પાસેથી માગવાના છે."),
         # the beta five: written by the build, no native review yet (as lang5/)
         "bn": ("বাকি", "বাকি ", " — এই টাকা আপনাকে ম্যানেজারের কাছে চাইতে হবে।"),
         "kn": ("ಬಾಕಿ", "ಬಾಕಿ ", " — ಈ ಹಣವನ್ನು ನೀವು ಮ್ಯಾನೇಜರ್‌ ಬಳಿ ಕೇಳಬೇಕು."),
         "pa": ("ਬਾਕੀ", "ਬਾਕੀ ", " — ਇਹ ਪੈਸੇ ਤੁਸੀਂ ਮੈਨੇਜਰ ਤੋਂ ਮੰਗਣੇ ਹਨ।"),
         "ta": ("பாக்கி", "பாக்கி ", " — இந்தப் பணத்தை நீங்கள் மேனேஜரிடம் கேட்க வேண்டும்."),
         "te": ("బాకీ", "బాకీ ", " — ఈ డబ్బును మీరు మేనేజర్‌ను అడగాలి.")}


def claim(case, lang):
    """{"label", "before", "amount", "after", "line"} for the amount still owed, or None when nothing is owed."""
    if not case or (case.get("outstanding") or 0) <= 0 or case.get("intent") == "advance_request":
        return None
    label, before, after = CLAIM.get(_lang(lang)) or CLAIM["hi"]
    amount = format_inr(case["outstanding"])
    return {"label": label, "before": before, "amount": amount, "after": after, "line": before + amount + after}


def whatsapp_message(case, lang, case_hash=None, ref=None):
    if case.get("intent") == "advance_request":   # a request for money now, not a wage account
        import emergency
        return emergency.whatsapp(case, lang, case_hash)
    w = MESSAGE[_lang(lang)]
    f = format_inr
    if _job(case) is not None:                    # a lump sum for the whole job: that sum, never days × a rate
        work = w["job"].format(m=f(_job(case)))
    elif _monthly(case):                          # FIX C: the monthly wage, never days × a daily rate
        n, mw = _monthly(case)
        k = "week" if case.get("wage_unit") == "week" else "month"
        part = _part_month(case)
        if not part and case.get("days_said") and case.get("agreed_days") and case.get("days_worked") is not None:
            import wage_math
            part = (mw, case["agreed_days"], case["days_worked"],
                    wage_math.monthly_earned(mw, case["agreed_days"], case["days_worked"]))
        if part:
            work = w["month_part"].format(m=f(part[0]), a=part[1], d=part[2], t=f(part[3]))
        else:
            work = (w[k].format(m=f(mw)) if n == 1 else w[k + "s"].format(m=f(mw), n=n, t=f(n * mw)))
    else:
        work = w["work"].format(d=case["days"], r=f(case["rate"]), w=f(case["days"] * case["rate"]))
    import bill_dates
    lines = [w["greet"], w["head"], work, *bill_dates.date_lines(case, lang)]   # the work period, after the day count
    if case.get("overtime"):
        lines.append(w["ot"].format(h=case["overtime_hours"], r=f(case["overtime_rate"]), o=f(case["overtime"])))
    if case.get("bonus"):
        lines.append(w["bonus"].format(x=f(case["bonus"])))
    if case.get("deductions"):
        lines.append(w["ded"].format(x=f(case["deductions"])))
    if case.get("overtime") or case.get("deductions") or case.get("bonus"):
        lines.append(w["earned"].format(x=f(case["expected"])))
    lines += [w["adv"].format(x=f(case["advance"])), w["paid"].format(x=f(case["payments"])),
              w["recv"].format(x=f(case["received"])), "*" + w["out"].format(x=f(case["outstanding"])) + "*"]
    if (case.get("advance") or 0) > (case.get("expected") or 0):
        ex = f(case["advance"] - case["expected"])
        lines.append({"hi": f"एडवांस कमाई से {ex} ज़्यादा है।",
                      "en-mix": f"Advance exceeds earnings by {ex}.",
                      "mr": f"ॲडव्हान्स कमाईपेक्षा {ex} जास्त आहे.",
                      "gu": f"એડવાન્સ કમાણી કરતાં {ex} વધારે છે."}.get(_lang(lang), f"एडवांस कमाई से {ex} ज़्यादा है।"))
    extra_lines = [x for x in (bill_dates.complaint_sentence(case, lang),
                                               bill_dates.due_line(case, lang)) if x]
    if case["outstanding"] <= 0 and (case.get("advance") or 0) > (case.get("expected") or 0):
        lines += ["", *extra_lines,     # nothing is owed: never "please pay ₹0"
                  {"hi": "हिसाब जाँच लीजिए।", "en-mix": "Please check this account.",
                   "mr": "हिशोब तपासा.", "gu": "હિસાબ તપાસો."}.get(_lang(lang), "हिसाब जाँच लीजिए।"), w["by"]]
    else:
        lines += ["", *extra_lines,     # the one bold line: WhatsApp shows *…* in bold
                  w["ask"].format(x=f(case["outstanding"])), w["by"]]
    if case_hash:
        lines.append(w["id"].format(x=case_hash[:12]) + (f" · {ref}" if ref and _lang(lang) not in REF_LINE else ""))
    if ref and _lang(lang) in REF_LINE:
        lines.append(REF_LINE[_lang(lang)].format(x=ref))
    return "\n".join(lines)


# the saved case's reference ("PS-2026-0047"), on the WhatsApp message and the complaint once the case is saved
REF_LINE = {"en-mix": "Case number: {x}", "hi": "केस नंबर: {x}", "mr": "केस क्रमांक: {x}", "gu": "કેસ નંબર: {x}"}


# one status line per action ({ref}, {name}, {why}); the helpline is written in the session script
STATUS = {
    "hi": {"save": "केस सेव हो गया: {ref}", "message": "WhatsApp खुल रहा है",
           "complaint": "शिकायत का मसौदा तैयार है — कॉपी कीजिए या इंडिया लेबरलाइन 1800-833-9020 पर कॉल कीजिए",
           "fail": "{name} नहीं हुआ: {why}"},
    "en-mix": {"save": "Case saved: {ref}", "message": "Opening WhatsApp",
               "complaint": "Complaint draft ready — copy it or call India Labourline 1800-833-9020",
               "fail": "{name} failed: {why}"},
    "mr": {"save": "केस सेव्ह झाली: {ref}", "message": "WhatsApp उघडत आहे",
           "complaint": "तक्रारीचा मसुदा तयार आहे — कॉपी करा किंवा इंडिया लेबरलाइन 1800-833-9020 वर कॉल करा",
           "fail": "{name} झालं नाही: {why}"},
    "gu": {"save": "કેસ સેવ થયો: {ref}", "message": "WhatsApp ખૂલી રહ્યું છે",
           "complaint": "ફરિયાદનો મુસદ્દો તૈયાર છે — કૉપી કરો અથવા ઇન્ડિયા લેબરલાઇન 1800-833-9020 પર કૉલ કરો",
           "fail": "{name} ન થયું: {why}"},
}
WHY = {
    "hi": {"empty": "मैसेज खाली है, इसलिए WhatsApp लिंक नहीं बना",
           "long": "मैसेज बहुत लंबा है ({n} अक्षर, {limit} तक चलेगा); छोटा कीजिए", "other": "कुछ गड़बड़ हो गई, फिर से दबाइए"},
    "en-mix": {"empty": "the message is empty, so no WhatsApp link was made",
               "long": "the message is too long ({n} characters, up to {limit} works); shorten it",
               "other": "something went wrong, press again"},
    "mr": {"empty": "मेसेज रिकामा आहे, म्हणून WhatsApp लिंक बनली नाही",
           "long": "मेसेज खूप मोठा आहे ({n} अक्षरे, {limit} पर्यंत चालेल); लहान करा", "other": "काहीतरी चुकलं, पुन्हा दाबा"},
    "gu": {"empty": "મેસેજ ખાલી છે, એટલે WhatsApp લિંક ન બની",
           "long": "મેસેજ બહુ લાંબો છે ({n} અક્ષર, {limit} સુધી ચાલશે); નાનો કરો", "other": "કંઈક ગડબડ થઈ, ફરી દબાવો"},
}
HELPLINE = {"hi": "इंडिया लेबरलाइन (टोल-फ़्री)", "en-mix": "India Labourline (toll-free)",
            "mr": "इंडिया लेबरलाइन (टोल-फ्री)", "gu": "ઇન્ડિયા લેબરલાઇન (ટોલ-ફ્રી)"}

# /cases and /case/<ref>, in the case's language
PAGE = {
    "en-mix": {"pdf": "Full case PDF for the labour office", "cd_pdf": "Complaint draft for the labour office", "cal": "Add to calendar",
               "unfinished": "Unfinished", "unfinished_note": "Not confirmed, so not sealed. Removed after 7 days.",
               "my_cases": "My cases", "intro": "Cases saved on this phone or browser. Nobody else sees this list.",
               "none": "No case saved yet. After the calculation, tick \"Save the case\".", "earned": "Total earned",
               "received": "Received", "owed": "Outstanding", "open": "See the full case →", "saved": "Saved",
               "did": {"save": "Saved", "message": "WhatsApp", "complaint": "Complaint draft"},
               "calc": "Calculation", "days": "Days", "rate": "Daily", "advance": "Advance", "paid": "Paid",
               "three": "Actions", "send": "Send the WhatsApp message", "share": "Union / legal aid",
               "kept": "The case is saved ✓", "msg": "WhatsApp message", "draft": "Complaint draft",
               "talk": "Conversation", "you": "You", "case_hash": "Case hash", "back": "Home",
               "followup_demo": "Simulate 24h Follow-Up (Demo)"},
    "hi": {"pdf": "लेबर ऑफ़िस के लिए पूरा केस", "cd_pdf": "लेबर ऑफ़िस के लिए शिकायत का मसौदा", "cal": "कैलेंडर में जोड़िए",
               "unfinished": "अधूरे केस", "unfinished_note": "पक्का नहीं हुआ, इसलिए सील नहीं है। 7 दिन बाद हट जाएगा।",
               "my_cases": "मेरे केस", "intro": "इस फ़ोन या ब्राउज़र पर सेव किए गए केस। यह सूची किसी और को नहीं दिखती।",
           "none": "अभी कोई केस सेव नहीं हुआ। हिसाब के बाद \"केस सेव करना है\" चुनिए।", "earned": "कुल कमाई",
           "received": "मिला", "owed": "बाकी", "open": "पूरा केस देखिए →", "saved": "सेव हुआ",
           "did": {"save": "सेव हुआ", "message": "WhatsApp", "complaint": "शिकायत का मसौदा"},
           "calc": "हिसाब", "days": "दिन", "rate": "रोज़", "advance": "एडवांस", "paid": "मिला",
           "three": "काम", "send": "WhatsApp मैसेज भेजिए", "share": "यूनियन / कानूनी मदद",
           "kept": "केस सेव हो चुका है ✓", "msg": "WhatsApp मैसेज", "draft": "शिकायत का मसौदा",
           "talk": "बातचीत", "you": "आप", "case_hash": "केस हैश", "back": "होम",
           "followup_demo": "24 घंटे बाद का फ़ॉलो-अप चलाइए (डेमो)"},
    "mr": {"pdf": "कामगार कार्यालयासाठी पूर्ण केस", "cd_pdf": "कामगार कार्यालयासाठी तक्रारीचा मसुदा", "cal": "कॅलेंडरमध्ये जोडा",
               "unfinished": "अपूर्ण केस", "unfinished_note": "नक्की झाली नाही, म्हणून सील नाही. 7 दिवसांनी काढली जाईल.",
               "my_cases": "माझ्या केस", "intro": "या फोन किंवा ब्राउझरवर सेव्ह केलेल्या केस. ही यादी इतर कोणाला दिसत नाही.",
           "none": "अजून कोणतीही केस सेव्ह झाली नाही. हिशोबानंतर \"केस सेव्ह करायची आहे\" निवडा.",
           "earned": "एकूण कमाई", "received": "मिळाले", "owed": "बाकी", "open": "पूर्ण केस बघा →", "saved": "सेव्ह झाली",
           "did": {"save": "सेव्ह झाली", "message": "WhatsApp", "complaint": "तक्रारीचा मसुदा"},
           "calc": "हिशोब", "days": "दिवस", "rate": "रोज", "advance": "ॲडव्हान्स", "paid": "मिळाले",
           "three": "कामे", "send": "WhatsApp मेसेज पाठवा", "share": "युनियन / कायदेशीर मदत",
           "kept": "केस सेव्ह झाली आहे ✓", "msg": "WhatsApp मेसेज", "draft": "तक्रारीचा मसुदा",
           "talk": "संवाद", "you": "तुम्ही", "case_hash": "केस हॅश", "back": "मुख्य पान",
           "followup_demo": "24 तासांनंतरचा फॉलो-अप चालवा (डेमो)"},
    "gu": {"pdf": "શ્રમ કચેરી માટે આખો કેસ", "cd_pdf": "શ્રમ કચેરી માટે ફરિયાદનો મુસદ્દો", "cal": "કૅલેન્ડરમાં ઉમેરો",
               "unfinished": "અધૂરા કેસ", "unfinished_note": "પાકો થયો નથી, તેથી સીલ નથી. 7 દિવસ પછી હટી જશે.",
               "my_cases": "મારા કેસ", "intro": "આ ફોન કે બ્રાઉઝર પર સેવ કરેલા કેસ. આ યાદી બીજા કોઈને દેખાતી નથી.",
           "none": "હજી કોઈ કેસ સેવ થયો નથી. હિસાબ પછી \"કેસ સેવ કરવો છે\" પસંદ કરો.", "earned": "કુલ કમાણી",
           "received": "મળ્યા", "owed": "બાકી", "open": "આખો કેસ જુઓ →", "saved": "સેવ થયો",
           "did": {"save": "સેવ થયો", "message": "WhatsApp", "complaint": "ફરિયાદનો મુસદ્દો"},
           "calc": "હિસાબ", "days": "દિવસ", "rate": "રોજ", "advance": "એડવાન્સ", "paid": "મળ્યા",
           "three": "કામ", "send": "WhatsApp મેસેજ મોકલો", "share": "યુનિયન / કાનૂની મદદ",
           "kept": "કેસ સેવ થઈ ગયો છે ✓", "msg": "WhatsApp મેસેજ", "draft": "ફરિયાદનો મુસદ્દો",
           "talk": "વાતચીત", "you": "તમે", "case_hash": "કેસ હેશ", "back": "હોમ",
           "followup_demo": "24 કલાક પછીનો ફોલો-અપ ચલાવો (ડેમો)"},
}


def page_words(lang):
    return PAGE[_lang(lang)]


# The three stages of a saved case (escalation_stage in wage_cases; it only moves up): the badge, the explainer
# above /cases, the filter and the line on the result card. hi, en-mix, mr, gu; the beta five fall back to Hindi
# (not reviewed by a native speaker, as LIMITATIONS.md says).
STAGE_WORDS = {
    "en-mix": {"badge": "Stage {n}", "title": "The three stages of a case", "all": "All",
               "s1": ("Stage 1 — Calculation and message", "The worker gets the calculation, the WhatsApp message, the "
                      "complaint draft and a saved record. Most cases end here."),
               "s2": ("Stage 2 — Complaint", "If the contractor refuses, the worker gets the labour office for their "
                      "district, India Labourline, one NGO, a formal complaint and a follow-up date."),
               "s3": ("Stage 3 — Court", "If the complaint does not work, the worker gets a court-ready draft, the filing "
                      "deadline and a 30-day reminder."),
               "note": "A case moves up a stage when the worker asks for help beyond the calculation. It never moves down.",
               "filter": "Show", "what": "What does this stage mean?",
               "line": {1: "This case is at Stage 1. If the contractor does not pay, you can open Stage 2.",
                        2: "This case is at Stage 2. If the complaint does not work, you can open Stage 3.",
                        3: "This case is at Stage 3: the court draft."}},
    "hi": {"badge": "स्टेज {n}", "title": "केस के तीन स्टेज", "all": "सभी",
           "s1": ("स्टेज 1 — हिसाब और मैसेज", "मज़दूर को हिसाब, व्हाट्सऐप मैसेज, शिकायत का मसौदा और सेव किया हुआ "
                  "रिकॉर्ड मिलता है। ज़्यादातर केस यहीं ख़त्म हो जाते हैं।"),
           "s2": ("स्टेज 2 — शिकायत", "ठेकेदार मना करे तो मज़दूर को अपने ज़िले का लेबर ऑफ़िस, इंडिया लेबरलाइन, एक NGO, "
                  "पक्की शिकायत और दोबारा पूछने की तारीख़ मिलती है।"),
           "s3": ("स्टेज 3 — कोर्ट", "शिकायत से बात न बने तो मज़दूर को कोर्ट के लिए तैयार मसौदा, फ़ाइल करने की आख़िरी "
                  "तारीख़ और 30 दिन का रिमाइंडर मिलता है।"),
           "note": "मज़दूर हिसाब से आगे मदद माँगे तो केस अगले स्टेज पर जाता है। केस कभी पीछे नहीं जाता।",
           "filter": "दिखाइए", "what": "इस स्टेज का मतलब?",
           "line": {1: "यह केस स्टेज 1 पर है। ठेकेदार न माने तो स्टेज 2 खोल सकते हैं।",
                    2: "यह केस स्टेज 2 पर है। शिकायत से बात न बने तो स्टेज 3 खोल सकते हैं।",
                    3: "यह केस स्टेज 3 पर है: कोर्ट का मसौदा।"}},
    "mr": {"badge": "टप्पा {n}", "title": "केसचे तीन टप्पे", "all": "सर्व",
           "s1": ("टप्पा 1 — हिशोब आणि मेसेज", "कामगाराला हिशोब, व्हॉट्सॲप मेसेज, तक्रारीचा मसुदा आणि सेव्ह केलेली नोंद "
                  "मिळते. बहुतेक केस इथेच संपतात."),
           "s2": ("टप्पा 2 — तक्रार", "ठेकेदाराने नकार दिला तर कामगाराला त्याच्या जिल्ह्याचे कामगार कार्यालय, इंडिया "
                  "लेबरलाइन, एक संस्था, औपचारिक तक्रार आणि पुन्हा विचारण्याची तारीख मिळते."),
           "s3": ("टप्पा 3 — कोर्ट", "तक्रारीने काम झाले नाही तर कामगाराला कोर्टासाठी तयार मसुदा, दाखल करण्याची शेवटची "
                  "तारीख आणि 30 दिवसांची आठवण मिळते."),
           "note": "कामगाराने हिशोबापलीकडे मदत मागितली की केस पुढच्या टप्प्यावर जाते. केस कधीही मागे जात नाही.",
           "filter": "दाखवा", "what": "या टप्प्याचा अर्थ?",
           "line": {1: "ही केस टप्पा 1 वर आहे. ठेकेदाराने पैसे दिले नाहीत तर टप्पा 2 उघडू शकता.",
                    2: "ही केस टप्पा 2 वर आहे. तक्रारीने काम झाले नाही तर टप्पा 3 उघडू शकता.",
                    3: "ही केस टप्पा 3 वर आहे: कोर्टाचा मसुदा."}},
    "gu": {"badge": "તબક્કો {n}", "title": "કેસના ત્રણ તબક્કા", "all": "બધા",
           "s1": ("તબક્કો 1 — હિસાબ અને મેસેજ", "મજૂરને હિસાબ, વોટ્સએપ મેસેજ, ફરિયાદનો મુસદ્દો અને સેવ કરેલો રેકોર્ડ "
                  "મળે છે. મોટા ભાગના કેસ અહીં જ પૂરા થાય છે."),
           "s2": ("તબક્કો 2 — ફરિયાદ", "ઠેકેદાર ના પાડે તો મજૂરને પોતાના જિલ્લાની શ્રમ કચેરી, ઇન્ડિયા લેબરલાઇન, એક "
                  "સંસ્થા, ઔપચારિક ફરિયાદ અને ફરી પૂછવાની તારીખ મળે છે."),
           "s3": ("તબક્કો 3 — કોર્ટ", "ફરિયાદથી કામ ન થાય તો મજૂરને કોર્ટ માટે તૈયાર મુસદ્દો, દાખલ કરવાની છેલ્લી "
                  "તારીખ અને 30 દિવસનું રિમાઇન્ડર મળે છે."),
           "note": "મજૂર હિસાબથી આગળ મદદ માગે ત્યારે કેસ આગળના તબક્કે જાય છે. કેસ ક્યારેય પાછો જતો નથી.",
           "filter": "બતાવો", "what": "આ તબક્કાનો અર્થ?",
           "line": {1: "આ કેસ તબક્કા 1 પર છે. ઠેકેદાર પૈસા ન આપે તો તબક્કો 2 ખોલી શકો છો.",
                    2: "આ કેસ તબક્કા 2 પર છે. ફરિયાદથી કામ ન થાય તો તબક્કો 3 ખોલી શકો છો.",
                    3: "આ કેસ તબક્કા 3 પર છે: કોર્ટનો મુસદ્દો."}},
}


def stage_words(lang):
    """The stage words in a session language; the beta five get Hindi (not reviewed by a native speaker)."""
    return STAGE_WORDS.get(lang if lang in STAGE_WORDS else _lang(lang)) or STAGE_WORDS["hi"]


def case_stage(row):
    """1, 2 or 3 for a saved case: escalation_stage, with a saved row never below Stage 1."""
    return min(3, max(1, int((row or {}).get("escalation_stage") or 0)))


def stage_line(stage, lang):
    return stage_words(lang)["line"][min(3, max(1, int(stage or 1)))]


def stage_session(stage, lang):
    """{"case_stage", "stage_line", "stage_badge"} for the result card, in the session language. The beta five get
    nothing: their session is locked to their own script, and these lines exist only in hi, en-mix, mr and gu."""
    if lang not in STAGE_WORDS:
        return {"case_stage": stage}
    return {"case_stage": stage, "stage_line": stage_line(stage, lang),
            "stage_badge": stage_words(lang)["badge"].format(n=stage)}


# /case/<ref>: the wage as the worker stated it (day, week or month), then the sum in the same terms.
# A monthly wage for a whole month never shows a day count or a per-day figure.
CASE_LINES = {
    "en-mix": {"day": "Days: {d} · Rate: {r}/day", "job": "Whole job: {r}", "week": "Weeks: {n} · Rate: {r}/week",
               "week_days": "Days: {d} · Rate: {r}/week ({p}/day)", "month": "Month: {m} · Monthly wage: {r}",
               "months": "Months: {n} · Monthly wage: {r}", "month_days": "Days: {d} · Monthly wage: {r} ({p}/day)",
               "monthly": "Monthly wage", "weekly": "Weekly wage", "days": "days", "adv": "Advance",
               "rec": "Received", "out": "Outstanding", "ot": "Overtime", "h": "hrs", "ded": "Deductions",
               "earned": "Earned"},
    "hi": {"day": "दिन: {d} · रेट: {r}/दिन", "job": "पूरा काम: {r}", "week": "हफ़्ते: {n} · रेट: {r}/हफ़्ता",
           "week_days": "दिन: {d} · रेट: {r}/हफ़्ता ({p}/दिन)", "month": "महीना: {m} · महीने की मज़दूरी: {r}",
           "months": "महीने: {n} · महीने की मज़दूरी: {r}", "month_days": "दिन: {d} · महीने की मज़दूरी: {r} ({p}/दिन)",
           "monthly": "महीने की मज़दूरी", "weekly": "हफ़्ते की मज़दूरी", "days": "दिन", "adv": "एडवांस",
           "rec": "मिला", "out": "बाकी", "ot": "ओवरटाइम", "h": "घंटे", "ded": "कटौती", "earned": "कुल कमाई"},
    "mr": {"day": "दिवस: {d} · दर: {r}/दिवस", "job": "पूर्ण काम: {r}", "week": "आठवडे: {n} · दर: {r}/आठवडा",
           "week_days": "दिवस: {d} · दर: {r}/आठवडा ({p}/दिवस)", "month": "महिना: {m} · महिन्याचा पगार: {r}",
           "months": "महिने: {n} · महिन्याचा पगार: {r}", "month_days": "दिवस: {d} · महिन्याचा पगार: {r} ({p}/दिवस)",
           "monthly": "महिन्याचा पगार", "weekly": "आठवड्याचा पगार", "days": "दिवस", "adv": "ॲडव्हान्स",
           "rec": "मिळाले", "out": "बाकी", "ot": "ओव्हरटाइम", "h": "तास", "ded": "कपात", "earned": "एकूण कमाई"},
    "gu": {"day": "દિવસ: {d} · દર: {r}/દિવસ", "job": "આખું કામ: {r}", "week": "અઠવાડિયા: {n} · દર: {r}/અઠવાડિયું",
           "week_days": "દિવસ: {d} · દર: {r}/અઠવાડિયું ({p}/દિવસ)", "month": "મહિનો: {m} · મહિનાનો પગાર: {r}",
           "months": "મહિના: {n} · મહિનાનો પગાર: {r}", "month_days": "દિવસ: {d} · મહિનાનો પગાર: {r} ({p}/દિવસ)",
           "monthly": "મહિનાનો પગાર", "weekly": "અઠવાડિયાનો પગાર", "days": "દિવસ", "adv": "એડવાન્સ",
           "rec": "મળ્યા", "out": "બાકી", "ot": "ઓવરટાઇમ", "h": "કલાક", "ded": "કપાત", "earned": "કુલ કમાણી"},
}


def case_lines(case, lang):
    """(basis line, calculation line or None) for a saved case. Every figure is a stored one; nothing is
    recomputed except the plain products already in the sum (days × rate, hours × rate)."""
    import i18n
    if case.get("intent") == "advance_request":
        import emergency
        return emergency.page_lines(case, lang)
    L = CASE_LINES[_lang(lang)]
    if _job(case) is not None:                    # a lump sum for the whole job
        basis = L["job"].format(r=format_inr(_job(case)))
        tail = [f"− {L['adv']} {format_inr(case.get('advance') or 0)}", f"− {L['rec']} {format_inr(case.get('payments') or 0)}",
                f"= {L['out']} {format_inr(case.get('outstanding') or 0)}"]
        return basis, " ".join([format_inr(_job(case)), *tail]) if case.get("advance") or case.get("payments") else None
    unit, scope = case.get("wage_unit") or "day", case.get("dispute_scope") or "day"
    days, rate = case.get("days") or 0, case.get("rate") or 0
    amount = case.get("wage_amount") if case.get("wage_amount") is not None else rate
    tail = [f"− {L['adv']} {format_inr(case.get('advance') or 0)}", f"− {L['rec']} {format_inr(case.get('payments') or 0)}",
            f"= {L['out']} {format_inr(case.get('outstanding') or 0)}"]
    extras = []
    if case.get("overtime_hours") and case.get("overtime_rate"):
        h, r = case["overtime_hours"], case["overtime_rate"]
        extras.append(f"+ {L['ot']}: {h:g} {L['h']} × {format_inr(r)} = {format_inr(round(h * r))}")
    if case.get("deductions"):
        extras.append(f"− {L['ded']} {format_inr(case['deductions'])}")
    if extras:
        extras.append(f"= {L['earned']} {format_inr(case.get('expected') or 0)}")
    if unit == "month" and scope == "month":
        names = i18n.MONTHS.get(_lang(lang), i18n.MONTHS["en-mix"])
        m = case.get("dispute_month")
        part = _part_month(case)
        if not part and case.get("days_said") and case.get("agreed_days") and case.get("days_worked") is not None:
            import wage_math
            part = (amount, case["agreed_days"], case["days_worked"],
                    wage_math.monthly_earned(amount, case["agreed_days"], case["days_worked"]))
        if part:                   # Fix 3: monthly ÷ agreed days × days worked
            basis = (L["month"].format(m=names[m - 1], r=format_inr(amount)) if m else
                     L["months"].format(n=1, r=format_inr(amount)))
            head = f"{L['monthly']} {format_inr(part[0])} ÷ {part[1]} × {part[2]} = {format_inr(part[3])}"
            return basis, " ".join([head, *extras, *tail])
        if _one_month(case):
            days = 1
        basis = L["month"].format(m=names[m - 1], r=format_inr(amount)) if m and days == 1 \
            else L["months"].format(n=days, r=format_inr(amount))
        head = f"{L['monthly']} {format_inr(amount)}" + (f" × {days} = {format_inr(days * rate)}" if days != 1 else "")
        return basis, " ".join([head, *extras, *tail])
    if unit == "week" and scope == "week":
        basis = L["week"].format(n=days if rate == amount else 1, r=format_inr(amount))
        base = days * rate
        head = f"{L['weekly']} {format_inr(amount)}"
        if rate == amount and days != 1:    # whole weeks at the weekly wage
            head += f" × {days} = {format_inr(base)}"
        elif rate != amount:   # the weekly wage is split over the days worked (stated with the number)
            head += f" ({days} {L['days']} × {format_inr(rate)} = {format_inr(base)})"
        return basis, " ".join([head, *extras, *tail])
    if unit == "week":
        return L["week_days"].format(d=days, r=format_inr(amount), p=format_inr(rate)), None
    if unit == "month":        # a stated partial month or a shorter period: the daily figure used
        return L["month_days"].format(d=days, r=format_inr(amount), p=format_inr(rate)), None
    basis = L["day"].format(d=days, r=format_inr(rate))
    if extras:                 # overtime or deductions: the sum, line by line, down to Outstanding
        return basis, " ".join([f"{days} × {format_inr(rate)} = {format_inr(days * rate)}", *extras, *tail])
    return basis, None


# ---------- the complaint draft for the labour office (gated) ----------

DRAFT_HEADER = "DRAFT — not legal advice. Have a union organiser or legal aid volunteer review before filing."


class NotReady(ValueError):
    """The gate for labour_complaint is not met: `missing` lists what is not there."""
    def __init__(self, missing):
        super().__init__(", ".join(missing))
        self.missing = missing


def draft_gate(row):
    """What is missing before a labour-office draft may be made: [] when the worker confirmed the numbers, at least one
    section of law is in the sealed record, and the record still matches its hash."""
    import json
    import audit
    record = json.loads(row["case_json"]) if row.get("case_json") else {}
    missing = []
    path = record.get("node_path") or []             # Python calculates, and the path goes past CONFIRM, only after the worker's yes
    if "CONFIRM" not in path or not {"ASK_SEND", "SHOW_PREVIEW", "DONE"} & set(path):
        missing.append("the worker has not confirmed the calculation")
    if not record.get("citations"):
        missing.append("no section of law is attached")
    if not (row.get("case_hash") and row.get("case_json") and audit.verify(row["case_json"], row["case_hash"])):
        missing.append("the record is not sealed")
    return missing


OFFICE = {
    "en-mix": ("To: The Office of the Labour Commissioner", "Subject: Unpaid wages", "Calculation", "Law referred to", "Record",
               "I request that the unpaid wages be recovered for me.", "Case ID", "Case hash (SHA-256)", "Name, address and signature of the worker:",
               "Name and address of the employer or contractor:"),
    "hi": ("सेवा में: श्रम आयुक्त कार्यालय", "विषय: बाकी मज़दूरी", "हिसाब", "क़ानून का हवाला", "रिकॉर्ड",
           "निवेदन है कि मेरी बाकी मज़दूरी दिलवाई जाए।", "केस आईडी", "केस हैश (SHA-256)", "मज़दूर का नाम, पता और हस्ताक्षर:", "नियोक्ता या ठेकेदार का नाम और पता:"),
    "mr": ("प्रति: कामगार आयुक्त कार्यालय", "विषय: थकलेली मजुरी", "हिशोब", "कायद्याचा संदर्भ", "नोंद",
           "माझी थकलेली मजुरी मिळवून द्यावी ही विनंती.", "केस आयडी", "केस हॅश (SHA-256)", "कामगाराचे नाव, पत्ता आणि सही:", "मालक किंवा ठेकेदाराचे नाव आणि पत्ता:"),
    "gu": ("પ્રતિ: શ્રમ કમિશનરની કચેરી", "વિષય: બાકી મજૂરી", "હિસાબ", "કાયદાનો સંદર્ભ", "રેકોર્ડ",
           "મારી બાકી મજૂરી અપાવવા વિનંતી છે.", "કેસ આઈડી", "કેસ હેશ (SHA-256)", "મજૂરનું નામ, સરનામું અને સહી:", "માલિક અથવા કોન્ટ્રાક્ટરનું નામ અને સરનામું:"),
}


def labour_complaint(row):
    """[(kind, text)] for the draft addressed to the Labour Commissioner's office. Raises NotReady unless the gate is met."""
    import json
    import audit
    missing = draft_gate(row)
    if missing:
        raise NotReady(missing)
    record, case = json.loads(row["case_json"]), audit.case_from_row(row)
    lang = _lang(row.get("language") or "hi")
    to, subject, calc_h, law_h, rec_h, ask, id_l, hash_l, who, employer = OFFICE[lang]
    facts = complaint(case, lang, row["case_hash"], saved=True, dates=False).split("\n")
    basis, calc = case_lines(case, lang)
    import bill_dates
    out = [("b", DRAFT_HEADER), ("p", to), ("b", f"{subject}: {format_inr(row['outstanding'])}"), ("p", facts[1]), ("p", facts[4]),
           ("h", calc_h), ("p", basis)]
    if calc:
        out.append(("p", calc))
    out += [("p", x) for x in bill_dates.bill_lines(case, lang)]       # the dates, a line per month, payments, the sum
    for x in (bill_dates.complaint_sentence(case, lang), bill_dates.due_line(case, lang), bill_dates.deadline_line(case, lang)):
        if x:
            out.append(("p", x))
    out.append(("h", law_h))
    out += [("link", (f"{c['act']}, Section {c['section']}: {c['title']}", c["source_url"])) for c in record["citations"]]
    out += [("h", rec_h), ("p", f"{id_l}: {row['reference_id']}"), ("p", f"{hash_l}:"), ("p", row["case_hash"]), ("p", ask), ("p", employer + " ____________________"),
            ("p", who + " ____________________"), ("p", facts[6]), ("b", DRAFT_HEADER)]
    return out


def labour_complaint_text(row):
    return "\n".join(f"{t[0]}\n{t[1]}" if k == "link" else ("\n" + t if k == "h" else t) for k, t in labour_complaint(row))


# ---------- Bengali, Kannada, Punjabi, Tamil, Telugu (lang5/; written by the build, no native review yet) ----------
import lang5  # noqa: E402

lang5.merge("message", MESSAGE)
lang5.merge("status", STATUS)
lang5.merge("why", WHY)
lang5.merge("helpline", HELPLINE)
lang5.merge("page", PAGE)
lang5.merge("case_lines", CASE_LINES)
lang5.merge("office", OFFICE)


# a number never touches the danda or full stop that ends its sentence ("बाकी ₹8,000 ।"): textsep.py
import textsep as _textsep  # noqa: E402
_textsep.wrap(__import__(__name__), ("whatsapp_message", "complaint", "case_lines", "labour_complaint_text", "claim"))
