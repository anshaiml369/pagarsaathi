"""The day-count questions and read-backs for exact dates (Hindi, English, Marathi, Gujarati).

The worker is asked only for facts they know, in this order, before any assumed number is used:
    a. the dates:            "Kis tareekh se kis tareekh tak kaam kiya? Jaise 1 July se 14 July."
    b. the month(s) and year: "Kaunsa mahina aur saal? Jaise February 2026."  (several months: from which to which)
       or, for a period in weeks, c. the days a week: "Hafte mein kitne din kaam kiya?"
Only after two "pata nahi" does the app use a fallback assumption, and then it says it out loud and waits for a
yes. Python (calendar_utils) does the counting; nothing here is arithmetic.

Lines are returned as (shown, spoken) already in the session language: Hindi as (Roman, Devanagari), the others
as the same text twice (English lines are registered with i18n so they pass the language lock). The five beta
languages get None and keep the stated-assumption read-back.
"""
from datetime import date

import derive
from i18n import _made

LANGS = ("hi", "hi-roman", "en-mix", "mr", "gu")
MONTHS = {
    "roman": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December"),
    "hi": ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"),
    "mr": ("जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून", "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर"),
    "gu": ("જાન્યુઆરી", "ફેબ્રુઆરી", "માર્ચ", "એપ્રિલ", "મે", "જૂન", "જુલાઈ", "ઓગસ્ટ", "સપ્ટેમ્બર", "ઓક્ટોબર", "નવેમ્બર", "ડિસેમ્બર"),
}
DAYS = {
    "roman": derive.DAY_NAMES_HI, "en": derive.DAY_NAMES, "hi": derive.DAY_NAMES_DEVA,
    "mr": ("सोमवार", "मंगळवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"),
    "gu": ("સોમવાર", "મંગળવાર", "બુધવાર", "ગુરુવાર", "શુક્રવાર", "શનિવાર", "રવિવાર"),
}
ALL = {"roman": "saaton din", "en": "all 7 days", "hi": "सातों दिन", "mr": "सातही दिवस", "gu": "સાતેય દિવસ"}
TO = {"roman": " se ", "en": " to ", "hi": " से ", "mr": " ते ", "gu": "થી "}

