"""Bengali, Kannada, Punjabi, Tamil and Telugu: every fixed line of the app, one file per language.

The translations were written by the build and have NOT been reviewed by native speakers. Each language file
holds the same keys as the Marathi and Gujarati tables in i18n.py, drafts.py, reminders.py and static/app.js;
the modules that own those tables merge these in at import (see merge()). The words a worker says (numbers,
yes / no, days, weeks, advance...) are under "words" and are read by hinglish_numbers.py and observe.py.
"""
import importlib
import unicodedata

CODES = ("bn", "kn", "pa", "ta", "te")
T = {c: importlib.import_module(f"lang5.{c}").T for c in CODES}

# conversation.py names for the keys of "lines" (the fixed lines, as the Hindi tuples)
LINE_KEYS = {"GREETING": "GREETING", "RESTART": "RESTART", "PREVIEW": "PREVIEW", "NO_SEND": "NO_SEND", "SENT": "SENT",
             "DONE_LINE": "DONE_LINE", "CHOICES": "CHOICES", "SAVED": "SAVED", "ESCALATED": "ESCALATED",
             "EXTRAS_Q": "EXTRAS_Q", "EXTRAS_SIMPLER": "EXTRAS_SIMPLER", "FOLLOWUP_Q": "FOLLOWUP_Q",
             "DELETE_ASK": "DELETE_ASK", "DELETED": "DELETED", "NOT_DELETED": "NOT_DELETED", "NO_CASE": "NO_CASE",
             "ASSIST_NUMBER": "ASSIST_NUMBER", "ASSIST_ZERO": "ASSIST_ZERO", "WHAT_WRONG": "WHAT_WRONG",
             "EDIT_OPEN": "EDIT_OPEN", "SORRY": "SORRY", "HELPLINE": "HELPLINE"}
STATE_KEYS = {"DAYS": "ASK_DAYS", "RATE": "ASK_RATE", "ADV": "ASK_ADVANCE", "PAY": "ASK_PAYMENTS"}


# "got nothing (else)": read as ₹0 received, like "aur kuch nahi mila"
NOTHING = {"bn": r"আর কিছু পাইনি|কিছু পাইনি|কিছুই পাইনি|আর কিছু পাইনি|কিছু পাওয়া যায়নি",
           "kn": r"ಬೇರೆ ಏನೂ ಸಿಕ್ಕಿಲ್ಲ|ಏನೂ ಸಿಕ್ಕಿಲ್ಲ|ಏನೂ ಸಿಗಲಿಲ್ಲ",
           "pa": r"ਹੋਰ ਕੁਝ ਨਹੀਂ ਮਿਲਿਆ|ਕੁਝ ਨਹੀਂ ਮਿਲਿਆ|ਕੁਝ ਵੀ ਨਹੀਂ ਮਿਲਿਆ",
           "ta": r"வேறு எதுவும் கிடைக்கவில்லை|எதுவும் கிடைக்கவில்லை|ஒன்றும் கிடைக்கவில்லை|எதுவும் கிடைக்கல",
           "te": r"ఇంకేమీ రాలేదు|ఏమీ రాలేదు|ఏమీ ఇవ్వలేదు"}


def N(w):
    return unicodedata.normalize("NFC", w).replace("\u200c", "").replace("\u200d", "")


def words(kind):
    """Every language's words of one kind, NFC ("day", "yes", ...)."""
    return {N(w) for t in T.values() for w in t["words"].get(kind, ())}


def table(c, code):
    """Hindi line tuple (as conversation.py holds it) -> the line in `code`."""
    t, m = T[code]["lines"], {}
    for key, name in LINE_KEYS.items():
        m[getattr(c, name)] = t[key]
    for short, state in STATE_KEYS.items():
        st = c.STATES[getattr(c, state)]
        m[st["question_hi"]], m[st["simpler"]], m[st["example"]] = t[short + "_Q"], t[short + "_S"], t[short + "_E"]
    m[c.STATES[c.CONFIRM]["simpler"]] = t["CONFIRM_S"]
    m[c.STATES[c.ASK_SEND]["simpler"]] = t["SEND_S"]
    return m


