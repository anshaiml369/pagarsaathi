"""Emergency advance: a worker asks for money now (a medical or family emergency, an urgent expense),
not for unpaid past wages. No days and no daily rate are asked: only the amount and the reason, then a
read-back, then the same three actions (WhatsApp request, a formal record draft, save the case).

Every line is written in the session language (hi as Roman + Devanagari, en-mix, mr, gu). The summary is a
plain object: the requested amount is shown as it was said; nothing is subtracted from zero worked days.
"""
import re
from datetime import date

from hinglish_numbers import parse_amounts
from wage_math import format_inr

INTENT = "advance_request"           # next month's salary in advance, a medical emergency, an urgent loan
LABOURLINE = "1800-833-9020"

_REASONS = (
    ("next_month", r"next month|agle mahine|agale mahine|aane wale mahine|अगले महीने|आने वाले महीने|"
                   r"पुढच्या महिन्या|पुढील महिन्या|આવતા મહિને|આવતા મહિનાન|આગામી મહિન"),
    ("medical", r"medical|hospital|doctor|ilaa?j|aspata?al|operation|surgery|bee?mar|dawa|dawai|treatment|"
                r"अस्पताल|इलाज|बीमार|दवा|दवाई|मेडिकल|ऑपरेशन|रुग्णालय|दवाखान|उपचार|आजारी|"
                r"હોસ્પિટલ|દવાખાન|સારવાર|બીમાર|મેડિકલ|ઓપરેશન"),
    ("family", r"family|parivaar|pariwar|ghar (?:mein|me) (?:koi )?emergency|शादी|मौत|death|funeral|"
               r"परिवार|कुटुंब|घरी|પરિવાર|કુટુંબ"),
    ("urgent", r"emergency|urgent|turant|zaroor|jaroor|इमरजेंसी|तुरंत|ज़रूरी|जरूरी|आणीबाणी|तातडी|"
               r"ઇમરજન્સી|તાત્કાલિક|જરૂરી"),
)
# a request needs a request verb: "advance", "loan" on their own are nouns ("advance nahi" in a wage story
# is not a request; test run 100, case C2 was read as a ₹600 emergency request)
_ASK = re.compile(r"\bneed\b|\bwant\b|chahiye|chaahiye|\brequest|\bborrow|de do|dedo|de dijiye|dila do|"
                  r"चाहिए|दे दो|दे दीजिए|हवे|हवा|पाहिजे|द्या|જોઈએ|આપો", re.I)
# a line that tells the work done or the pay received is a wage dispute, never an advance request
_WAGE_STORY = re.compile(r"kaam kiya|kaam karta|worked|\bdin\b[^.]*\broz\b|\broz \d|\d+ roz|per day|a day\b|daily|"
                         r"\bmil[ae]\b|\bmili\b|received|baaki|pagar nahi|काम किया|मिला|मिले|रोज़ \d|काम केले|"
                         r"मिळाले|કામ કર્યું|મળ્યા", re.I)
# an advance already taken is part of a wage dispute ("ilaaj ke liye advance liya tha"), not a new request
_PAST = re.compile(r"liya tha|liye the|li thi|took|had taken|लिया था|लिए थे|ली थी|घेतले|घेतला|લીધા|લીધું", re.I)
_MANAGER = re.compile(r"(?:manager|supervisor|seth|malik|sahab|saheb)\s+([A-Z][a-z]{2,15})|"
                      r"([A-Z][a-z]{2,15})\s+(?:sir|saheb|sahab|ji)\b")


# a request addressed to someone: "₹2,000 advance from the manager", "malik se advance chahiye"
_EMPLOYER = re.compile(r"manager|malik|maalik|seth|supervisor|sahab|saheb|employer|company|boss|thekedar|contractor|"
                       r"मैनेजर|मालिक|सेठ|ठेकेदार|साहब|मॅनेजर|मालक|શેઠ|મેનેજર|માલિક|ઠેકેદાર", re.I)
_ADVANCE_WORD = re.compile(r"\badvance\b|udhaa?r|\bloan\b|एडवांस|उधार|ॲडव्हान्स|ॲडव्हान्स|એડવાન્સ", re.I)


