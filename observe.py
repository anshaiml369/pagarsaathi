"""Rule-based observation reader: what the worker said, tagged by type (see derive.py). No maths.

Used with no API key (and as a backstop to the LLM's observations). It reads periods ("kuch 5-6
mahine", "teen hafte", "aadha mahina"), weekly frequency ("har hafte ke paanch din", "7 din mein se
5 din", "sirf Sunday chhutti", "alternate din"), rates per day/week/month/trip and ranges
("600-700 roz"), deductions, bonuses, and context (health, threat, questions, emotion, legal).
Plain "6 din" / "700 roz" / "500 advance" / "3000 mile" are tagged too.
"""
import re
import unicodedata

from hinglish_numbers import _number_groups, parse_yes_no, plain, says_none, tokens

N = lambda *ws: {unicodedata.normalize("NFC", w) for w in ws}  # noqa: E731

MONTH = N("mahina", "mahine", "mahino", "mahinon", "month", "months", "monthly", "mahinewar", "masik", "मासिक", "महीना", "महीने", "महीनों", "महिना", "महिने", "મહિનો", "મહિના",
          "महिन्याचे", "महिन्याचा", "महिन्याची", "महिन्याला", "મહિનાના", "મહિનાનો", "મહિનાની", "મહિને")
WEEKLY_WAGE = N("weekly", "saptahik", "haftewar", "साप्ताहिक", "सप्ताहिक", "સાપ્તાહિક")
WEEK = N("hafta", "hafte", "hafton", "week", "weeks", "हफ़्ता", "हफ्ता", "हफ़्ते", "हफ्ते", "आठवडा", "आठवडे", "आठवड्यात",
         "आठवड्याला", "आठवड्याचे", "आठवड्याचा", "आठवड्याची", "અઠવાડિયું", "અઠવાડિયા", "અઠવાડિયે",
         "અઠવાડિયાના", "અઠવાડિયાનો", "અઠવાડિયાની")
DAY = N("din", "dino", "dinon", "day", "days", "दिन", "दिनों", "divas", "दिवस", "દિવસ")
YEAR = N("saal", "year", "years", "baras", "साल", "बरस", "varsh")
RATE_DAY = N("roz", "roj", "rozana", "daily", "dihadi", "dihaadi", "रोज़", "रोज", "रोजाना", "रोज़ाना", "दिहाड़ी",
             "majuri", "मजुरी", "rate", "રોજ", "મજૂરી")
TRIP = N("trip", "trips", "chakkar", "fera", "phera", "ट्रिप", "चक्कर", "फेरा")
ADVANCE = N("advance", "advanced", "peshgi", "एडवांस", "पेशगी", "ॲडव्हान्स", "उचल", "એડવાન્સ", "ઉપાડ")
LOAN = N("borrowed", "loan", "udhaar", "udhar", "karz", "karza", "qarz", "karj", "उधार", "कर्ज़", "कर्ज", "लोन", "liya", "liye",
         "लिया", "लिए")
PAID = N("mile", "mila", "mili", "milaa", "mil", "got", "paid", "received", "payment", "मिले", "मिला", "मिली", "मिळाले", "मिळाला",
         "મળ્યા", "મળ્યો", "મળ્યું",
         "upi", "cash", "nakad", "gpay", "phonepe", "paytm", "transfer")
GAVE = N("diye", "diya", "दिए", "दिया")
CUT = N("kata", "kaata", "kate", "kaate", "kaat", "kat", "katauti", "katoti", "deduction", "deductions", "jurmana",
        "fine", "charge", "कटौती", "जुर्माना", "कटे", "काटा", "काटे", "कपात")
BONUS = N("bonus", "inaam", "inam", "इनाम", "बोनस", "extra")
HOUR = N("ghanta", "ghante", "ghanton", "hour", "hours", "hr", "hrs", "घंटा", "घंटे", "घंटों", "तास", "કલાક")
OVERTIME = N("overtime", "ot", "ओवरटाइम", "ओव्हरटाइम", "ઓવરટાઇમ", "extra")
OFF = N("chhutti", "chutti", "off", "छुट्टी", "holiday")
WEEKDAYS = {"sunday": "Sunday", "itwar": "Sunday", "itvaar": "Sunday", "raviwar": "Sunday", "रविवार": "Sunday",
            "इतवार": "Sunday", "monday": "Monday", "somvar": "Monday", "सोमवार": "Monday"}
MONTH_NAMES = {**{n: i for i, n in enumerate(("january", "february", "march", "april", "may", "june", "july",
                                               "august", "september", "october", "november", "december"), 1)},
               "feb": 2, "farvari": 2, "pharvari": 2, "फ़रवरी": 2, "फरवरी": 2, "फेब्रुवारी": 2, "ફેબ્રુઆરી": 2,
               "जनवरी": 1, "मार्च": 3, "अप्रैल": 4, "जून": 6, "जुलाई": 7, "अगस्त": 8, "सितंबर": 9,
               "अक्टूबर": 10, "नवंबर": 11, "दिसंबर": 12}
# Bengali, Kannada, Punjabi, Tamil, Telugu (lang5/)
import lang5  # noqa: E402