def context(c, code):
    """conversation.ACKS / CONTEXT_RULES lines -> `code`, keyed like i18n._context_lines."""
    A, rules, t = c.ACKS, list(c.CONTEXT_RULES), T[code]["ctx"]
    m = {A[k]: t[k] for k in ("health", "health_hospital", "threat", "question_identity", "question_cost", "question_privacy",
                               "emotion", "legal_court", "legal_proof", "legal_refusal", "legal_when", "wage_raise", "fear",
                               "question_govt", "absconded", "private_loan", "market_rate")}
    m.update({rules[0]["ack"]: t["r0_ack"], rules[0]["days"]: t["r0_days"], rules[1]["ack"]: t["r1_ack"],
              rules[2]["ack"]: t["r2_ack"], rules[2]["days"]: t["r2_days"], rules[3]["days"]: t["r3_days"],
              rules[4]["days"]: t["r4_days"]})
    return m


def readback(code, f, offer_extras=False, extras=None):
    t, r = T[code]["rb"], T[code]["rupee"]
    money = lambda n: f"{int(n)} {r}"                                       # noqa: E731
    adv = t["adv"].format(x=money(f["advance"])) if f["advance"] else t["no_adv"]
    paid = t["paid"].format(x=money(f["payments"])) if f["payments"] else t["no_paid"]
    ex, x = "", extras or {}
    if x.get("overtime_hours"):
        ex += t["ot"].format(h=x["overtime_hours"], r=money(x["overtime_rate"]))
    if x.get("deductions"):
        ex += t["ded"].format(x=money(x["deductions"]))
    if x.get("bonus"):
        ex += t["bonus"].format(x=money(x["bonus"]))
    text = t["head"].format(d=f["days"], r=money(f["rate"]), adv=adv, paid=paid, ex=ex)
    return text + (t["extras"] if offer_extras else "")


def result(code, case):
    t, r = T[code]["res"], T[code]["rupee"]
    money = lambda n: f"{int(n)} {r}"                                       # noqa: E731
    parts = [t["earned"].format(x=money(case["expected"]))]
    if case["received"]:
        parts.append(t["recv"].format(a=money(case["advance"]), p=money(case["payments"]), t=money(case["received"])))
    else:
        parts.append(t["none"])
    if case["outstanding"] <= 0:
        parts.append(t["zero"])
    else:
        parts.append(t["out"].format(x=money(case["outstanding"])) + " " + T[code]["lines"]["CHOICES"])
    return " ".join(parts)


def merge(name, table_, key=None):
    """Add the five languages to one of the owners' dicts: table_[code] = T[code][key or name]."""
    for code in CODES:
        table_[code] = T[code][key or name]
    return table_