Q = {
    "dates": {"hi": ("Kis tareekh se kis tareekh tak kaam kiya? Jaise 1 July se 14 July.",
                     "किस तारीख़ से किस तारीख़ तक काम किया? जैसे 1 जुलाई से 14 जुलाई।"),
              "en-mix": "From which date to which date did you work? For example, 1 July to 14 July.",
              "mr": "कोणत्या तारखेपासून कोणत्या तारखेपर्यंत काम केलं? जसं 1 जुलै ते 14 जुलै.",
              "gu": "કઈ તારીખથી કઈ તારીખ સુધી કામ કર્યું? જેમ કે 1 જુલાઈથી 14 જુલાઈ."},
    "month": {"hi": ("Kaunsa mahina aur saal? Jaise February 2026.", "कौन-सा महीना और साल? जैसे फ़रवरी 2026।"),
              "en-mix": "Which month and year? For example, February 2026.",
              "mr": "कोणता महिना आणि वर्ष? जसं फेब्रुवारी 2026.",
              "gu": "કયો મહિનો અને વર્ષ? જેમ કે ફેબ્રુઆરી 2026."},
    "months": {"hi": ("Kis mahine se kis mahine tak? Jaise July 2026 se December 2026.",
                      "किस महीने से किस महीने तक? जैसे जुलाई 2026 से दिसंबर 2026।"),
               "en-mix": "From which month to which month? For example, July 2026 to December 2026.",
               "mr": "कोणत्या महिन्यापासून कोणत्या महिन्यापर्यंत? जसं जुलै 2026 ते डिसेंबर 2026.",
               "gu": "કયા મહિનાથી કયા મહિના સુધી? જેમ કે જુલાઈ 2026થી ડિસેમ્બર 2026."},
    "weeks": {"hi": ("Hafte mein kitne din kaam kiya, aur kitne hafte kaam kiya?",
                     "हफ़्ते में कितने दिन काम किया, और कितने हफ़्ते काम किया?"),
              "en-mix": "How many days a week did you work, and for how many weeks?",
              "mr": "आठवड्यात किती दिवस काम केलं, आणि किती आठवडे?",
              "gu": "અઠવાડિયે કેટલા દિવસ કામ કર્યું, અને કેટલા અઠવાડિયા?"},
    "per_week": {"hi": ("Hafte mein kitne din kaam kiya?", "हफ़्ते में कितने दिन काम किया?"),
                 "en-mix": "How many days a week did you work?",
                 "mr": "आठवड्यात किती दिवस काम केलं?",
                 "gu": "અઠવાડિયે કેટલા દિવસ કામ કર્યું?"},
    "weekdays": {"hi": ("Hafte mein kaunse din kaam kiya? Somvaar se Shukravaar, ya sab saat din?",
                        "हफ़्ते में कौन-से दिन काम किया? सोमवार से शुक्रवार, या सब सात दिन?"),
                 "en-mix": "Which days of the week did you work? Monday to Friday, or all seven days?",
                 "mr": "आठवड्यात कोणते दिवस काम केलं? सोमवार ते शुक्रवार, की सातही दिवस?",
                 "gu": "અઠવાડિયામાં કયા દિવસ કામ કર્યું? સોમવારથી શુક્રવાર, કે સાતેય દિવસ?"},
    "range_days": {"hi": ("Is avadhi mein aapne kitne din kaam kiya?",
                          "इस अवधि में आपने कितने दिन काम किया?"),
                   "en-mix": "How many days did you actually work in this period?",
                   "mr": "या कालावधीत तुम्ही किती दिवस काम केलं?",
                   "gu": "આ સમયગાળામાં તમે કેટલા દિવસ કામ કર્યું?"},
    "range_days_simple": {"hi": ("Kul kitne din? Jaise 10, 12, 14.",
                                 "कुल कितने दिन? जैसे 10, 12, 14।"),
                          "en-mix": "How many days in total? For example, 10, 12, or 14.",
                          "mr": "एकूण किती दिवस? जसं 10, 12, 14.",
                          "gu": "કુલ કેટલા દિવસ? જેમ કે 10, 12, 14."},
}