MONTH |= lang5.words("month")
WEEK |= lang5.words("week")
DAY |= lang5.words("day")
RATE_DAY |= lang5.words("rate_day")
ADVANCE |= lang5.words("advance")
PAID |= lang5.words("paid")
CUT |= lang5.words("cut")
HOUR |= lang5.words("hour")
OVERTIME |= lang5.words("overtime")
_PER_WEEK5 = re.compile("|".join(N(t["words"]["per_week"]).pop() for t in lang5.T.values()))

CORRECTION = N("nahi", "nahin", "galat", "sorry", "arre", "arey", "actually", "matlab", "asal", "balki", "गलत",
               "नहीं", "बल्कि", "maaf", "correction")
WORK = N("kaam", "work", "worked", "kiya", "kiye", "काम", "gaya", "gaye", "jata", "jaata")

# context categories -> trigger words (multi-word triggers are matched on the joined text)
CONTEXT = (
    ("health", N("hospital", "aspatal", "aspataal", "bimar", "beemar", "bimaar", "bukhar", "sick", "ill", "chot",
                 "injury", "injured", "अस्पताल", "बीमार", "बुखार", "चोट", "accident"), ()),
    ("threat", N("dhamki", "dhamkaya", "dhamka", "threat", "maarega", "maarne", "marne", "pitai", "dhamkate",
                 "धमकी", "मारेगा", "मारने"), ("nikal dega", "nikal dunga", "kaam se nikal", "nikaal dunga", "nikaal dega", "kaam se nikaal", "police bula",
                                                "dekh lunga")),
    ("fear", N("ghabrahat", "ghabra", "darta", "darti", "darr", "घबराहट", "घबरा"),
     ("dar lag", "dar lagta", "dar raha", "darr lag", "डर लग", "डर रहा", "dar ke mare")),
    ("question_govt", N("sarkari", "government", "govt", "सरकारी"), ("sarkar ka", "sarkar ki", "सरकार का")),
    ("absconded", set(), ("bhaag gaya", "bhag gaya", "bhaag gaye", "bhag gaye", "gayab ho gaya", "gayab hai",
                           "phone nahi utha", "phone band", "bhaag nikla", "भाग गया", "गायब")),
    ("question_identity", set(), ("tum kaun", "aap kaun", "kaun ho", "who are you", "तुम कौन", "आप कौन",
                                  "kaun bol", "insaan ho", "robot ho")),
    ("question_cost", set(), ("free hai", "paisa lagega", "paise lagenge", "fees", "kitna lagega", "charge lagega",
                              "फ्री है", "kitne paise lagenge", "free me", "free mein")),
    ("question_privacy", set(), ("data safe", "safe hai", "kisko dikhega", "kaun dekhega", "privacy",
                                 "record rakhoge", "data kahan", "mera data", "डेटा")),
    ("legal_court", N("court", "adalat", "vakeel", "vakil", "lawyer", "कोर्ट", "अदालत", "वकील", "police",
                      "पुलिस", "fir", "case", "shikayat", "shikaayat", "complaint", "शिकायत"),
     ("case karunga", "case karenge")),
    ("legal_proof", N("proof", "saboot", "sabut", "praman", "सबूत", "प्रूफ"), ()),
    ("legal_refusal", set(), ("manna kare", "mana kare", "mana kar", "nahi maane", "nahi mana", "inkaar",
                              "nahi dega to", "na de to", "nahi diya to", "manne se", "इनकार")),
    ("legal_when", set(), ("kitne din mein", "kab tak milega", "kab milega", "kitne dino mein", "kab tak paisa",
                           "कब मिलेगा")),
    ("emotion", N("pareshan", "pareshaan", "tension", "dukhi", "gussa", "thak", "ro", "rona", "majboor",
                  "परेशान", "दुखी", "गुस्सा", "मजबूर"), ("bahut bura", "kya karun", "samajh nahi aa")),
    ("wage_raise", set(), ("pagar badha", "pagar badhao", "salary badha", "tankhwah badha", "पगार बढ़ा",
                           "पगार बढाओ", "increment")),
    ("market_rate", set(), ("market rate", "bazaar bhav", "jo sab ko milta", "sarkari rate", "minimum wage")),
)
_RANGE_JOIN = N("se", "to", "ya", "से", "या", "-", "–", "aur", "or")


def _norm(text):
    return unicodedata.normalize("NFC", (text or "").lower())


def _ranges(chunk):
    """Amount groups in one clause, with adjacent pairs ("5-6", "paanch chhe", "5 se 6", "600 ya 700")
    folded into one range. Returns [(lo, hi, before, after)]."""
    groups = _number_groups(chunk)
    out, i = [], 0
    while i < len(groups):
        v, before, after = groups[i]
        if i + 1 < len(groups):
            v2, before2, after2 = groups[i + 1]
            join = (not after or set(after[:1]) & _RANGE_JOIN) and (not before2 or set(before2[-1:]) & _RANGE_JOIN)
            # "aur" joins a range only for small counts ("5 aur 6 mahine" is rare; "1000 aur 2000 mile" is two)
            and_ok = not (set(after[:1]) | set(before2[-1:])) & N("aur", "or") or v2 <= 12
            close = v < v2 <= max(v * 2, v + 3)
            if join and and_ok and close:
                out.append((v, v2, before, after2))
                i += 2
                continue
        out.append((v, v, before, after))
        i += 1
    return out


