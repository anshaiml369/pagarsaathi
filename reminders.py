"""Promised dates and calendar reminders. "manager kal dega" -> tomorrow, as an .ics file (RFC 5545) the worker's own
calendar opens. No outside service. Dates are India's (the server runs on UTC, where "kal" can be a different day)."""
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
REMIND_DAYS = 7                        # "mujhe yaad dilana": a week from today
N = lambda s: unicodedata.normalize("NFC", s)  # noqa: E731

_WILL = re.compile(N(r"\b(?:dega|degi|denge|de ?dega|de ?denge|dunga|doonga|karega|karenge|milega|milenge|will|'ll|promis\w*|going to)\b|"
                     r"देगा|देगी|देंगे|दूँगा|दूंगा|करेगा|मिलेगा|मिलेंगे|देईल|देतील|देणार|मिळेल|मिळतील|આપશે|આપીશ|મળશે|દેશે"), re.I)
_SAID = re.compile(N(r"\b(?:bola|bola hai|kaha|kaha hai|said|told)\b|बोला|कहा|म्हणाला|म्हणाले|કહ્યું|બોલ્યો"), re.I)
_PAST_OR_NO = re.compile(N(r"\b(?:nahi|nahin|nai|not|won't|never|mana|refus\w*|diya|diye|mila|mile|gave|paid|got|tha|thi)\b|"
                           r"नहीं|मना|दिया|दिए|मिला|मिले|था|थी|नाही|दिले|दिला|मिळाल|નહીં|નથી|આપ્યા|મળ્યા"), re.I)
_DAYS = (
    (2, r"\bpars(?:on|o|oon)\b|\bday after tomorrow\b|परसों|परसो|परवा|પરમ દિવસે|પરમદિવસે"),
    (1, r"\bkal\b|\btomorrow\b|कल|उद्या|કાલે|આવતીકાલે"),
    (7, r"\bagle (?:hafte|haft[ae]|week)\b|\bnext week\b|अगले हफ़्ते|अगले हफ्ते|पुढच्या आठवड्यात|पुढील आठवड्यात|આવતા અઠવાડિયે|આવતા અઠવાડિયામાં"),
    (30, r"\bagle mahine\b|\bnext month\b|अगले महीने|पुढच्या महिन्यात|આવતા મહિને"),
    (0, r"\baaj\b|\btoday\b|\btonight\b|\bshaam ko\b|आज|આજે"),
)
_WEEKDAYS = (r"\bmonday\b|\bsomvaa?r\b|सोमवार|સોમવાર", r"\btuesday\b|\bmangalvaa?r\b|मंगलवार|मंगळवार|મંગળવાર",
             r"\bwednesday\b|\bbudhvaa?r\b|बुधवार|બુધવાર", r"\bthursday\b|\b(?:guruvaa?r|veervaar)\b|गुरुवार|गुरूवार|ગુરુવાર",
             r"\bfriday\b|\bshukravaa?r\b|\bshukrvaa?r\b|शुक्रवार|શુક્રવાર", r"\bsaturday\b|\bshani(?:vaa?r|char)\b|शनिवार|શનિવાર",
             r"\bsunday\b|\b(?:ravivaa?r|itvaa?r)\b|रविवार|इतवार|રવિવાર")
_IN_DAYS = re.compile(N(r"\bin (\d{1,2}) days?\b|\b(\d{1,2}) (?:din|days?|दिन|दिवसां\w*|દિવસ\w*)\s*(?:mein|me|baad|later|में|बाद|त|नी|માં|પછી)(?!\w)"), re.I)
_ON_DATE = re.compile(N(r"\b(\d{1,2})\s*(?:tarikh|tareekh|taarikh|तारीख|તારીખ)"), re.I)
_REMIND = re.compile(N(r"\byaad\s+(?:dil\w*|kara\w*)|\bremind me\b|\bset a reminder\b|\breminder (?:laga|set|de)\w*|याद\s+(?:दिला|करा)|आठवण\s+(?:कर|द्या|दे)|યાદ\s+(?:અપાવ|કરાવ|દેવડાવ)"), re.I)


def today():
    return datetime.now(IST).date()


def wants_reminder(text):
    return bool(_REMIND.search(N(text or "")))


def promised(text, now=None):
    """The date someone promised to pay by, or None. It needs a promise ("dega", "will pay", "usne bola kal") and a day.
    "kal diya" (paid yesterday) and "kal nahi dega" are not promises."""
    t, now = N((text or "").lower()), now or today()
    will = _WILL.search(t) or _WILL5.search(t)
    if _PAST_OR_NO.search(t) or not (will or (_SAID.search(t) and not re.search(r"\d{3}", t))):
        return None
    m = _IN_DAYS.search(t)
    if m:
        return now + timedelta(days=int(m.group(1) or m.group(2)))
    m = _ON_DATE.search(t)
    if m and 1 <= int(m.group(1)) <= 31:
        day, d = int(m.group(1)), now
        for _ in range(62):                         # the next such date, skipping months without it
            if d.day == day:
                return d
            d += timedelta(days=1)
        return None
    for n, rx in _DAYS:
        if re.search(N(rx), t):
            return now + timedelta(days=n)
    for i, rx in enumerate(_WEEKDAYS):
        if re.search(N(rx), t):
            return now + timedelta(days=(i - now.weekday()) % 7 or 7)
    return None


# ---------- what the agent says ----------

