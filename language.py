"""Which language is the worker speaking? Text only (Wispr Flow output), no audio, no outside call.

detect(text) -> (code, confidence) with code in {hi, mr, gu, bho, ta, te, bn, en-mix}.
Low confidence means the caller keeps Hindi. The script decides Gujarati, Tamil, Telugu and Bengali; for
Devanagari and Roman text a few common words separate Marathi and Bhojpuri from Hindi.
"""
import re
import unicodedata

SUPPORTED = ("hi", "mr", "gu", "bho", "ta", "te", "bn", "kn", "pa", "en-mix")
# Full fixed-line translations exist for hi, mr, gu and en-mix (English). The others are beta.
BETA = {"bho"}                    # bn, kn, pa, ta, te: every fixed line in lang5/ (no native review yet)
MIN_CONFIDENCE = 0.6

_SCRIPTS = (("gu", "\u0A80", "\u0AFF"), ("ta", "஀", "௿"), ("te", "ఀ", "౿"), ("bn", "ঀ", "৿"), ("kn", "\u0C80", "\u0CFF"),
            ("pa", "\u0A00", "\u0A7F"))
_N = lambda *ws: {unicodedata.normalize("NFC", w) for w in ws}  # noqa: E731
_MARKERS = {
    "mr": _N("आहे", "आहेत", "केलं", "केले", "दिवस", "मिळाले", "मिळाला", "मला", "माझे", "माझा", "नाही", "किती",
             "पैसे", "मजुरी", "होतो", "होते", "झाले", "aahe", "ahe", "kela", "kele", "divas", "milale",
             "milala", "mala", "majha", "majhe", "naahi", "zale", "zhale", "hoto"),
    "bho": _N("बानी", "बा", "कइनी", "कइले", "हमरा", "हमार", "रहनी", "मिलल", "नइखे", "bani", "baani", "kaini",
              "kaile", "hamra", "hamaar", "milal", "naikhe", "rahni"),
    "hi": _N("है", "हैं", "किया", "मिले", "मिला", "नहीं", "मेरा", "मुझे", "था", "थे", "hai", "hain", "kiya",
             "mile", "mila", "nahi", "mera", "mujhe", "tha", "the", "din", "roz", "paise", "diye"),
}
# "नाही" is Marathi, "नहीं" Hindi; "किती" Marathi, "कितना" Hindi.
_EN = {"i", "the", "worked", "days", "day", "rate", "got", "paid", "salary", "my", "is", "was", "and",
       "so", "far", "received", "per", "advance", "money", "not", "he", "gave", "only", "yes", "no", "a",
       "week", "weeks", "month", "months", "did", "work", "have", "has", "me", "pay", "wages", "of", "for",
       "it", "that", "correct", "right", "wrong", "nothing", "none", "about", "around"}
# The English words that only English uses ("din", "roz" are Hinglish; "advance" is both).
_EN_FUNCTION = {"i", "worked", "days", "received", "no", "yes", "the", "my", "was", "is", "per", "week",
                "weeks", "month", "months", "did", "work", "paid", "got", "nothing", "correct"}
_WORD = re.compile(r"[ऀ-ॿ]+|[a-z]+")


def detect(text):
    text = unicodedata.normalize("NFC", (text or "").lower())
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return "hi", 0.0
    for code, lo, hi in _SCRIPTS:
        share = sum(lo <= ch <= hi for ch in letters) / len(letters)
        if share > 0.5:
            return code, round(min(1.0, share), 2)
    words = _WORD.findall(text)
    if not words:
        return "hi", 0.0
    hits = {code: sum(w in ws for w in words) for code, ws in _MARKERS.items()}
    english = sum(w in _EN for w in words)
    best = max(("mr", "bho"), key=lambda c: hits[c])
    if hits[best] >= 2 and hits[best] > hits["hi"]:
        return best, round(min(1.0, 0.5 + 0.1 * (hits[best] - hits["hi"]) + 0.1 * hits[best]), 2)
    latin = sum("a" <= ch <= "z" for ch in letters) / len(letters)
    if latin > 0.6 and english / len(words) >= 0.5 and hits["hi"] <= 1 and set(words) & _EN_FUNCTION:
        return "en-mix", round(min(1.0, english / len(words)), 2)
    return "hi", round(min(1.0, 0.5 + 0.1 * hits["hi"]), 2)


def choose(text):
    """The language to switch to, or 'hi' when unsure."""
    code, conf = detect(text)
    return code if conf >= MIN_CONFIDENCE else "hi"


_RANGES = {"latin": ("a", "z"), "deva": ("\u0900", "\u097F"), "gu": ("\u0A80", "\u0AFF")}


def script_mix(text):
    """Share of letters per script: {"latin": .., "deva": .., "gu": ..}; all 0 when there are no letters."""
    letters = [ch for ch in unicodedata.normalize("NFC", (text or "").lower()) if ch.isalpha()]
    if not letters:
        return {k: 0.0 for k in _RANGES}
    return {k: sum(lo <= ch <= hi for ch in letters) / len(letters) for k, (lo, hi) in _RANGES.items()}