def _context(text):
    t = _norm(text)
    words = set(tokens(text))
    found = []
    for cat, keys, phrases in CONTEXT:
        if (keys and words & keys) or any(p in t for p in phrases):
            found.append({"type": "context", "category": cat,
                          "text": next((p for p in phrases if p in t), None) or next(iter(words & keys), cat)})
    return found


def _clauses(text):
    t = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", _norm(text))          # 90,300 -> 90300 before splitting
    return [c for c in re.split(r"[,.;!?।]|\s(?:par|lekin|but|magar)\s", t) if c.strip()]


_FREQ_DIRECT = re.compile(r"(\d)\s*(?:days?|din|दिन)\s+(?:a|per|every|each|in\s+a)\s+week\b|"
                          r"(\d)\s*(?:din|दिन)\s+(?:hafte|हफ्ते|हफ़्ते)\s*(?:mein|me|में)(?!\w)|"
                          r"(?:hafte|हफ्ते|हफ़्ते)\s*(?:mein|me|में)\s*(\d)\s*(?:din|दिन)", re.I)
# "is hafte mein 4 din", "ek hafte mein 6 din", "this week": one named week, so a day count, never days a week
_NAMED_WEEK_BEFORE = re.compile(r"(?:\b(?:is|iss|isi|pichhle|pichle|agle|ek|this|last|one)|इस|इसी|पिछले|अगले|एक)\s*$", re.I)
_PER_WEEK_WORDS = re.compile(r"\b(?:har|every|per)\s+(?:hafte|week)|हर\s+(?:हफ्ते|हफ़्ते)|\bdays?\s+a\s+week\b|"
                             r"(?:hafte|हफ्ते|हफ़्ते)\S*\s+(?:mein|me|में)(?!\w)", re.I)