# Wage questions asked instead of assumed (a weekly wage's days a week, a month's working days, overtime weeks)
Q.update({
    "rate_amount_month": {"hi": ("Mahine ki mazdoori kitni thi?", "महीने की मज़दूरी कितनी थी?"),
                          "en-mix": "How much was the monthly wage?", "mr": "महिन्याची मजुरी किती होती?",
                          "gu": "મહિનાની મજૂરી કેટલી હતી?"},
    "rate_amount_week": {"hi": ("Hafte ki mazdoori kitni thi?", "हफ़्ते की मज़दूरी कितनी थी?"),
                         "en-mix": "How much was the weekly wage?", "mr": "आठवड्याची मजुरी किती होती?",
                         "gu": "અઠવાડિયાની મજૂરી કેટલી હતી?"},
    "rate_amount_day": {"hi": ("Roz ki mazdoori kitni thi?", "रोज़ की मज़दूरी कितनी थी?"),
                        "en-mix": "How much was the pay per day?", "mr": "रोजची मजुरी किती होती?",
                        "gu": "રોજની મજૂરી કેટલી હતી?"},
    "rate_amount_job": {"hi": ("Poore kaam ke kitne tay hue the?", "पूरे काम के कितने तय हुए थे?"),
                        "en-mix": "How much was agreed for the whole job?", "mr": "पूर्ण कामाचे किती ठरले होते?",
                        "gu": "આખા કામના કેટલા નક્કી થયા હતા?"},
    "week_days": {"hi": ("Aapke hafte mein normally kitne din kaam hota hai?",
                         "आपके हफ़्ते में आम तौर पर कितने दिन काम होता है?"),
                  "en-mix": "In a normal week, how many days do you work?",
                  "mr": "तुमच्या आठवड्यात साधारण किती दिवस काम असतं?",
                  "gu": "તમારા અઠવાડિયામાં સામાન્ય રીતે કેટલા દિવસ કામ હોય છે?"},
    "work_month": {"hi": ("Kaunsa mahina tha? Jaise February 2026. Ya mahine mein kitne kaam ke din tay the?",
                          "कौन-सा महीना था? जैसे फ़रवरी 2026। या महीने में कितने काम के दिन तय थे?"),
                   "en-mix": "Which month was it? For example, February 2026. Or how many working days did the month have?",
                   "mr": "कोणता महिना होता? जसं फेब्रुवारी 2026. की महिन्यात किती कामाचे दिवस ठरले होते?",
                   "gu": "કયો મહિનો હતો? જેમ કે ફેબ્રુઆરી 2026. કે મહિનામાં કેટલા કામના દિવસ નક્કી હતા?"},
    "month_days_worked": {"hi": ("Is mahine mein aapne kitne kaam ke din kaam kiya?",
                                 "इस महीने में आपने कितने काम के दिन काम किया?"),
                          "en-mix": "How many working days did you work this month?",
                          "mr": "या महिन्यात तुम्ही किती कामाचे दिवस काम केलं?",
                          "gu": "આ મહિનામાં તમે કેટલા કામના દિવસ કામ કર્યું?"},
    "ot_month": {"hi": ("Kaunsa mahina? Jaise February 2026.", "कौन-सा महीना? जैसे फ़रवरी 2026।"),
                 "en-mix": "Which month? For example, February 2026.",
                 "mr": "कोणता महिना? जसं फेब्रुवारी 2026.",
                 "gu": "કયો મહિનો? જેમ કે ફેબ્રુઆરી 2026."},
    "ot_weeks": {"hi": ("Kitne hafte kaam kiya?", "कितने हफ़्ते काम किया?"),
                 "en-mix": "How many weeks did you work?",
                 "mr": "किती आठवडे काम केलं?",
                 "gu": "કેટલા અઠવાડિયા કામ કર્યું?"},
})


def weekly_split(lang, weekly, per_week, daily):
    """ "₹5,000 a week over 6 working days: ₹833 a day." — the worker said both numbers; Python divided."""
    if not supported(lang):
        return None
    w, n, d = derive._fmt(weekly), derive._fmt(per_week), derive._fmt(daily)
    return _out(lang, {"hi": (f"Hafte ke {w} ko {n} kaam ke din se baanta: roz ke {d}. ",
                              f"हफ़्ते के {w} को {n} काम के दिन से बाँटा: रोज़ के {d}। "),
                       "en-mix": f"₹{w} a week over {n} working days: ₹{d} a day. ",
                       "mr": f"आठवड्याचे {w} {n} कामाच्या दिवसांत वाटले: रोजचे {d}. ",
                       "gu": f"અઠવાડિયાના {w} ને {n} કામના દિવસમાં વહેંચ્યા: રોજના {d}. "})