_MONTHS = {"en-mix": "January February March April May June July August September October November December".split(),
           "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(),
           "mr": "जानेवारी फेब्रुवारी मार्च एप्रिल मे जून जुलै ऑगस्ट सप्टेंबर ऑक्टोबर नोव्हेंबर डिसेंबर".split(),
           "gu": "જાન્યુઆરી ફેબ્રુઆરી માર્ચ એપ્રિલ મે જૂન જુલાઈ ઓગસ્ટ સપ્ટેમ્બર ઓક્ટોબર નવેમ્બર ડિસેમ્બર".split()}
LINES = {
    "promise": {"en-mix": "Noted: payment is promised by {d}. Press the calendar button below and your phone will remind you.",
                "hi-roman": "Note kar liya: {d} tak paise dene ko kaha hai. Neeche calendar wala button dabaiye, phone yaad dilayega.",
                "hi": "नोट कर लिया: {d} तक पैसे देने को कहा है। नीचे कैलेंडर वाला बटन दबाइए, फ़ोन याद दिलाएगा।",
                "mr": "नोंद केली: {d} पर्यंत पैसे देण्याचं सांगितलं आहे. खालचं कॅलेंडरचं बटण दाबा, फोन आठवण करून देईल.",
                "gu": "નોંધ્યું: {d} સુધીમાં પૈસા આપવાનું કહ્યું છે. નીચેનું કૅલેન્ડરનું બટન દબાવો, ફોન યાદ અપાવશે."},
    "early": {"en-mix": "Noted: payment is promised by {d}.", "hi-roman": "Note kar liya: {d} tak paise dene ko kaha hai.",
              "hi": "नोट कर लिया: {d} तक पैसे देने को कहा है।", "mr": "नोंद केली: {d} पर्यंत पैसे देण्याचं सांगितलं आहे.",
              "gu": "નોંધ્યું: {d} સુધીમાં પૈસા આપવાનું કહ્યું છે."},
    "remind": {"en-mix": "All right, a reminder for {d}. Press the calendar button below.",
               "hi-roman": "Theek hai, {d} ke liye yaad dilana. Neeche calendar wala button dabaiye.",
               "hi": "ठीक है, {d} के लिए रिमाइंडर। नीचे कैलेंडर वाला बटन दबाइए।",
               "mr": "ठीक आहे, {d} साठी आठवण. खालचं कॅलेंडरचं बटण दाबा.", "gu": "ઠીક છે, {d} માટે યાદ. નીચેનું કૅલેન્ડરનું બટન દબાવો."},
    "save_first": {"en-mix": "Save the case first, then I can make the reminder. I have ticked Save; press Do it.",
                   "hi-roman": "Pehle case save kijiye, phir yaad dilane ka button aayega. Save chun diya hai, ab Kar dijiye dabaiye.",
                   "hi": "पहले केस सेव कीजिए, फिर याद दिलाने का बटन आएगा। सेव चुन दिया है, अब कर दीजिए दबाइए।",
                   "mr": "आधी केस सेव्ह करा, मग आठवणीचं बटण येईल. सेव्ह निवडलं आहे, आता करून द्या दाबा.",
                   "gu": "પહેલાં કેસ સેવ કરો, પછી યાદ અપાવવાનું બટન આવશે. સેવ પસંદ કર્યું છે, હવે કરી આપો દબાવો."},
}


import lang5  # noqa: E402

# Bengali, Kannada, Punjabi, Tamil, Telugu (lang5/): the lines, the month names, "will pay" and "tomorrow"
_WILL5 = re.compile(N("|".join(t["words"]["promise"] for t in lang5.T.values())))
_DAYS += ((1, "|".join(t["words"]["tomorrow"] for t in lang5.T.values())),)
for _c in lang5.CODES:
    _MONTHS[_c] = list(lang5.T[_c]["months"])
    for _k in LINES:
        LINES[_k][_c] = lang5.T[_c]["reminders"][_k]


def say_date(d, lang):
    return f"{d.day} {_MONTHS.get(lang, _MONTHS['en-mix'])[d.month - 1]}"


def line(kind, lang, d=None):
    """(shown, spoken) in the session language; Hindi as (Roman, Devanagari)."""
    w = LINES[kind]
    if lang == "hi":
        return (w["hi-roman"].format(d=d and say_date(d, "en-mix")), w["hi"].format(d=d and say_date(d, "hi")))
    return (w.get(lang, w["en-mix"]).format(d=d and say_date(d, lang)),) * 2


# ---------- the .ics file ----------

def _esc(s):
    for ch in ("\\", ";", ","):
        s = str(s).replace(ch, "\\" + ch)
    return s.replace("\n", "\\n")


def _fold(text):
    """RFC 5545 3.1: no line over 75 bytes; a continuation starts with a space. Never splits a character."""
    out, cur, size = [], "", 0
    for ch in text:
        n = len(ch.encode())
        if size + n > 75:
            out.append(cur)
            cur, size = " ", 1
        cur += ch
        size += n
    return "\r\n".join(out + [cur])


def ics(case_id, day, description=""):
    """One all-day event on `day`, with an alert at 9 in the morning. The summary is the case ID."""
    day = date.fromisoformat(day) if isinstance(day, str) else day
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    uid = f"{re.sub(r'[^A-Za-z0-9-]', '', case_id)}-{day:%Y%m%d}@pagarsaathi"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//PagarSaathi//Reminder//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             "BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
             f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}", f"SUMMARY:{_esc('PagarSaathi ' + case_id)}",
             f"DESCRIPTION:{_esc(description)}", "TRANSP:TRANSPARENT", "BEGIN:VALARM", "ACTION:DISPLAY",
             f"DESCRIPTION:{_esc('PagarSaathi ' + case_id)}", "TRIGGER;RELATED=START:PT9H", "END:VALARM", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(_fold(x) for x in lines) + "\r\n"