def extract(text, frame=None):
    """Observations in one utterance. `frame` (optional): {"asking": slot, "days_per_week": n} for
    reading a bare "5 din" as a restated frequency rather than a day count."""
    frame = frame or {}
    text = plain(text)                  # "ek rupaya nahi mila" is nothing, "ek din ka 650" is a daily rate
    # exact dates first; their numbers are blanked so "14 July" is not 14 days and "2026" not ₹2,026
    date_obs, t = read_dates(_norm(text), frame.get("today"))
    words = set(tokens(t))
    obs = list(date_obs)
    has_week = bool(words & WEEK)
    _groups = _number_groups(t)
    correcting = any(set(a[:2]) & N("nahi", "nahin", "नहीं") for _, _, a in _groups[:-1])

    # weekly frequency: "hafte mein 5 din", "har hafte ke paanch din", "7 din mein se 5 din"
    freq = None
    m = re.search(r"(\d+|saat|सात)\s*(?:din|दिन)\s*(?:mein|me|में)\s*(?:se|से)\s*(\d+|\w+)", t)
    if m:
        vals = [v for v, *_ in _number_groups(m.group(0))]
        if len(vals) >= 2 and vals[0] == 7 and 0 < vals[1] <= 7:
            freq = vals[1]
    if freq is None and has_week:
        # a small day count in a sentence about weeks is per week ("har hafte ke paanch din"), unless
        # the sentence only counts weeks and days ("ek hafte mein 6 din" = 6 days in one week)
        # "hafte ke 5000" is the weekly wage, not "in a week": it never turns "is hafte 4 din" into a frequency
        t_freq = re.sub(r"(hafte|हफ्ते|हफ़्ते)\s+(ke|के|ka|का)\s+(?=(?:₹|rs\.?|rupaye)?\s*(?:\d{3,}|\S+\s+(?:hazaar|hazar|sau|हज़ार|हजार|सौ)))",
                        " ", t)
        # "is hafte 4 din", "this week I worked 4 days": one named week, so a day count
        named_week = re.search(r"\b(?:is|iss|pichhle|pichle|this|last)\s+(?:hafte|week)\b(?:\s+[^\W\d]+){0,3}?\s+\S+\s+(?:din|days?)\b|"
                               r"(?:इस|पिछले)\s+(?:हफ्ते|हफ़्ते)(?:\s+[^\W\d]+){0,3}?\s+\S+\s+(?:दिन)", t) \
            and not re.search(r"\b(har|every|हर)\b", t)
        groups = _ranges(t)
        weeks = [lo for lo, hi, _, a in groups if set(a[:1]) & WEEK]
        # per-week phrasing only: "har hafte", "hafte mein/ke", "per week", "N din hafte mein";
        # "pichhle hafte" / "is hafte" is a time reference, not a frequency
        per_week = re.search(r"(?<!pichhle )(?<!pichle )(?<!is )(?<!agle )(?<!last )(?<!this )(?<!इस )(?<!इसी )(?<!पिछले )(?<!अगले )"
                             r"(hafte|हफ्ते|हफ़्ते|week)\S*\s+(mein|me|ke|में|के)(?!\w)|\b(har|every|per|हर)\s+(hafte|week|हफ्ते|हफ़्ते)|"
                             r"din\s+(hafte|week)|\bdays?\s+a\s+week\b|आठवड्यात|आठवड्याला|દર\s+અઠવાડિયે|અઠવાડિયે", t_freq) \
            or _PER_WEEK5.search(t_freq)
        per_week = per_week and not named_week
        for lo, hi, before, after in groups:
            if lo == hi and 0 < lo <= 7 and set(after[:1]) & DAY:
                if weeks == [1] and not re.search(r"\b(har|every|हर)\b", t):
                    break                                # one week, N days: a day count
                if per_week:
                    freq = lo
                break
    if freq is None:
        # an explicit "6 days a week" / "hafte mein 6 din" is the days a week even beside "this week I worked 6 days"
        # (named_week above only stops "this week … 6 days" itself from being read as a frequency)
        fm = next((m for m in _FREQ_DIRECT.finditer(t) if not _NAMED_WEEK_BEFORE.search(t[:m.start()])), None)
        if fm:
            n = int(next(g for g in fm.groups() if g))
            if 0 < n <= 7:
                freq = n
    if freq is None and words & OFF:
        off = [WEEKDAYS[w] for w in words if w in WEEKDAYS]
        if off or "sirf" in words or "ek" in words:
            freq = 6
            obs.append({"type": "frequency", "days_per_week": 6, "explicit_off": off or None})
    if freq is None and re.search(r"alternate|ek din chhod|ek din chod|din chhod ke|din chod ke|एक दिन छोड़", t):
        obs.append({"type": "frequency", "days_per_week": 3.5, "explicit_off": None})
        freq = 3.5
    if freq is None and re.search(r"\b(roz|har din|rozana|daily|रोज़|रोज)\s+(kaam|jata|jaata|gaya|काम)", t) and \
            not re.search(r"\d", t):
        obs.append({"type": "frequency", "days_per_week": 7, "explicit_off": None})
        freq = 7
    named_days = next((o for o in date_obs if o["type"] == "weekdays"), None)
    if freq is None and named_days:                  # "Somvaar se Shukravaar": 5 days a week, and which five
        freq = len(named_days["days"])
    if freq is not None and not any(o["type"] == "frequency" for o in obs):
        obs.append({"type": "frequency", "days_per_week": freq, "explicit_off": None})

    # fractions of a month/week: "aadha mahina", "dedh mahina", "dhai hafte"
    for word, val in (("aadha", 0.5), ("adha", 0.5), ("आधा", 0.5), ("dedh", 1.5), ("डेढ़", 1.5), ("dhai", 2.5),
                      ("dhaai", 2.5), ("ढाई", 2.5), ("sava", 1.25), ("paune", 0.75)):
        mm = re.search(r"(?<!\w)" + word + r"\s+(\S+)", t)
        if mm and mm.group(1) in MONTH | WEEK:
            obs.append({"type": "period", "value": val, "unit": "month" if mm.group(1) in MONTH else "week",
                        "range": None})
    if re.search(r"pichhle mahine se|pichle mahine se|पिछले महीने से|last month se", t):
        # the worker's own words are quoted back, never "1-2 mahine", which they did not say (fuzz I5)
        obs.append({"type": "period", "value": "1-2", "unit": "month", "range": [1, 2],
                    "said": ("pichhle mahine se", "पिछले महीने से")})

    # Fix 3: the agreed working days in a month ("26 din ka mahina", "a 30-day month", "agreement of 30 days")
    m = re.search(r"(\d{2})\s*(?:-|\s)?\s*(?:din|days?|दिन|दिवस|દિવસ)\s*(?:ka|ki|का|की|चा|ची|નો|ના)?\s*"
                  r"(?:mahina|mahine|month|agreement|tay|महीना|महिना|મહિનો)|"
                  r"(?:month|agreement)\s+of\s+(\d{2})\s+(?:working\s+)?days|"
                  r"(?:mahina|महीना|महिना|મહિનો)\s+(?:to\s+|तो\s+)?(\d{2})\s*"
                  r"(?:(?:din|दिन)\s+(?:ka|का)(?!\s+(?:kaam|paisa|काम|पैसा))(?!\S)|दिवसांचा|દિવસનો)|"
                  r"month\s+(?:is|has)\s+(\d{2})\s+(?:working\s+)?days|"
                  r"(\d{2})\s*(?:दिवसांचा\s+महिना|દિવસનો\s+મહિનો)", t)
    if m:
        v = int(next(g for g in m.groups() if g))
        if 20 <= v <= 31:
            obs.append({"type": "agreed_days", "value": v})
    # the month the dispute is about ("February", "फ़रवरी") and "this month": one month (FIX B)
    for name, num in ({} if any(o["type"] in ("date_range", "month_name") for o in date_obs) else MONTH_NAMES).items():
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", t):
            obs.append({"type": "month_name", "month": num})
            break
    if re.search(r"\b(this|current)\s+month\b|\bis\s+mahine\b|\biss\s+mahine\b|इस\s+महीने|ह्या\s+महिन्यात|या\s+महिन्यात|આ\s+મહિને", t) \
            and not any(o["type"] == "period" for o in obs):
        obs.append({"type": "period", "value": 1, "unit": "month", "range": None})

    # numbers, clause by clause
    days_said, days_clause = [], []
    for clause in _clauses(t):
        cw = set(tokens(clause))
        for lo, hi, before, after in _ranges(clause):
            rng = [lo, hi] if lo != hi else None
            val = f"{lo}-{hi}" if rng else lo
            nxt, prv = set(after[:2]), set(before[-2:])
            if freq is not None and lo == hi == freq and (nxt & DAY) and \
                    (_FREQ_DIRECT.search(clause) or _PER_WEEK_WORDS.search(clause) or not _FREQ_DIRECT.search(t)):
                continue                                 # the frequency itself ("5 din" a week), not "I worked 6 days"
            if lo == hi and freq is not None and lo == 7 and nxt & DAY and "se" in clause:
                continue                                 # "7 din mein se 5"
            if nxt & YEAR or prv & YEAR:
                continue                                 # "teen saal se": tenure, not the unpaid period
            # Phase 67: an amount per hour is an hourly (overtime) rate, a small count of hours is
            # overtime hours; neither is ever a daily rate or a day count
            if nxt & HOUR or prv & HOUR:
                if lo >= 30 or set(before[-1:]) & N("₹", "rs", "rupaye", "रुपये"):
                    obs.append({"type": "rate", "value": val, "per": "hour", "range": rng,
                                "overtime": bool(cw & OVERTIME or words & OVERTIME)})
                else:
                    obs.append({"type": "overtime_hours", "value": lo,
                                **({"per": "week"} if is_weekly(clause) or is_weekly(t) else {})})
                continue
            if nxt & DAY and (set(after[1:3]) & OVERTIME or (after[1:2] and after[1] in N("ka", "का") and
                                                             set(after[2:3]) & OVERTIME)):
                obs.append({"type": "overtime_days", "value": lo})
                continue                                 # "2 din ka overtime": not regular days
            if (nxt & MONTH or nxt & WEEK) and hi <= 36:
                obs.append({"type": "period", "value": val, "unit": "month" if nxt & MONTH else "week", "range": rng})
                continue
            if (prv & MONTH or set(after[:4]) & MONTH or cw & MONTH or "month" in cw or cw & N("monthly", "masik", "मासिक")) \
                    and lo >= 500 and not (cw & PAID or cw & ADVANCE) \
                    and not (nxt & (RATE_DAY - N("rate")) or nxt & WEEK or prv & WEEK):
                obs.append({"type": "rate", "value": val, "per": "month", "range": rng})
                continue
            if ((prv & WEEK or nxt & WEEK or cw & WEEKLY_WAGE) and lo >= 200 or cw & WEEK and lo >= 1000 and cw & N("का", "के", "ka", "ke")
                    and not cw & CUT) and not (cw & PAID or cw & ADVANCE):
                obs.append({"type": "rate", "value": val, "per": "week", "range": rng})
                continue
            if (prv & TRIP or nxt & TRIP) and lo >= 30:
                obs.append({"type": "rate", "value": val, "per": "trip", "range": rng})
                continue
            if (nxt & TRIP) and lo < 30:
                if after[1:2] and after[1] in N("ke", "ka", "ki", "का", "के", "की"):
                    continue                             # "ek trip ke 150": per trip, not 1 trip a day
                obs.append({"type": "trips", "per_day": lo})
                continue
            if nxt & DAY and cw & TRIP:
                continue                                 # "ek din mein 4 trip"
            if after[:1] == ("per",) and nxt & DAY or (nxt & DAY and lo > 366):
                obs.append({"type": "rate", "value": val, "per": "day", "range": rng})
                continue                                 # "seven hundred per day": a rate, not 700 days
            if nxt & DAY:
                if lo != hi:
                    obs.append({"type": "period", "value": val, "unit": "day", "range": rng})
                else:
                    days_said.append(lo)
                    days_clause.append((lo, clause))
                continue
            def tag_of(ws):
                return ("cut" if ws & CUT else "bonus" if ws & BONUS else "advance" if ws & ADVANCE else
                        "paid" if ws & PAID else "loan" if ws & LOAN else None)
            # the words after an amount win; then the word right before it ("…advance and got 2000": got → paid)
            tag = tag_of(nxt) or tag_of(set(before[-1:]) - N("aur", "and", "or")) or tag_of(prv - N("aur", "and", "or"))
            if set(before[-1:]) & ADVANCE and tag in ("paid", "loan"):
                tag = "advance"                          # "advance 1000 mila tha" / "advance 1000 liya": named right before it
            if tag is None:
                tag = ("cut" if cw & CUT else "bonus" if cw & BONUS else None)
            if tag == "cut":
                reason = next((w for w in ("khana", "khane", "tools", "tool", "rehna", "room", "kiraya", "transport",
                                           "jurmana", "khaana") if w in cw), None)
                obs.append({"type": "deduction", "value": lo, "reason": reason})
                continue
            if tag == "bonus":
                obs.append({"type": "bonus", "value": lo, "promised": bool(re.search(r"bola|kaha|promise|wada|vaada", clause))})
                continue
            if nxt & RATE_DAY or prv & RATE_DAY or "per" in prv and "din" in nxt:
                obs.append({"type": "rate", "value": val, "per": "day", "range": rng})
                continue
            if tag is None and nxt & (GAVE | PAID) and not cw & N("maine", "मैंने"):
                tag = "paid"                             # "…advance diya aur kal teen hazaar diye"
            if tag is None:
                tag = ("advance" if cw & ADVANCE else "loan" if cw & LOAN and not cw & PAID else
                       "paid" if cw & PAID or (cw & GAVE and not cw & N("maine", "मैंने")) else None)
            if tag == "advance":
                obs.append({"type": "advance", "value": lo, "ambiguous": False})
                continue
            if tag == "loan":
                # "woh alag hai" is a private loan; "alag se 2000 aur liye" is one more advance
                if words & N("alag", "separate", "अलग", "वेगळे", "वेगळं", "અલગ") and not re.search(r"(?:alag|अलग)\s+(?:se|से)", t):
                    obs.append({"type": "context", "category": "private_loan", "text": f"{lo} alag"})
                    continue                             # "udhaar liya, woh alag hai": a private loan
                obs.append({"type": "advance", "value": lo, "ambiguous": True})
                continue
            if tag == "paid":
                obs.append({"type": "payment", "value": lo})
                continue
            if rng and frame.get("asking") == "rate":
                obs.append({"type": "rate", "value": val, "per": "day", "range": rng})
    # "4 din kaam kiya aur 2 din ka overtime": the day count right before "overtime" is overtime days
    for clause in {cl for _, cl in days_clause}:
        if re.search(r"(din|दिन|days?|दिवस|દિવસ)\s+(ka\s+|का\s+|ki\s+|की\s+|of\s+)?(overtime|ओवरटाइम|ot)\b", clause):
            last = [d for d, cl in days_clause if cl == clause][-1]
            days_said.remove(last)
            obs.append({"type": "overtime_days", "value": last})
    for d in days_said:
        obs.append({"type": "explicit_days", "value": d})
    # "…800 roz, advance nahi, 2000 mile": no advance, said inside a longer sentence
    if not any(o["type"] == "advance" for o in obs) and any(
            set(tokens(c)) & ADVANCE and set(tokens(c)) & N("nahi", "nahin", "नहीं", "na", "no", "नाही", "નહીં", "નહિ", "નથી") and not _number_groups(c)
            for c in _clauses(t)):
        obs.append({"type": "advance", "value": 0, "ambiguous": False})
    if correcting and obs:
        same = [o for o in obs if o["type"] not in ("context",)]
        if len(same) >= 2 and same[-1]["type"] == same[-2]["type"]:
            obs.remove(same[-2])                       # "6 nahi 5 din": keep the second
        for o in obs:
            o["correction"] = True
    if frame.get("asking") in ("advance", "payments") and says_none(text) and not obs:
        obs.append({"type": "advance" if frame["asking"] == "advance" else "payment", "value": 0, "ambiguous": False})
    agreed = next((o["value"] for o in obs if o["type"] == "agreed_days"), None)
    if agreed is not None:             # "26 din ka mahina" is the agreement, not 26 days worked or 26 months
        # only that mention: "mahina 25 din ka hai, 25 din kaam kiya" also says 25 days worked
        hit = next((o for o in obs if o["type"] in ("explicit_days", "period") and o.get("value") == agreed), None)
        if hit:
            obs.remove(hit)
    # "..., nothing received": no payment, said in a line with other facts
    if not any(o["type"] == "payment" for o in obs) and NOTHING_RECEIVED.search(text.lower()):
        obs.append({"type": "payment", "value": 0, "ambiguous": False})
    # "6 din kaam kiya, roz 700, advance nahi, kuch nahi mila": the last clause of a bundle is the payment (0),
    # unless it names the advance or is the answer to the advance question
    if not any(o["type"] == "payment" for o in obs) and frame.get("asking") != "advance" \
            and any(o["type"] in ("rate", "explicit_days", "period", "advance") for o in obs) \
            and any(BUNDLE_NOTHING.search(c) and not set(tokens(c)) & ADVANCE for c in _clauses(text)):
        obs.append({"type": "payment", "value": 0, "ambiguous": False})
    # "₹2,000 advance, nothing else": the advance, and nothing received besides it
    if any(o["type"] == "advance" and (o.get("value") or 0) > 0 for o in obs) \
            and not any(o["type"] == "payment" for o in obs) and NOTHING_ELSE.search(text.lower()):
        obs.append({"type": "payment", "value": 0, "ambiguous": False})
    obs += _context(text)
    return obs