# Lines conversation.py keeps in per-language dicts (filled in at start-up by install(); the file is not edited).
EXTRA = {
    "bn": {"none": "ঠিক আছে, কিছু বাছা হয়নি। চাইলে নিজে টিক দিন।", "ticked": "ঠিক আছে, বাছা হলো: {x}। এখন করে দিন টিপুন।",
           "empty": "কিছু শুনতে পাইনি। আর একবার বলুন।", "bare_rate": "{n} টাকা: এটা কি এক দিনের মজুরি? হ্যাঁ বা না বলুন।",
           "days_guess": "ঠিক আছে। আন্দাজে এক সপ্তাহের {n} দিন ধরব? এটা শুধু আন্দাজ, পরে বদলাতে পারবেন। হ্যাঁ বা না বলুন।",
           "refused": "লিখে নিলাম: এখনও টাকা পাননি। এই হলো অভিযোগের খসড়া, কেস হ্যাশ সহ। ইন্ডিয়া লেবারলাইন 1800-833-9020 (টোল-ফ্রি)-এও সাহায্য নিতে পারেন।"},
    "kn": {"none": "ಸರಿ, ಏನೂ ಆರಿಸಿಲ್ಲ. ಬೇಕಾದರೆ ನೀವೇ ಟಿಕ್ ಮಾಡಿ.", "ticked": "ಸರಿ, ಆರಿಸಿದ್ದು: {x}. ಈಗ ಮಾಡಿಕೊಡಿ ಒತ್ತಿ.",
           "empty": "ಏನೂ ಕೇಳಿಸಲಿಲ್ಲ. ಇನ್ನೊಮ್ಮೆ ಹೇಳಿ.", "bare_rate": "{n} ರೂಪಾಯಿ: ಇದು ಒಂದು ದಿನದ ಕೂಲಿಯೇ? ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಹೇಳಿ.",
           "days_guess": "ಸರಿ. ಅಂದಾಜಾಗಿ ಒಂದು ವಾರದ {n} ದಿನ ಎಂದು ತೆಗೆದುಕೊಳ್ಳಲೇ? ಇದು ಅಂದಾಜು ಮಾತ್ರ, ನಂತರ ಬದಲಿಸಬಹುದು. ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಹೇಳಿ.",
           "refused": "ಬರೆದುಕೊಂಡೆ: ಇನ್ನೂ ಹಣ ಸಿಕ್ಕಿಲ್ಲ. ಇಲ್ಲಿದೆ ದೂರಿನ ಕರಡು, ಕೇಸ್ ಹ್ಯಾಶ್ ಜೊತೆ. ಇಂಡಿಯಾ ಲೇಬರ್‌ಲೈನ್ 1800-833-9020 (ಟೋಲ್-ಫ್ರೀ) ಸಹಾಯವನ್ನೂ ಪಡೆಯಬಹುದು."},
    "pa": {"none": "ਠੀਕ ਹੈ, ਕੁਝ ਨਹੀਂ ਚੁਣਿਆ। ਚਾਹੋ ਤਾਂ ਆਪ ਟਿੱਕ ਕਰੋ।", "ticked": "ਠੀਕ ਹੈ, ਚੁਣਿਆ: {x}। ਹੁਣ ਕਰ ਦਿਓ ਦਬਾਓ।",
           "empty": "ਕੁਝ ਸੁਣਾਈ ਨਹੀਂ ਦਿੱਤਾ। ਇੱਕ ਵਾਰ ਫਿਰ ਬੋਲੋ।", "bare_rate": "{n} ਰੁਪਏ: ਕੀ ਇਹ ਇੱਕ ਦਿਨ ਦੀ ਦਿਹਾੜੀ ਹੈ? ਹਾਂ ਜਾਂ ਨਹੀਂ ਕਹੋ।",
           "days_guess": "ਠੀਕ ਹੈ। ਅੰਦਾਜ਼ੇ ਨਾਲ ਇੱਕ ਹਫ਼ਤੇ ਦੇ {n} ਦਿਨ ਮੰਨ ਲਵਾਂ? ਇਹ ਸਿਰਫ਼ ਅੰਦਾਜ਼ਾ ਹੈ, ਬਾਅਦ ਵਿੱਚ ਬਦਲ ਸਕਦੇ ਹੋ। ਹਾਂ ਜਾਂ ਨਹੀਂ ਕਹੋ।",
           "refused": "ਨੋਟ ਕਰ ਲਿਆ: ਹਾਲੇ ਵੀ ਪੈਸੇ ਨਹੀਂ ਮਿਲੇ। ਇਹ ਰਿਹਾ ਸ਼ਿਕਾਇਤ ਦਾ ਖਰੜਾ, ਕੇਸ ਹੈਸ਼ ਨਾਲ। ਇੰਡੀਆ ਲੇਬਰਲਾਈਨ 1800-833-9020 (ਟੋਲ-ਫ੍ਰੀ) ਤੋਂ ਵੀ ਮਦਦ ਲੈ ਸਕਦੇ ਹੋ।"},
    "ta": {"none": "சரி, எதுவும் தேர்ந்தெடுக்கவில்லை. வேண்டுமானால் நீங்களே டிக் செய்யுங்கள்.", "ticked": "சரி, தேர்ந்தெடுத்தது: {x}. இப்போது செய்து கொடு அழுத்துங்கள்.",
           "empty": "எதுவும் கேட்கவில்லை. இன்னொரு முறை சொல்லுங்கள்.", "bare_rate": "{n} ரூபாய்: இது ஒரு நாள் கூலியா? ஆம் அல்லது இல்லை என்று சொல்லுங்கள்.",
           "days_guess": "சரி. தோராயமாக ஒரு வாரத்தின் {n} நாள் என்று வைக்கட்டுமா? இது தோராயம் மட்டுமே, பிறகு மாற்றலாம். ஆம் அல்லது இல்லை என்று சொல்லுங்கள்.",
           "refused": "குறித்துக்கொண்டேன்: இன்னும் பணம் கிடைக்கவில்லை. இதோ புகார் வரைவு, கேஸ் ஹாஷுடன். இந்தியா லேபர்லைன் 1800-833-9020 (கட்டணமில்லா) உதவியும் பெறலாம்."},
    "te": {"none": "సరే, ఏదీ ఎంచుకోలేదు. కావాలంటే మీరే టిక్ చేయండి.", "ticked": "సరే, ఎంచుకున్నవి: {x}. ఇప్పుడు చేసి పెట్టు నొక్కండి.",
           "empty": "ఏమీ వినిపించలేదు. ఇంకోసారి చెప్పండి.", "bare_rate": "{n} రూపాయలు: ఇది ఒక రోజు కూలీనా? అవును లేదా కాదు చెప్పండి.",
           "days_guess": "సరే. సుమారుగా ఒక వారం {n} రోజులు అనుకోనా? ఇది అంచనా మాత్రమే, తర్వాత మార్చవచ్చు. అవును లేదా కాదు చెప్పండి.",
           "refused": "నమోదు చేశాను: ఇంకా డబ్బు రాలేదు. ఇదిగో ఫిర్యాదు ముసాయిదా, కేస్ హాష్‌తో. ఇండియా లేబర్‌లైన్ 1800-833-9020 (టోల్-ఫ్రీ) సహాయం కూడా తీసుకోవచ్చు."},
}


def install(conversation):
    """Add the five languages to conversation.py's per-language dicts, and wrap actions_line (its fixed
    branches cover hi / en / mr / gu only). Called once from app.py."""
    for code in CODES:
        e, t = EXTRA[code], T[code]
        conversation.NONE_LINE[code] = e["none"]
        conversation.EMPTY[code] = e["empty"]
        conversation.BARE_RATE[code] = (e["bare_rate"],) * 2
        conversation.DAYS_GUESS[code] = (e["days_guess"],) * 2
        conversation.FOLLOWUP_DEMO[code] = {"q": t["followup"]["q"], "refused": e["refused"]}
        conversation.ACTION_NAMES[code] = t["action_names"]
    for field, kind in (("days", "day"), ("rate", "rate_day"), ("advance", "advance"), ("payments", "paid")):
        conversation._TAGS[field] |= words(kind)
    original = conversation.actions_line
    if getattr(original, "_lang5", False):
        return

    def actions_line(picked, lang="hi"):
        if lang in T:
            names = T[lang]["action_names"]
            text = EXTRA[lang]["ticked"].format(x=", ".join(names[a] for a in picked))
            return (text, text)
        return original(picked, lang)
    actions_line._lang5 = True
    conversation.actions_line = actions_line