def full_week(lang, weekly, per_week, weeks, assumed=False):
    """ "You worked all 6 days of the week: the full weekly wage, ₹5,000." — whole weeks are never split into days.
    assumed: the worker did not say their days a week, so the usual 6-day week is said out loud first."""
    if not supported(lang):
        return None
    w, n = f"{round(weekly):,}", derive._fmt(per_week)
    if assumed:
        lead = full_week(lang, weekly, per_week, weeks)
        pre = {"hi": (f"Aam {n} din ka hafta maana. ", f"आम {n} दिन का हफ़्ता माना। "),
               "en-mix": f"Taking a normal {n}-day week. ", "mr": f"नेहमीचा {n} दिवसांचा आठवडा धरला. ",
               "gu": f"સામાન્ય {n} દિવસનું અઠવાડિયું ગણ્યું. "}
        first = _out(lang, pre)
        return tuple(a + b for a, b in zip(first, lead)) if isinstance(lead, tuple) else first + lead
    if weeks == 1:
        return _out(lang, {"hi": (f"Hafte ke poore {n} din kaam kiya: poori hafte ki mazdoori, {w}. ",
                                  f"हफ़्ते के पूरे {n} दिन काम किया: पूरे हफ़्ते की मज़दूरी, {w}। "),
                           "en-mix": f"You worked all {n} days of the week: the full weekly wage, ₹{w}. ",
                           "mr": f"आठवड्याचे पूर्ण {n} दिवस काम केलं: पूर्ण आठवड्याची मजुरी, {w}. ",
                           "gu": f"અઠવાડિયાના પૂરા {n} દિવસ કામ કર્યું: પૂરા અઠવાડિયાની મજૂરી, {w}. "})
    k = derive._fmt(weeks)
    return _out(lang, {"hi": (f"{k} poore hafte kaam kiya: {k} × {w}. ", f"{k} पूरे हफ़्ते काम किया: {k} × {w}। "),
                       "en-mix": f"You worked {k} full weeks: {k} × ₹{w}. ",
                       "mr": f"{k} पूर्ण आठवडे काम केलं: {k} × {w}. ",
                       "gu": f"{k} પૂરા અઠવાડિયા કામ કર્યું: {k} × {w}. "})


def extra_day(lang, worked, per_week, daily):
    """The days beyond a normal week: asked, never assumed to be paid at the same rate."""
    if not supported(lang):
        return None
    x = derive._fmt(worked - per_week)
    w, n, d = derive._fmt(worked), derive._fmt(per_week), derive._fmt(daily)
    return _out(lang, {"hi": (f"Is hafte {w} din kaam kiya, aam {n} din se {x} zyada. Extra din ke paise bhi {d} roz ke "
                              f"hisaab se tay the, ya alag? Alag the to kitne?",
                              f"इस हफ़्ते {w} दिन काम किया, आम {n} दिन से {x} ज़्यादा। एक्स्ट्रा दिन के पैसे भी {d} रोज़ के "
                              f"हिसाब से तय थे, या अलग? अलग थे तो कितने?"),
                       "en-mix": f"You worked {w} days this week, {x} more than your normal {n}. Was the extra day paid "
                                 f"at the same {d} rupees a day, or a different amount? If different, how much?",
                       "mr": f"या आठवड्यात {w} दिवस काम केलं, नेहमीच्या {n} पेक्षा {x} जास्त. जास्तीच्या दिवसाचे पैसे "
                             f"पण रोज {d} प्रमाणे ठरले होते, की वेगळे? वेगळे असतील तर किती?",
                       "gu": f"આ અઠવાડિયે {w} દિવસ કામ કર્યું, સામાન્ય {n} કરતાં {x} વધારે. વધારાના દિવસના પૈસા પણ "
                             f"રોજ {d} પ્રમાણે નક્કી હતા, કે અલગ? અલગ હોય તો કેટલા?"})


def supported(lang):
    return (lang or "hi") in LANGS


def _out(lang, by_lang):
    lang = "hi" if lang in (None, "hi-roman") else lang
    v = by_lang[lang]
    if lang == "hi":
        return v
    return _made(v) if lang == "en-mix" else (v, v)


def rate_kind(lang, v):
    """"10,000 mahine ka hai, hafte ka, roz ka, ya poore kaam ka total?" for an amount said with no type."""
    from wage_math import format_inr
    m = format_inr(v)
    return _out(lang, {"hi": (f"{m} mahine ka hai, hafte ka, roz ka, ya poore kaam ka total?",
                              f"{m} महीने का है, हफ़्ते का, रोज़ का, या पूरे काम का टोटल?"),
                       "en-mix": f"Is {m} per month, per week, per day, or the total for the whole job?",
                       "mr": f"{m} महिन्याचे आहेत, आठवड्याचे, रोजचे, की पूर्ण कामाचे एकूण?",
                       "gu": f"{m} મહિનાના છે, અઠવાડિયાના, રોજના, કે આખા કામના કુલ?"})