WEEKLY = re.compile(r"\b(?:har|every|per|each|a)\s+(?:hafte|hafta|week)\b|\bweekly\b|\bhafte\s+(?:mein|me|ke)\b"
                    r"|हर\s+हफ़्ते|हर\s+हफ्ते|हफ़्ते\s+में|हफ्ते\s+में|दर\s+आठवड्याला|आठवड्याला|દર\s+અઠવાડિયે|અઠવાડિયે")


def is_weekly(text):
    """ "3 ghante har hafte", "3 hours every week": an amount said per week."""
    return bool(WEEKLY.search((text or "").lower()))


BUNDLE_NOTHING = re.compile(r"\bkuch(?:h)? (?:bhi )?(?:abhi (?:tak )?)?nahi?n? (?:mil(?:a|e|i|aa)|diya|diye)\b|\bnothing (?:mila|received)\b|\breceived nothing\b"
                            r"|\bgot nothing\b|कुछ (?:भी )?नहीं (?:मिला|दिया)|काहीच (?:मिळाल[ेा]|दिल[ेा]) नाही|काहीच नाही मिळाल[ेा]|કંઈ મળ્ય[ુો]ં? નથી|કંઈ નથી મળ્ય[ુો]ં?")
NOTHING_RECEIVED = re.compile(r"nothing (?:was |has been )?received|received nothing|(?:got|been paid) nothing so far"
                              r"|abhi tak kuch nahi mila|अभी तक कुछ नहीं मिला|काहीच मिळाले नाही|કંઈ મળ્યું નથી")