def mirror(text, current, current_script="roman"):
    """The language of the worker's most recent message, for the next reply: (code, hindi_script).
    hindi_script is "deva" when the worker wrote Hindi in Devanagari, else "roman". A message with
    no letters (a bare number) or an unclear one keeps the current language."""
    mix = script_mix(text)
    keep = (current, current_script)
    if mix["gu"] > 0.6:
        return "gu", "roman"
    if mix["deva"] > 0.6:
        code, conf = detect(text)
        if code == "mr" and conf >= MIN_CONFIDENCE:
            return "mr", "roman"
        if current == "mr" or (current == "hi" and current_script == "deva" and code != "hi"):
            return keep
        return ("hi", "deva") if code == "hi" or current not in ("mr",) else keep
    if mix["latin"] > 0.6:
        code, conf = detect(text)
        if code == "en-mix" and conf >= MIN_CONFIDENCE:
            return "en-mix", "roman"
        words = _WORD.findall(unicodedata.normalize("NFC", text.lower()))
        if sum(w in _MARKERS["hi"] for w in words) >= 1 and code == "hi":
            return "hi", "roman"
        if code == "mr" and conf >= MIN_CONFIDENCE:
            return "mr", "roman"
    return keep


_HINGLISH = _MARKERS["hi"] - {"the"} | _N("theek", "aapko", "aapne", "kitne", "kitna", "mila", "nahi", "hai", "koi",
                                         "ab", "tak", "bataiye", "rupaye", "paisa", "kaam", "kiya", "aap",
                                         # BUG 2: the live English session ended "Agar aapko aage bhi madad chahiye"
                                         "agar", "madad", "chahiye", "chahie", "batayega", "bataiyega", "batayenge",
                                         "aage", "zaroorat", "jaroorat", "dijiye", "kijiye", "sakte", "dhanyavaad",
                                         "shukriya", "bhej", "diya", "gaya", "hoga", "karenge",
                                         # live sample W016: "Aapke ₹1000 milne ki baat note kar li" passed as English.
                                         # Words that are also English ("main", "mere", "mile", "the", "par") stay out.
                                         "aapke", "aapki", "aapka", "apna", "apne", "apni", "mera", "meri", "milne", "milna",
                                         "mili", "ki", "ke", "ka", "ko", "kar", "karo", "karna", "raha", "rahi", "rahe", "hoon",
                                         "hain", "tha", "thi", "hua", "hui", "pura", "poora", "poori", "abhi", "kuch", "phir",
                                         "lekin", "bahut", "samajh", "baat", "mazdoori", "dihadi", "hafte", "mahine", "ghante",
                                         "liya", "liye", "bola", "suna", "sunata", "sunaunga", "batao", "bataya")


def hinglish_words(text):
    """How many Hinglish words a Latin-script line has: English and Hinglish share the script, so the
    script check alone cannot tell an English reply from a Hinglish one."""
    return sum(w in _HINGLISH for w in _WORD.findall(unicodedata.normalize("NFC", (text or "").lower())))


# An explicit request to change the language: a language name and a "speak / reply" word in one message
# ("speak in English", "Hindi mein bolo", "मराठीत बोल", "ગુજરાતીમાં બોલો"). Honoured for the rest of the session.
_NAMES = {
    "en-mix": ("english", "angrezi", "angreji", "अंग्रेज़ी", "अंग्रेजी", "इंग्लिश", "इंग्रजी", "અંગ્રેજી", "ઇંગ્લિશ"),
    "hi": ("hindi", "हिंदी", "हिन्दी", "હિન્દી", "હિંદી"),
    "mr": ("marathi", "मराठी", "મરાઠી"),
    "gu": ("gujarati", "gujrati", "गुजराती", "ગુજરાતી"),
}
import lang5  # noqa: E402

_NAMES.update({c: tuple(lang5.T[c]["words"]["names"]) for c in lang5.CODES})
_SPEAK = ("speak", "talk", "reply", "answer", "switch", "bolo", "boliye", "bol", "bolie", "baat", "bolna", "jawab", "vaat",
          "बोलो", "बोलिए", "बोलिये", "बोल", "बात", "जवाब", "बोला", "બોલો", "બોલ", "વાત", "જવાબ") + \
    tuple(w for c in lang5.CODES for w in lang5.T[c]["words"]["speak"])


def requested(text):
    """The language code the worker asked to switch to, or None."""
    low = unicodedata.normalize("NFC", (text or "").lower())
    if len(low) > 120:
        return None                       # a long message is an answer, not a language request
    if not any(re.search(r"(?<![a-z])" + re.escape(w) if w.isascii() else re.escape(w), low) for w in _SPEAK):
        return None
    hits = [code for code, names in _NAMES.items()
            if any(unicodedata.normalize("NFC", n) in low for n in names)]
    return hits[0] if len(hits) == 1 else None