def daily_taken(lang, v):
    """"Theek hai, ₹700 roz. " after "roz" answered the type of an amount said the turn before."""
    from wage_math import format_inr
    m = format_inr(v)
    return tuple(x + " " for x in _out(lang, {"hi": (f"Theek hai, {m} roz.", f"ठीक है, {m} रोज़।"),
                                               "en-mix": f"Okay, {m} a day.", "mr": f"ठीक आहे, {m} रोज.",
                                               "gu": f"ઠીક છે, {m} રોજ."}))


def question(lang, kind):
    """One of Q's questions in the session language, or None for a language without these lines."""
    return _out(lang, Q[kind]) if supported(lang) else None


def range_fallback(lang, n):
    """Fallback read-back after two 'pata nahi' on a date range: states the calendar days N and asks for a yes."""
    if not supported(lang):
        return (f"Main {n} din maan raha hoon. Sahi hai?", f"मैं {n} दिन मान रहा हूँ। सही है?")
    return _out(lang, {
        "hi": (f"Main {n} din maan raha hoon. Sahi hai?", f"मैं {n} दिन मान रहा हूँ। सही है?"),
        "en-mix": f"I am taking {n} days. Is that correct?",
        "mr": f"मी {n} दिवस धरतो. बरोबर आहे?",
        "gu": f"હું {n} દિવસ ગણું છું. બરાબર છે?",
    })


def monthly_said(lang, amount):
    """"Aapki mahine ki mazdoori ₹2,000 thi. " for a monthly wage, never the ₹77 a day it would split into."""
    from wage_math import format_inr
    m = format_inr(amount)
    if not supported(lang):
        return (f"Aapki mahine ki mazdoori {m} thi. ", f"आपकी महीने की मज़दूरी {m} थी। ")
    return tuple(x + " " for x in _out(lang, {
        "hi": (f"Aapki mahine ki mazdoori {m} thi.", f"आपकी महीने की मज़दूरी {m} थी।"),
        "en-mix": f"Your monthly wage was {m}.",
        "mr": f"तुमची महिन्याची मजुरी {m} होती.",
        "gu": f"તમારી મહિનાની મજૂરી {m} હતી.",
    }))


def advance_exceeds_q(lang, adv, expected):
    """Warning question before read-back when advance exceeds total expected earnings."""
    from wage_math import format_inr
    a, e = format_inr(adv), format_inr(expected)
    if not supported(lang):
        return (f"Aapka advance {a} aapki kamaai {e} se zyada hai. Kya yeh sahi hai?",
                f"आपका एडवांस {a} आपकी कमाई {e} से ज़्यादा है। क्या यह सही है?")
    return _out(lang, {
        "hi": (f"Aapka advance {a} aapki kamaai {e} se zyada hai. Kya yeh sahi hai?",
               f"आपका एडवांस {a} आपकी कमाई {e} से ज़्यादा है। क्या यह सही है?"),
        "en-mix": f"Your advance {a} is more than your earnings {e}. Is that correct?",
        "mr": f"तुमचा ॲडव्हान्स {a} तुमच्या कमाईपेक्षा {e} जास्त आहे. हे बरोबर आहे का?",
        "gu": f"તમારો એડવાન્સ {a} તમારી કમાણી {e} કરતાં વધારે છે. શું આ સાચું છે?",
    })


def _date(iso, key):
    d = date.fromisoformat(iso)
    month = MONTHS["roman" if key in ("roman", "en") else key][d.month - 1]
    return f"{d.day} {month} {d.year}"


def _month(year, month, key):
    return f"{MONTHS['roman' if key in ('roman', 'en') else key][month - 1]} {year}"


def _days(days, key):
    days = sorted(days)
    if len(days) == 7:
        return ALL[key]
    names = DAYS[key]
    if len(days) > 2 and days == list(range(days[0], days[-1] + 1)):
        return names[days[0]] + TO[key] + names[days[-1]]
    return ", ".join(names[d] for d in days)