NOTHING_ELSE = re.compile(r"nothing else|got nothing|received nothing|nothing more|kuch aur nahi|aur kuch nahi"
                          r"|baaki kuch nahi|और कुछ नहीं|कुछ और नहीं|बाकी कुछ नहीं|आणखी काही नाही|બીજું કંઈ નહીં")
# Bengali, Kannada, Punjabi, Tamil, Telugu: "got nothing (else)" counts in all three
_NOTHING5 = "|".join(unicodedata.normalize("NFC", p) for p in lang5.NOTHING.values())
BUNDLE_NOTHING = re.compile(BUNDLE_NOTHING.pattern + "|" + _NOTHING5)
NOTHING_RECEIVED = re.compile(NOTHING_RECEIVED.pattern + "|" + _NOTHING5)
NOTHING_ELSE = re.compile(NOTHING_ELSE.pattern + "|" + _NOTHING5)


def is_yes(text):
    return parse_yes_no(text) is True


def is_no(text):
    return parse_yes_no(text) is False


# ---------- exact dates (calendar_utils counts them): "1 July se 14 July", "February 2026", "Somvaar se Shukravaar" ----------
_MONTH_WORDS = {
    1: ("january", "jan", "janvari", "जनवरी", "जानेवारी", "જાન્યુઆરી"),
    2: ("february", "feb", "farvari", "pharvari", "फ़रवरी", "फरवरी", "फेब्रुवारी", "ફેબ્રુઆરી"),
    3: ("march", "mar", "मार्च", "માર્ચ"),
    4: ("april", "apr", "aprail", "अप्रैल", "एप्रिल", "એપ્રિલ"),
    5: ("may", "मई", "मे", "મે"),
    6: ("june", "jun", "जून", "જૂન"),
    7: ("july", "jul", "जुलाई", "जुलै", "જુલાઈ"),
    8: ("august", "aug", "agast", "अगस्त", "ऑगस्ट", "ઓગસ્ટ"),
    9: ("september", "sep", "sept", "सितंबर", "सितम्बर", "सप्टेंबर", "સપ્ટેમ્બર"),
    10: ("october", "oct", "aktubar", "अक्टूबर", "ऑक्टोबर", "ઓક્ટોબર"),
    11: ("november", "nov", "नवंबर", "नवम्बर", "नोव्हेंबर", "નવેમ્બર"),
    12: ("december", "dec", "disambar", "दिसंबर", "दिसम्बर", "डिसेंबर", "ડિસેમ્બર"),
}
_MONTH_OF = {unicodedata.normalize("NFC", w): m for m, ws in _MONTH_WORDS.items() for w in ws}
_DAY_WORDS = {
    0: ("monday", "mon", "somvar", "somvaar", "somwar", "सोमवार", "સોમવાર"),
    1: ("tuesday", "tue", "mangalvar", "mangalvaar", "mangalwar", "मंगलवार", "मंगळवार", "મંગળવાર"),
    2: ("wednesday", "wed", "budhvar", "budhvaar", "budhwar", "बुधवार", "બુધવાર"),
    3: ("thursday", "thu", "guruvar", "guruvaar", "guruwar", "brihaspativar", "गुरुवार", "बृहस्पतिवार", "ગુરુવાર"),
    4: ("friday", "fri", "shukravar", "shukravaar", "shukrawar", "शुक्रवार", "શુક્રવાર"),
    5: ("saturday", "sat", "shanivar", "shanivaar", "shaniwar", "शनिवार", "શનિવાર"),
    6: ("sunday", "sun", "ravivar", "ravivaar", "raviwar", "itwar", "itvaar", "रविवार", "इतवार", "રવિવાર"),
}
_DAY_OF = {unicodedata.normalize("NFC", w): d for d, ws in _DAY_WORDS.items() for w in ws}
_MW = "|".join(sorted(map(re.escape, _MONTH_OF), key=len, reverse=True))
_DW = "|".join(sorted(map(re.escape, _DAY_OF), key=len, reverse=True))
_TO = r"(?:se\s+lekar|से\s+लेकर|se|to|till|until|tak|-|–|से|ते|पासून|થી|સુધી|पर्यंत)"
_YR = r"(?:\s*,?\s*(20\d\d))?"
# "1 July 2026 se 14 July 2026", "1 July se 14 July", "1 se 14 July", "July 1 to July 14"
_DATE_RANGE = re.compile(rf"(?<!\d)(\d{{1,2}})\s*(?:({_MW}))?{_YR}\s*{_TO}\s*(\d{{1,2}})\s*({_MW}){_YR}(?!\w)|"
                         rf"(?<!\w)({_MW})\s+(\d{{1,2}}){_YR}\s*{_TO}\s*(?:({_MW})\s+)?(\d{{1,2}}){_YR}(?!\d)")