def detect(text):
    """{"reason", "amount", "manager"} when the line asks for urgent money, else None. "I want ₹2,000 advance from the
    manager" is a request too, with no reason yet (it is asked next)."""
    t = text or ""
    low = t.lower()
    reason = next((k for k, rx in _REASONS if re.search(rx, low)), None)
    if not _ASK.search(low) or _PAST.search(low) or _WAGE_STORY.search(low):
        return None
    if not reason and not (_ADVANCE_WORD.search(low) and amount_in(t) and _EMPLOYER.search(low)):
        return None             # "₹2,000 advance chahiye" alone stays a wage fact (the advance slot)
    return {"reason": reason, "amount": amount_in(t), "manager": manager_in(t)}


def amount_in(text):
    nums = [n for n in parse_amounts(text or "") if 100 <= n <= 10_000_000]
    return max(nums) if nums else None


def reason_in(text):
    low = (text or "").lower()
    return next((k for k, rx in _REASONS if re.search(rx, low)), None)


def manager_in(text):
    m = _MANAGER.search(text or "")
    return (m.group(1) or m.group(2)) if m else None


REASON = {
    "en-mix": {"next_month": "next month's salary", "medical": "a medical emergency", "family": "a family emergency", "urgent": "an urgent expense"},
    "hi-roman": {"next_month": "agle mahine ki tankhwah", "medical": "medical emergency", "family": "parivaar ki emergency", "urgent": "zaroori kharche"},
    "hi": {"next_month": "अगले महीने की तनख़्वाह", "medical": "मेडिकल इमरजेंसी", "family": "परिवार की इमरजेंसी", "urgent": "ज़रूरी खर्चे"},
    "mr": {"next_month": "पुढच्या महिन्याचा पगार", "medical": "वैद्यकीय आणीबाणी", "family": "कौटुंबिक आणीबाणी", "urgent": "तातडीचा खर्च"},
    "gu": {"next_month": "આવતા મહિનાનો પગાર", "medical": "તબીબી કટોકટી", "family": "પારિવારિક કટોકટી", "urgent": "તાત્કાલિક ખર્ચ"},
}
# the reason as a card or page value (no article)
REASON_SHORT = {**REASON, "en-mix": {"next_month": "next month salary advance", "medical": "medical emergency", "family": "family emergency",
                                      "urgent": "urgent expense"}}

LINES = {
    "en-mix": {
        "ask_amount": "How much advance do you need?",
        "ask_reason": "What do you need the money for?",
        "confirm": "You are requesting {a} advance from your manager{n} for {r}. Is that correct?",
        "ready": "Your request for {a} advance for {r} is ready.",
        "again": "All right. How much advance do you need?",
        "drafted": "All right, {a} advance from your manager{n}. The WhatsApp message to him is ready below.",
    },
    "hi-roman": {
        "ask_amount": "Kitne rupaye advance chahiye?",
        "ask_reason": "Paise kis liye chahiye?",
        "confirm": "Aap manager{n} se {r} ke liye {a} advance maang rahe hain. Sahi hai?",
        "ready": "{r} ke liye {a} advance ki maang taiyaar hai.",
        "again": "Theek hai. Kitne rupaye advance chahiye?",
        "drafted": "Theek hai, manager{n} se {a} advance. Unke liye WhatsApp message neeche taiyaar hai.",
    },
    "hi": {
        "ask_amount": "कितने रुपये एडवांस चाहिए?",
        "ask_reason": "पैसे किस लिए चाहिए?",
        "confirm": "आप मैनेजर{n} से {r} के लिए {a} एडवांस माँग रहे हैं। सही है?",
        "ready": "{r} के लिए {a} एडवांस की माँग तैयार है।",
        "again": "ठीक है। कितने रुपये एडवांस चाहिए?",
        "drafted": "ठीक है, मैनेजर{n} से {a} एडवांस। उनके लिए व्हाट्सऐप मैसेज नीचे तैयार है।",
    },
    "mr": {
        "ask_amount": "किती रुपये ॲडव्हान्स हवा आहे?",
        "ask_reason": "पैसे कशासाठी हवे आहेत?",
        "confirm": "तुम्ही मॅनेजर{n} यांच्याकडे {r} साठी {a} ॲडव्हान्स मागत आहात. बरोबर आहे का?",
        "ready": "{r} साठी {a} ॲडव्हान्सची मागणी तयार आहे.",
        "again": "ठीक आहे. किती रुपये ॲडव्हान्स हवा आहे?",
        "drafted": "ठीक आहे, मॅनेजर{n} यांच्याकडून {a} ॲडव्हान्स. त्यांच्यासाठी व्हॉट्सॲप मेसेज खाली तयार आहे.",
    },
    "gu": {
        "ask_amount": "કેટલા રૂપિયા એડવાન્સ જોઈએ છે?",
        "ask_reason": "પૈસા શેના માટે જોઈએ છે?",
        "confirm": "તમે મેનેજર{n} પાસેથી {r} માટે {a} એડવાન્સ માગો છો. બરાબર છે?",
        "ready": "{r} માટે {a} એડવાન્સની માગણી તૈયાર છે.",
        "again": "ઠીક છે. કેટલા રૂપિયા એડવાન્સ જોઈએ છે?",
        "drafted": "ઠીક છે, મેનેજર{n} પાસેથી {a} એડવાન્સ. તેમના માટે વૉટ્સએપ મેસેજ નીચે તૈયાર છે.",
    },
}