ASK = {"hi": (" Sahi hai?", " सही है?"), "en-mix": " Is that correct?", "mr": " बरोबर आहे?", "gu": " બરાબર છે?"}
ASK_OR_EXACT = {"hi": (" Sahi hai, ya aap exact bata sakte hain?", " सही है, या आप ठीक-ठीक बता सकते हैं?"),
                "en-mix": " Is that correct, or can you tell me exactly?", "mr": " बरोबर आहे, की नेमकं सांगू शकता?",
                "gu": " બરાબર છે, કે ચોક્કસ કહી શકો?"}


def _ask(lines, asks, ask):
    """Each language's statement, with its question when `ask` (the agent's read-back asks once, at its end)."""
    if not ask:
        return lines
    return {k: (v[0] + asks[k][0], v[1] + asks[k][1]) if k == "hi" else v + asks[k] for k, v in lines.items()}


def confirm(lang, entry, ask=True):
    """The read-back for a day count counted on the calendar ("dates" / "month"), or None."""
    if not supported(lang) or entry.get("path") not in ("dates", "month"):
        return None
    cal, v = entry["calendar"], entry["value"]
    if entry["path"] == "dates" and cal.get("approx"):
        # days a week but not which days: (days ÷ 7) × days a week, "kareeb" ("…16 din, hafte mein 4 din — kareeb 9 din")
        span = {k: _date(cal["start"], k) + TO[k] + _date(cal["end"], k) for k in DAYS}
        t, p = cal["total"], derive._fmt(cal["days_per_week"])
        lines = {"hi": (f"{span['roman']}, {t} din, hafte mein {p} din — kareeb {v} din.",
                        f"{span['hi']}, {t} दिन, हफ़्ते में {p} दिन — क़रीब {v} दिन।"),
                 "en-mix": f"{span['en']}: {t} days, {p} days a week — about {v} days.",
                 "mr": f"{span['mr']}: {t} दिवस, आठवड्यात {p} दिवस — साधारण {v} दिवस.",
                 "gu": f"{span['gu']}: {t} દિવસ, અઠવાડિયે {p} દિવસ — આશરે {v} દિવસ."}
        return _out(lang, _ask(lines, ASK, ask))
    if entry["path"] == "dates":
        if cal.get("alternate"):
            w = {"roman": "ek din chhod ke", "en": "every other day", "hi": "एक दिन छोड़ के", "mr": "एक दिवसाआड",
                 "gu": "એકાંતરે"}
        else:
            w = {k: _days(cal["weekdays"], k) for k in DAYS}
        span = {k: _date(cal["start"], k) + TO[k] + _date(cal["end"], k) for k in DAYS}
        t = cal["total"]
        lines = {"hi": (f"{span['roman']} tak, {t} din, {w['roman']} — matlab {v} kaam ke din.",
                        f"{span['hi']} तक, {t} दिन, {w['hi']} — मतलब {v} काम के दिन।"),
                 "en-mix": f"{span['en']}: {t} days, {w['en']} — that is {v} working days.",
                 "mr": f"{span['mr']}: {t} दिवस, {w['mr']} — म्हणजे {v} कामाचे दिवस.",
                 "gu": f"{span['gu']}: {t} દિવસ, {w['gu']} — એટલે {v} કામના દિવસ."}
    else:
        m = {k: _month(cal["year"], cal["month"], k) for k in DAYS}
        w = {k: _days(cal["weekdays"], k) for k in DAYS}
        lines = {"hi": (f"{m['roman']} mein {v} kaam ke din ({w['roman']}).",
                        f"{m['hi']} में {v} काम के दिन ({w['hi']})।"),
                 "en-mix": f"{m['en']} has {v} working days ({w['en']}).",
                 "mr": f"{m['mr']} मध्ये {v} कामाचे दिवस ({w['mr']}).",
                 "gu": f"{m['gu']}માં {v} કામના દિવસ ({w['gu']})."}
    return _out(lang, _ask(lines, ASK, ask))