# "July 2026 se December 2026", "July se December tak"
_MONTH_RANGE = re.compile(rf"(?<!\w)({_MW}){_YR}\s*{_TO}\s*({_MW}){_YR}(?!\w)")
_MONTH_YEAR = re.compile(rf"(?<!\w)({_MW})\s*,?\s*(20\d\d)(?!\d)")
_DAY_RANGE = re.compile(rf"(?<!\w)({_DW})\s*{_TO}\s*({_DW})(?!\w)")
_ALL_WEEK = re.compile(r"sab(?:hi)?\s+saat\s+din|saaton\s+din|saato\s+din|all\s+(?:seven|7)\s+days|every\s*day|"
                       r"\bhar\s+din\b|सब\s+सात\s+दिन|सातों\s+दिन|हर\s+दिन|सातही\s+दिवस|દરરોજ|સાતેય\s+દિવસ")
DATES_UNKNOWN = re.compile(r"pata\s+nahi?n?|nahi?n?\s+pata|yaad\s+nahi?n?|nahi?n?\s+yaad|maloom\s+nahi?n?|malum\s+nahi?n?|"
                           r"don'?t\s+know|do\s+not\s+know|not\s+sure|don'?t\s+remember|can'?t\s+remember|no\s+idea|"
                           r"पता\s+नहीं|नहीं\s+पता|याद\s+नहीं|मालूम\s+नहीं|माहीत\s+नाही|आठवत\s+नाही|ખબર\s+નથી|યાદ\s+નથી", re.I)