def _fill(lang, key, em):
    n = f" {em['manager']}" if em.get("manager") else ""
    a = format_inr(em["amount"]) if em.get("amount") else ""
    r = REASON[lang].get(em.get("reason") or "urgent", "")
    return LINES[lang][key].format(a=a, r=r, n=n)


def line(lang, key, em):
    """(shown, spoken) in the session language; Hindi as (Roman, Devanagari) like every other line."""
    if lang == "hi":
        return _fill("hi-roman", key, em), _fill("hi", key, em)
    code = lang if lang in LINES else "en-mix"
    text = _fill(code, key, em)
    return text, text


def summary(em):
    """The case object. `outstanding` = the requested amount so the card and /cases show it as is."""
    a = int(em["amount"])
    why = em.get("reason") or "urgent"
    return {"intent": INTENT, "requested_amount": a, "request_reason": why, "emergency_reason": why,
            "manager_name": em.get("manager"), "days": 0, "rate": 0, "advance": 0, "payments": 0,
            "overtime_hours": 0, "overtime_rate": 0, "overtime": 0, "deductions": 0, "bonus": 0,
            "expected": a, "received": 0, "outstanding": a}


CARD = {"en-mix": ("Requested Advance", "Reason", "Requested"), "hi": ("माँगा गया एडवांस", "कारण", "माँग"),
        "mr": ("मागितलेला ॲडव्हान्स", "कारण", "मागणी"), "gu": ("માગેલો એડવાન્સ", "કારણ", "માગણી")}


def _why(case):
    return case.get("request_reason") or case.get("emergency_reason") or "urgent"


def _code(lang):
    return lang if lang in CARD else ("en-mix" if lang == "en" else "hi")


def breakdown(case, lang):
    lab, code = CARD[_code(lang)], _code(lang)
    return [{"label": lab[0], "math": "", "amount": format_inr(case["requested_amount"]), "icon": "rupee"},
            {"label": lab[1], "math": "", "amount": REASON_SHORT[code][_why(case)], "icon": "wallet"},
            {"label": lab[2], "math": "", "amount": format_inr(case["requested_amount"]), "total": True,
             "icon": "check"}]


def page_lines(case, lang):
    """/case/<ref>: "Requested Advance: ₹5,000" and "Reason: medical emergency", in the case's language."""
    code = _code(lang)
    lab = {"en-mix": ("Requested Advance", "Reason"), "hi": ("माँगा गया एडवांस", "कारण"),
           "mr": ("मागितलेला ॲडव्हान्स", "कारण"), "gu": ("માગેલો એડવાન્સ", "કારણ")}[code]
    return (f"{lab[0]}: {format_inr(case.get('requested_amount') or case.get('outstanding') or 0)}",
            f"{lab[1]}: {REASON_SHORT[code][_why(case)]}")


MESSAGE = {
    "en-mix": ("Hello{n},", "I need an advance of {a} for {r}. Please help as soon as you can.",
               "(Request made with PagarSaathi)", "Case ID (sha256): {h}"),
    "hi": ("नमस्ते{n},", "मुझे {r} के लिए {a} एडवांस चाहिए। कृपया जल्दी मदद कीजिए।", "(PagarSaathi से अनुरोध)",
           "केस आईडी: {h}"),
    "mr": ("नमस्कार{n},", "मला {r} साठी {a} ॲडव्हान्स हवा आहे. कृपया लवकर मदत करा.", "(PagarSaathi ने केलेली विनंती)",
           "केस आयडी: {h}"),
    "gu": ("નમસ્તે{n},", "મારે {r} માટે {a} એડવાન્સ જોઈએ છે. કૃપા કરી જલદી મદદ કરો.", "(PagarSaathi થી વિનંતી)",
           "કેસ આઈડી: {h}"),
}