def assumption(lang, entry, period, freq, ask=True):
    """The fallback read-back, said only after the worker could not give dates: the assumption out loud, then
    "is that correct, or can you tell me exactly?". None for other languages or entries."""
    if not supported(lang) or not entry.get("assumption_used") or not period:
        return None
    v = entry["value"]
    n, _ = derive._period_text(period)
    unit = period.get("unit")
    if unit == "month" and freq:
        d = derive._fmt(freq["days_per_week"])
        w = derive.WEEKS_PER_MONTH
        lines = {"hi": (f"Aapne kaha {n} mahine, hafte mein {d} din, par exact tareekh nahi batayi. Main mahine ke "
                        f"{w} hafte maan raha hoon — matlab kareeb {v} din.",
                        f"आपने कहा {n} महीने, हफ़्ते में {d} दिन, पर सही तारीख़ नहीं बताई। मैं महीने के {w} हफ़्ते मान रहा "
                        f"हूँ — मतलब क़रीब {v} दिन।"),
                 "en-mix": f"You said {n} months, {d} days a week, but not the exact dates. I am taking {w} weeks "
                           f"a month — that is about {v} days.",
                 "mr": f"तुम्ही {n} महिने, आठवड्यात {d} दिवस सांगितलं, पण नेमक्या तारखा नाही. मी महिन्याचे {w} आठवडे "
                       f"धरतो — म्हणजे सुमारे {v} दिवस.",
                 "gu": f"તમે {n} મહિના, અઠવાડિયે {d} દિવસ કહ્યું, પણ ચોક્કસ તારીખ નહીં. હું મહિનાના {w} અઠવાડિયા "
                       f"ગણું છું — એટલે આશરે {v} દિવસ."}
    elif unit == "month":
        w = derive.WORK_DAYS_PER_MONTH
        lines = {"hi": (f"Aapne kaha {n} mahine, par exact din nahi bataye. Main {w} kaam ke din per month maan raha "
                        f"hoon — matlab kareeb {v} din.",
                        f"आपने कहा {n} महीने, पर सही दिन नहीं बताए। मैं महीने के {w} काम के दिन मान रहा हूँ — मतलब "
                        f"क़रीब {v} दिन।"),
                 "en-mix": f"You said {n} months, but not the exact days. I am taking {w} working days a month — "
                           f"that is about {v} days.",
                 "mr": f"तुम्ही {n} महिने सांगितलं, पण नेमके दिवस नाही. मी महिन्याचे {w} कामाचे दिवस धरतो — म्हणजे "
                       f"सुमारे {v} दिवस.",
                 "gu": f"તમે {n} મહિના કહ્યું, પણ ચોક્કસ દિવસ નહીં. હું મહિનાના {w} કામના દિવસ ગણું છું — એટલે "
                       f"આશરે {v} દિવસ."}
    elif unit == "week":
        w = derive.DEFAULT_DAYS_PER_WEEK
        lines = {"hi": (f"Aapne kaha {n} hafte, par exact din nahi bataye. Main hafte ke {w} kaam ke din maan raha "
                        f"hoon — matlab {v} din.",
                        f"आपने कहा {n} हफ़्ते, पर सही दिन नहीं बताए। मैं हफ़्ते के {w} काम के दिन मान रहा हूँ — मतलब "
                        f"{v} दिन।"),
                 "en-mix": f"You said {n} weeks, but not the exact days. I am taking {w} working days a week — "
                           f"that is {v} days.",
                 "mr": f"तुम्ही {n} आठवडे सांगितलं, पण नेमके दिवस नाही. मी आठवड्याचे {w} कामाचे दिवस धरतो — म्हणजे "
                       f"{v} दिवस.",
                 "gu": f"તમે {n} અઠવાડિયા કહ્યું, પણ ચોક્કસ દિવસ નહીં. હું અઠવાડિયાના {w} કામના દિવસ ગણું છું — એટલે "
                       f"{v} દિવસ."}
    else:
        return None
    return _out(lang, _ask(lines, ASK_OR_EXACT, ask))