def _year(y):
    return int(y) if y else None


def read_dates(text, today=None):
    """(observations, text with the dates blanked) for exact dates. Observations:
        date_range {start: "YYYY-MM-DD", end: "YYYY-MM-DD", said: "1 july se 14 july"}
        month_name {month: 2, year: 2026 | None}          (one month: "February 2026")
        weekdays   {days: [0, 1, 2, 3, 4], said: "somvaar se shukravaar"}
    A date with no year is the most recent one that has already passed (calendar_utils.most_recent). The
    blanked text keeps "14 July" and "2026" from being read as 14 days or ₹2,026."""
    from datetime import date
    import calendar_utils as cu
    t = _norm(text).translate(str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789"))
    obs = []

    def blank(m):
        nonlocal t
        t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]

    def resolve(y, mo):
        return cu.most_recent(y, mo, today)[0]

    # Hindi number words as the day of a date ("ek july se 20 july", "paanch July", "das se 15 August")
    _DAY_WORDS = {"ek": 1, "एक": 1, "do": 2, "दो": 2, "teen": 3, "तीन": 3, "chaar": 4, "चार": 4,
                  "paanch": 5, "पाँच": 5, "पांच": 5, "chhe": 6, "chhah": 6, "छह": 6, "छे": 6,
                  "saat": 7, "सात": 7, "aath": 8, "आठ": 8, "nau": 9, "नौ": 9, "das": 10, "दस": 10}
    _word_date = re.compile(
        rf"(?<!\w)({'|'.join(map(re.escape, _DAY_WORDS))})(?=\s*(?:(?:{_MW})\b|{_TO}\s*\d{{1,2}}\s*(?:{_MW})\b))")
    td = _word_date.sub(lambda m: str(_DAY_WORDS[m.group(1)]), t)
    m = _DATE_RANGE.search(td)
    if m:
        g = m.groups()
        if g[0]:                                   # "1 July [2026] se 14 July [2026]" / "1 se 14 July"
            d1, m1, y1, d2, m2, y2 = int(g[0]), g[1], _year(g[2]), int(g[3]), g[4], _year(g[5])
        else:                                      # "July 1 to [July] 14"
            m1, d1, y1, m2, d2, y2 = g[6], int(g[7]), _year(g[8]), g[9] or g[6], int(g[10]), _year(g[11])
        mo1, mo2 = _MONTH_OF[m1 or m2], _MONTH_OF[m2]
        y2 = y2 or y1
        try:
            if y2 is None:
                y2 = resolve(None, mo2)
            y1 = y1 or (y2 if mo1 <= mo2 else y2 - 1)
            start, end = date(y1, mo1, d1), date(y2, mo2, d2)
            if start <= end:
                obs.append({"type": "date_range", "start": start.isoformat(), "end": end.isoformat(),
                            "said": m.group(0).strip()})
                t = td
                blank(m)
        except ValueError:                         # "31 February": not a date, left to the other readers
            pass
    if not obs:
        m = _MONTH_RANGE.search(t)
        if m:
            mo1, y1, mo2, y2 = _MONTH_OF[m.group(1)], _year(m.group(2)), _MONTH_OF[m.group(3)], _year(m.group(4))
            y2 = y2 or (y1 + (mo2 < mo1) if y1 else resolve(None, mo2))
            y1 = y1 or (y2 if mo1 <= mo2 else y2 - 1)
            start, end = date(y1, mo1, 1), cu.month_end(y2, mo2)
            if start <= end:
                obs.append({"type": "date_range", "start": start.isoformat(), "end": end.isoformat(),
                            "said": m.group(0).strip(), "whole_months": True})
                blank(m)
    if not obs:
        m = _MONTH_YEAR.search(t)
        if m:
            obs.append({"type": "month_name", "month": _MONTH_OF[m.group(1)], "year": int(m.group(2))})
            blank(m)
    m = _DAY_RANGE.search(t)
    if m:
        a, b = _DAY_OF[m.group(1)], _DAY_OF[m.group(2)]
        days = [d % 7 for d in range(a, (b if b >= a else b + 7) + 1)]
        obs.append({"type": "weekdays", "days": sorted(days), "said": m.group(0).strip()})
        blank(m)
    else:
        m = _ALL_WEEK.search(t)
        if m:
            obs.append({"type": "weekdays", "days": list(range(7)), "said": m.group(0).strip()})
    return obs, t


def says_dates_unknown(text):
    """ "pata nahi", "yaad nahi", "I don't know": the worker cannot give the dates."""
    return bool(DATES_UNKNOWN.search(_norm(text)))