# before the reason is known: the request without one (never an invented reason)
PLAIN = {"en-mix": "I need an advance of {a}. Please help as soon as you can.",
         "hi": "मुझे {a} एडवांस चाहिए। कृपया जल्दी मदद कीजिए।",
         "mr": "मला {a} ॲडव्हान्स हवा आहे. कृपया लवकर मदत करा.",
         "gu": "મારે {a} એડવાન્સ જોઈએ છે. કૃપા કરી જલદી મદદ કરો."}


DRAFT_TITLE = {"en-mix": "WhatsApp message to your manager", "hi": "मैनेजर के लिए व्हाट्सऐप मैसेज",
               "mr": "मॅनेजरसाठी व्हॉट्सॲप मेसेज", "gu": "મેનેજર માટે વૉટ્સએપ મેસેજ"}


def draft_title(lang):
    return DRAFT_TITLE[_code(lang)]


def draft(em, lang):
    """The WhatsApp request to the manager from what is known so far (amount, and the reason once said)."""
    if em.get("reason"):
        return whatsapp(summary(em), lang)
    code = _code(lang)
    n = f" {em['manager']}" if em.get("manager") else ""
    return "\n".join([MESSAGE[code][0].format(n=n), PLAIN[code].format(a=format_inr(em["amount"])), MESSAGE[code][2]])


def whatsapp(case, lang, case_hash=None):
    code = _code(lang)
    m = MESSAGE[code]
    n = f" {case['manager_name']}" if case.get("manager_name") else ""
    out = [m[0].format(n=n), m[1].format(a=format_inr(case["requested_amount"]),
                                         r=REASON[code][_why(case)]), m[2]]
    if case_hash:
        out.append(m[3].format(h=case_hash[:12]))
    return "\n".join(out)


RECORD = {
    "en-mix": ("ADVANCE REQUEST RECORD", "Amount requested: {a}", "Reason: {r}", "Requested from: {who}",
               "Date: {d}", "Case hash (sha256): {h}",
               "If the request is refused unfairly or wages are withheld, call India Labourline " + LABOURLINE +
               " (toll-free).", "your manager"),
    "hi": ("एडवांस माँग का रिकॉर्ड", "माँगी गई राशि: {a}", "कारण: {r}", "किससे माँगा: {who}", "तारीख: {d}",
           "केस हैश (sha256): {h}",
           "माँग गलत तरीके से ठुकराई जाए या मज़दूरी रोकी जाए तो इंडिया लेबरलाइन " + LABOURLINE + " (टोल-फ़्री) पर कॉल कीजिए।",
           "मैनेजर"),
    "mr": ("ॲडव्हान्स मागणीचा रेकॉर्ड", "मागितलेली रक्कम: {a}", "कारण: {r}", "कोणाकडे मागितले: {who}", "तारीख: {d}",
           "केस हॅश (sha256): {h}",
           "मागणी अन्यायाने नाकारली किंवा मजुरी रोखली तर इंडिया लेबरलाइन " + LABOURLINE + " (टोल-फ्री) वर कॉल करा.",
           "मॅनेजर"),
    "gu": ("એડવાન્સ માગણીનો રેકોર્ડ", "માગેલી રકમ: {a}", "કારણ: {r}", "કોની પાસે માગ્યા: {who}", "તારીખ: {d}",
           "કેસ હેશ (sha256): {h}",
           "માગણી અન્યાયથી નકારાય અથવા મજૂરી રોકાય તો ઇન્ડિયા લેબરલાઇન " + LABOURLINE + " (ટોલ-ફ્રી) પર કૉલ કરો.",
           "મેનેજર"),
}


def record_draft(case, lang, case_hash=None):
    code = _code(lang)
    r = RECORD[code]
    who = r[7] + (f" {case['manager_name']}" if case.get("manager_name") else "")
    return "\n".join([r[0], r[1].format(a=format_inr(case["requested_amount"])),
                      r[2].format(r=REASON_SHORT[code][_why(case)]), r[3].format(who=who),
                      r[4].format(d=date.today().isoformat()), r[5].format(h=(case_hash or "—")[:16]), r[6]])
