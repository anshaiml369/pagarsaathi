"""PagarSaathi conversation: one question per turn, mandatory read-back, Python does the maths.

START → ASK_DAYS → ASK_RATE → ASK_ADVANCE → ASK_PAYMENTS → CONFIRM → CALCULATE → READ_RESULT
      → ASK_SEND → SHOW_PREVIEW → DONE

Input is TEXT: the worker dictates with Wispr Flow (double-tap Fn on Mac, the Wispr Flow keyboard
on iPhone) and the words land in the text box. This module has no I/O. Each agent line has
`agent_text` (Roman Hinglish, shown on screen) and `speak_text` (Devanagari with digits, which
browser Hindi voices read naturally).
"""
import difflib
import re
import unicodedata
import uuid
from datetime import datetime, timedelta, timezone

import audit
import calendar_utils
import dates_talk
import derive
import logging
import observe
from i18n import (format_money, confirm_line_local, localise, readback_en, readback_gu, readback_mr, result_en, result_gu,
                  result_mr, said_local)

from hinglish_numbers import amount_groups, parse_amounts, parse_yes_no, says_none, says_nothing, to_words, tokens
from wage_math import calculate_wages, format_inr, payment_request

START, ASK_DAYS, ASK_RATE, ASK_ADVANCE, ASK_PAYMENTS = "START", "ASK_DAYS", "ASK_RATE", "ASK_ADVANCE", "ASK_PAYMENTS"
CONFIRM, CALCULATE, READ_RESULT, ASK_SEND = "CONFIRM", "CALCULATE", "READ_RESULT", "ASK_SEND"
SHOW_PREVIEW, DONE = "SHOW_PREVIEW", "DONE"
# Part 4: the escalation ladder after a saved case (ladder.py). Each is a stage the worker chose; none moves on by itself.
STAGE_ONE_OFFERED, STAGE_TWO_OFFERED, STAGE_THREE_OFFERED = "STAGE_ONE_OFFERED", "STAGE_TWO_OFFERED", "STAGE_THREE_OFFERED"
ASK_EXTRAS, FOLLOWUP, CONFIRM_DELETE = "ASK_EXTRAS", "FOLLOWUP", "CONFIRM_DELETE"

# (shown, spoken)
GREETING = ("Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?",
            "नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?")

# state -> extract_field, question_hi (shown, spoken), simpler re-ask (shown, spoken)
STATES = {
    ASK_DAYS: {
        "extract_field": "days",
        "question_hi": ("Aapne kitne din kaam kiya?", "आपने कितने दिन काम किया?"),
        "simpler": ("Kitne din kaam kiya? Sirf number boliye, jaise chhe din.",
                    "कितने दिन काम किया? सिर्फ़ नंबर बोलिए, जैसे छह दिन।"),
        "example": ("Hafte ke hisaab se sochiye: jis hafte ka paisa baaki hai, usme kitne din kaam par gaye?",
                    "हफ़्ते के हिसाब से सोचिए: जिस हफ़्ते का पैसा बाकी है, उसमें कितने दिन काम पर गए?"),
        "angle": ("Pakka yaad na ho to aise boliye: kitne hafte ya mahine kaam kiya, aur hafte mein kitne din?",
                  "पक्का याद न हो तो ऐसे बोलिए: कितने हफ़्ते या महीने काम किया, और हफ़्ते में कितने दिन?"),
    },
    ASK_RATE: {
        "extract_field": "rate",
        # the wage type first, never "how much per day" (a monthly or weekly wage is never asked as a daily one)
        "question_hi": ("Mazdoori kaise tay hui thi — mahine ka, hafte ka, ya roz ka?",
                        "मज़दूरी कैसे तय हुई थी — महीने का, हफ़्ते का, या रोज़ का?"),
        "simpler": ("Paisa mahine ka tay tha, hafte ka, ya roz ka? Aur kitna? Jaise mahine ke das hazaar.",
                    "पैसा महीने का तय था, हफ़्ते का, या रोज़ का? और कितना? जैसे महीने के दस हज़ार।"),
        "example": ("Thekedar ne paisa kaise bola tha: mahine ka, hafte ka, ya roz ka? Rupaye bhi boliye.",
                    "ठेकेदार ने पैसा कैसे बोला था: महीने का, हफ़्ते का, या रोज़ का? रुपये भी बोलिए।"),
        "angle": ("Roz, hafte ya mahine ka, jaise bhi paisa tay hua tha, waise hi boliye. Hisaab main kar lunga.",
                  "रोज़, हफ़्ते या महीने का, जैसे भी पैसा तय हुआ था, वैसे ही बोलिए। हिसाब मैं कर लूँगा।"),
    },
    ASK_ADVANCE: {
        "extract_field": "advance",
        "question_hi": ("Koi advance mila tha pehle?", "कोई एडवांस मिला था पहले?"),
        "simpler": ("Kaam se pehle kitne paise mile the? Nahi mile to boliye nahi.",
                    "काम से पहले कितने पैसे मिले थे? नहीं मिले तो बोलिए नहीं।"),
        "example": ("Kaam shuru hone se pehle ya beech mein, mazdoori mein se katne wale kitne paise liye the?",
                    "काम शुरू होने से पहले या बीच में, मज़दूरी में से कटने वाले कितने पैसे लिए थे?"),
        "angle": ("Thekedar se kabhi beech mein paise uthaye the? Haan to kitne, nahi to boliye nahi.",
                  "ठेकेदार से कभी बीच में पैसे उठाए थे? हाँ तो कितने, नहीं तो बोलिए नहीं।"),
    },
    ASK_PAYMENTS: {
        "extract_field": "payments",
        "question_hi": ("Ab tak kitne paise mile?", "अब तक कितने पैसे मिले?"),
        "simpler": ("Advance ke alawa ab tak kitne rupaye mile? Kuch nahi mila to boliye nahi.",
                    "एडवांस के अलावा अब तक कितने रुपये मिले? कुछ नहीं मिला तो बोलिए नहीं।"),
        "example": ("Is kaam ke liye haath mein kitne rupaye aa chuke hain? Kuch nahi aaya to boliye kuch nahi.",
                    "इस काम के लिए हाथ में कितने रुपये आ चुके हैं? कुछ नहीं आया तो बोलिए कुछ नहीं।"),
        "angle": ("Cash ya UPI, jitna bhi ab tak mila, andaaz se jod ke boliye. Kuch nahi to boliye nahi.",
                  "कैश या यूपीआई, जितना भी अब तक मिला, अंदाज़ से जोड़ के बोलिए। कुछ नहीं तो बोलिए नहीं।"),
    },
    CONFIRM: {
        "extract_field": "confirm",
        "simpler": ("Kya yeh sab sahi hai? Haan ya nahi boliye.", "क्या यह सब सही है? हाँ या नहीं बोलिए।"),
    },
    ASK_SEND: {
        "extract_field": "send",
        "simpler": ("Kaunse kaam karun? Jaise: teeno karo, message aur save, ya sirf save.",
                    "कौन-से काम करूँ? जैसे: तीनों करो, मैसेज और सेव, या सिर्फ़ सेव।"),
    },
}
NEXT = {START: ASK_DAYS, ASK_DAYS: ASK_RATE, ASK_RATE: ASK_ADVANCE, ASK_ADVANCE: ASK_PAYMENTS, ASK_PAYMENTS: CONFIRM}

# Plausible ranges. Anything outside is treated as a mistake and re-asked.
LIMITS = {"days": (1, 366), "rate": (50, 20_000), "advance": (0, 10_000_000), "payments": (0, 10_000_000)}

RESTART = ("Theek hai, phir se shuru karte hain. Aapne kitne din kaam kiya?",
           "ठीक है, फिर से शुरू करते हैं। आपने कितने दिन काम किया?")
PREVIEW = ("Yeh raha message. Dekh lijiye, phir WhatsApp par bhejein wala button dabaiye.",
           "यह रहा मैसेज। देख लीजिए, फिर व्हाट्सऐप पर भेजें वाला बटन दबाइए।")
NO_SEND = ("Theek hai, message nahi bhejte. Aapka hisaab screen par hai.",
           "ठीक है, मैसेज नहीं भेजते। आपका हिसाब स्क्रीन पर है।")
SENT = ("WhatsApp khul gaya hai. Message bhej dijiye. Dhanyavaad.",
        "व्हाट्सऐप खुल गया है। मैसेज भेज दीजिए। धन्यवाद।")
DONE_LINE = ("Hisaab ho gaya. Dhanyavaad.", "हिसाब हो गया। धन्यवाद।")
# The three actions are independent: the worker ticks any of them (or says "teeno karo").
CHOICES = ("Neeche teen kaam hain: WhatsApp message, shikayat ka draft, case save. Jo chahiye chuniye, ek se zyada "
           "bhi, phir Kar dijiye dabaiye.",
           "नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर "
           "कर दीजिए दबाइए।")
SAVED = ("Case save ho gaya. Hash card par hai. Baad mein message ya shikayat bhi kar sakte hain.",
         "केस सेव हो गया। हैश कार्ड पर है। बाद में मैसेज या शिकायत भी कर सकते हैं।")
ESCALATED = ("Shikayat ka draft screen par hai. Copy karke SAMADHAN portal par ya labour office mein dijiye.",
             "शिकायत का ड्राफ़्ट स्क्रीन पर है। कॉपी करके समाधान पोर्टल पर या लेबर ऑफ़िस में दीजिए।")
EXTRAS_Q = ("Theek hai. Kitne ghante overtime kiya, ek ghante ka kitna, aur kitni katauti hui?",
            "ठीक है। कितने घंटे ओवरटाइम किया, एक घंटे का कितना, और कितनी कटौती हुई?")
EXTRAS_SIMPLER = ("Jaise: das ghante overtime, sau rupaye ghanta, do sau katauti. Kuch nahi tha to boliye nahi.",
                  "जैसे: दस घंटे ओवरटाइम, सौ रुपये घंटा, दो सौ कटौती। कुछ नहीं था तो बोलिए नहीं।")
FOLLOWUP_Q = ("Namaste, PagarSaathi phir se. Pichhle case ke baare mein: thekedar ya manager ne kya kaha?",
              "नमस्ते, पगार साथी फिर से। पिछले केस के बारे में: ठेकेदार या मैनेजर ने क्या कहा?")
DELETE_ASK = ("Pakka case delete karun? Yeh wapas nahi aayega. Haan ya nahi boliye.",
              "पक्का केस डिलीट करूँ? यह वापस नहीं आएगा। हाँ या नहीं बोलिए।")
DELETED = ("Case delete ho gaya. Uska koi record ab nahi hai.", "केस डिलीट हो गया। उसका कोई रिकॉर्ड अब नहीं है।")
NOT_DELETED = ("Theek hai, case delete nahi kiya. ", "ठीक है, केस डिलीट नहीं किया। ")
NO_CASE = ("Abhi koi save kiya hua case nahi hai. ", "अभी कोई सेव किया हुआ केस नहीं है। ")
ASSIST_NUMBER = ("Koi baat nahi. Kisi saathi ki madad le lijiye. ",
                 "कोई बात नहीं। किसी साथी की मदद ले लीजिए। ")
ASSIST_ZERO = ("Koi baat nahi, abhi ke liye zero maan lete hain. Confirm karte waqt badal sakte hain. ",
               "कोई बात नहीं, अभी के लिए ज़ीरो मान लेते हैं। कन्फ़र्म करते वक़्त बदल सकते हैं। ")


def new_session():
    return {"id": uuid.uuid4().hex, "state": START, "facts": {}, "failures": 0, "case": None,
            "case_id": None, "needs_assistance": [], "turns": [], "last_agent_text": "",
            # the frame the dialogue policy reads, beyond the four numbers
            "context_notes": [], "unresolved": [], "turn_count": 0, "misses": {},
            "language": "hi", "node_path": [START], "pending_conflict": None, "extras": {},
            "intent": "wage_dispute",     # or "advance_request" (emergency.py) or "general_query" (worker_help.py)
            "extras_offered": False,
            # Phase 16: what the worker said (observations), what Python derived from it, what is unclear
            "observations": [], "canonical": {}, "derivation": {}, "ambiguity": [], "pending_derived": None,
            "pending_obs_conflict": None, "asked": [], "last_question_type": "", "transcript": []}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record_turn(session, text, state, **kw):
    """Every worker turn, with a timestamp (it goes into the hashed case record)."""
    session["turns"].append({"at": _now(), "agent": session["last_agent_text"], "worker": text, "state": state, **kw})


def _reply(session, line, **extra):
    line, lang = localise(session, line, extra.pop("line_lang", None))
    shown, spoken = line
    if session["node_path"][-1] != session["state"]:
        session["node_path"].append(session["state"])
    out = {"agent_text": shown, "speak_text": spoken, "state": session["state"],
           "done": session["state"] == DONE, "case": session["case"],
           "needs_assistance": bool(session["needs_assistance"])}
    out.update(extra)
    out["line_lang"] = lang
    session["last_agent_text"] = shown
    return out


def _join(a, b):
    return (a[0] + b[0], a[1] + b[1])


def opening(session):
    """The agent speaks first."""
    return _reply(session, GREETING)


OT_WEEKS_ASSUMED = {                                 # no month named, no weeks said: the fallback, said aloud
    "en-mix": "I am taking {w} weeks in the month. ",
    "hi-roman": "Mahine ke {w} hafte maan raha hoon. ",
    "hi": "महीने के {w} हफ़्ते मान रहा हूँ। ",
    "mr": "महिन्याचे {w} आठवडे धरतो आहे. ",
    "gu": "મહિનાના {w} અઠવાડિયા માની રહ્યો છું. ",
}

OT_WEEK_NOTE = {
    "en-mix": "{p} hours of overtime a week × {w} weeks = about {t} hours. ",
    "hi-roman": "Hafte mein {p} ghante overtime × {w} hafte = kareeb {t} ghante. ",
    "hi": "हफ़्ते में {p} घंटे ओवरटाइम × {w} हफ़्ते = क़रीब {t} घंटे। ",
    "mr": "आठवड्यात {p} तास ओव्हरटाइम × {w} आठवडे = साधारण {t} तास. ",
    "gu": "અઠવાડિયે {p} કલાક ઓવરટાઇમ × {w} અઠવાડિયા = આશરે {t} કલાક. ",
}


def readback(f, lang="hi", offer_extras=False, extras=None, plan=None):
    x = extras or {}
    if x.get("ot_per_week") and x.get("ot_weeks"):      # 3b: the weekly overtime assumption, said aloud
        v = {"p": x["ot_per_week"], "w": f"{x['ot_weeks']:g}", "t": x["overtime_hours"]}
        rest = _readback(f, lang, offer_extras, extras, plan)
        a = OT_WEEKS_ASSUMED if x.get("ot_weeks_assumed") else {k: "" for k in OT_WEEKS_ASSUMED}
        if lang == "hi":
            return (a["hi-roman"].format(**v) + OT_WEEK_NOTE["hi-roman"].format(**v) + rest[0],
                    a["hi"].format(**v) + OT_WEEK_NOTE["hi"].format(**v) + rest[1])
        note = a.get(lang, a["en-mix"]).format(**v) + OT_WEEK_NOTE.get(lang, OT_WEEK_NOTE["en-mix"]).format(**v)
        if lang == "en-mix":
            import i18n
            return i18n._made(note + rest[0])
        return note + rest[0], note + rest[1]
    return _readback(f, lang, offer_extras, extras, plan)


def _readback(f, lang="hi", offer_extras=False, extras=None, plan=None):
    if plan:          # FIX C: a monthly (or full-week weekly) wage, read back as it was said, no per-day
        import i18n
        return i18n.monthly_readback(plan, f, lang, extras)
    if lang == "mr":
        return readback_mr(f, offer_extras, extras)
    if lang == "gu":
        return readback_gu(f, offer_extras, extras)
    if lang == "en-mix":
        return readback_en(f, offer_extras, extras)
    adv = (f"{to_words(f['advance'])} advance", f"{format_money(f['advance'])} एडवांस") if f["advance"] else \
          ("koi advance nahi", "कोई एडवांस नहीं")
    paid = (f"{to_words(f['payments'])} paid", f"{format_money(f['payments'])} मिले") if f["payments"] else \
           ("abhi tak kuch nahi mila", "अब तक कुछ नहीं मिला")
    ex_s, ex_h = "", ""
    if extras and extras.get("overtime_hours"):
        ex_s += f", {to_words(extras['overtime_hours'])} ghante overtime {to_words(extras['overtime_rate'])} ke rate se"
        ex_h += f", {extras['overtime_hours']} घंटे ओवरटाइम {format_money(extras['overtime_rate'])} घंटा"
    if extras and extras.get("deductions"):
        ex_s += f", {to_words(extras['deductions'])} katauti"
        ex_h += f", {format_money(extras['deductions'])} कटौती"
    if extras and extras.get("bonus"):
        ex_s += f", {to_words(extras['bonus'])} bonus"
        ex_h += f", {format_money(extras['bonus'])} बोनस"
    line = (f"Confirm karta hoon: {to_words(f['days'])} din, {to_words(f['rate'])} roz, {adv[0]}, {paid[0]}{ex_s}. Sahi hai?",
            f"कन्फ़र्म करता हूँ: {f['days']} दिन, {format_money(f['rate'])} रोज़, {adv[1]}, {paid[1]}{ex_h}। सही है?")
    if offer_extras:
        line = _join(line, (" Overtime ya katauti thi to woh bhi bataiye.", " ओवरटाइम या कटौती थी तो वह भी बताइए।"))
    return line


def result_line(case, lang="hi"):
    """Reads every line of the card aloud, then offers the three choices (or ends when ₹0 is owed)."""
    if lang == "mr":
        return result_mr(case)
    if lang == "gu":
        return result_gu(case)
    if lang == "en-mix":
        return result_en(case)
    r = format_inr                     # ₹ digits throughout, as on the read-back and the bill: never words and digits mixed
    shown = [f"Kul kamaai {r(case['expected'])}."]
    spoken = [f"कुल कमाई {r(case['expected'])}।"]
    if case["received"]:
        shown.append(f"Advance {r(case['advance'])}, ab tak mila {r(case['payments'])}, "
                     f"kul mila {r(case['received'])}.")
        spoken.append(f"एडवांस {r(case['advance'])}, अब तक मिला {r(case['payments'])}, कुल मिला {r(case['received'])}।")
    else:
        shown.append("Abhi tak kuch nahi mila.")
        spoken.append("अभी तक कुछ नहीं मिला।")
    if case["outstanding"] <= 0:
        if (case.get("advance") or 0) > (case.get("expected") or 0):
            ex = format_inr(case["advance"] - case["expected"])
            shown.append(f"Baaki ₹0, lekin advance {ex} zyada hai. Case save ho gaya.")
            spoken.append(f"बाकी ₹0, लेकिन एडवांस {ex} ज़्यादा है। केस सेव हो गया।")
        else:
            shown.append("Hisaab ke hisaab se koi paisa baaki nahi hai. Case save ho gaya.")
            spoken.append("हिसाब के हिसाब से कोई पैसा बाकी नहीं है। केस सेव हो गया।")
    else:
        shown.append(f"Baaki {r(case['outstanding'])}. {CHOICES[0]}")
        spoken.append(f"बाकी {r(case['outstanding'])}। {CHOICES[1]}")
    return (" ".join(shown), " ".join(spoken))


def _accept_number(field, answer):
    """Validate the reader's answer for a numeric field. Several amounts come back as `parts`;
    Python adds them here."""
    if answer.get("confidence") != "high":
        return None
    parts = answer.get("parts")
    if parts:
        if not all(isinstance(p, int) and not isinstance(p, bool) and p >= 0 for p in parts):
            return None
        value = sum(parts)
    else:
        value = answer.get("value")
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    lo, hi = LIMITS[field]
    return value if lo <= value <= hi else None


def _accept_bool(answer):
    value = answer.get("value")
    return value if isinstance(value, bool) and answer.get("confidence") == "high" else None


def _advance_to(session, state):
    session["state"] = state
    session["failures"] = 0


def _plan_earnings(session, plan):
    """What the plan earns before any advance (bonus and deductions in): the number the advance is checked against."""
    x = session.get("extras") or {}
    return derive.plan_base(plan) + (x.get("bonus") or 0) - (x.get("deductions") or 0)


def _advance_over_plan(session, plan):
    return (session["facts"].get("advance") or 0) > _plan_earnings(session, plan)


def _has_dates_or_month(session):
    """True when the agent's or the rules' memory carries the dates or the month the worker is claiming for:
    a date_range or month_name observation, or a dispute_month ledger entry still active."""
    for o in session.get("observations") or []:
        if o.get("type") in ("date_range", "month_name"):
            return True
    for e in session.get("ledger") or []:
        if e.get("kind") == "dispute_month" and e.get("status", "active") not in ("superseded", "removed"):
            return True
    return False


def pre_readback_question(session):
    """The question Python asks before a read-back that would rest on a number the worker never said: a part
    month divided by an unstated 26 ("Kaunsa mahina tha?"), or weekly overtime in a month with no name (the month,
    then the weeks). Each is asked once; after "pata nahi" the read-back says the fallback out loud. None when
    nothing is missing."""
    if not dates_talk.supported(session.get("language")):
        return None
    done = session.setdefault("pyq_done", [])
    plan = current_plan(session) if session.get("facts") else session.get("wage_plan")
    if plan and plan.get("unit") == "month" and plan.get("partial") and plan.get("agreed_assumed") \
            and "work_month" not in done:
        done.append("work_month")
        return "work_month"
    # the date question before the read-back: a monthly wage with no dates and no month. The agent would
    # otherwise read back and save a case with "the worker did not give exact dates" on the bill (live transcript:
    # "I didn't get the monthly amount" -> readback ₹7,000, no month). Agent path only (ledger has entries); a
    # weekly or daily wage without a month does not need one to be valid ("one week's work" is a complete case).
    if plan and plan.get("unit") == "month" and not plan.get("partial") and "work_month" not in done \
            and session.get("ledger") and not _has_dates_or_month(session):
        done.append("work_month")
        return "work_month"
    if plan and "advance_exceeds" not in done and _advance_over_plan(session, plan):
        done.append("advance_exceeds")
        return "advance_exceeds"
    x = session.get("extras") or {}
    scope = _month_scope(session)
    if x.get("ot_per_week") and scope and not scope[1] and not x.get("ot_weeks_said"):
        if "ot_month" not in done:
            done.append("ot_month")
            return "ot_month"
        if "ot_weeks" not in done:
            done.append("ot_weeks")
            return "ot_weeks"
    return None


def _ask(session, state, prefix=None):
    """Move to `state` and ask its question (or the read-back for CONFIRM)."""
    if state == CONFIRM:
        kind = pre_readback_question(session)
        if kind:                                     # asked instead of the read-back; the answer comes back here
            session["pyq"] = kind
            _advance_to(session, ASK_PAYMENTS)
            if kind == "advance_exceeds":
                plan = current_plan(session) if session.get("facts") else session.get("wage_plan")
                line = dates_talk.advance_exceeds_q(session.get("language"), session["facts"].get("advance") or 0,
                                                    _plan_earnings(session, plan))
            else:
                line = dates_talk.question(session.get("language"), kind)
            return _join(prefix, line) if prefix else line
    _advance_to(session, state)
    if state == CONFIRM:
        line = readback(session["facts"], session.get("language", "hi"),
                        offer_extras=not session.get("extras_offered"), extras=session.get("extras"),
                        plan=current_plan(session))
        session["extras_offered"] = True
    else:
        line = STATES[state]["question_hi"]
    return _join(prefix, line) if prefix else line


def _correct_at_readback(session, text, fixed):
    """Apply the numbers corrected at the read-back. Under a monthly or weekly wage the facts hold (count, wage),
    so a new day count or rate goes through derive ("nahi, 20 din" of a 10,000 month is 10,000 / 26 x 20), never
    straight into days x a monthly wage."""
    plan = current_plan(session)
    session["facts"].update(fixed)
    if not plan or not {"days", "rate"} & set(fixed):
        return
    new = [o for o in observe.extract(text) if o["type"] in ("explicit_days", "rate", "period") and o.get("per") != "hour"]
    if "days" in fixed and not any(o["type"] == "explicit_days" for o in new):
        new.append({"type": "explicit_days", "value": fixed["days"]})
    kinds = {o["type"] for o in new}
    session["observations"][:] = [o for o in session["observations"]
                                  if o.get("type") not in kinds or o.get("per") == "hour"] + new
    if session.get("ledger"):                 # the agent's memory is superseded by what the worker just said
        dead = {"days": ("regular_days",), "rate": ("daily_rate", "weekly_rate", "monthly_rate")}
        for e in session["ledger"]:
            if "rate" in fixed and e.get("kind") in dead["rate"]:
                e["status"] = "superseded"
    session["wage_plan"] = None
    canon = _refresh(session)["canonical"]
    if session.get("ledger") and "days" in fixed and not canon.get("wage_plan"):
        canon = {**canon, "wage_plan": _ledger_plan(plan, fixed["days"])}
    p = canon.get("wage_plan")
    if p:
        session["wage_plan"], session["facts"]["days"], session["facts"]["rate"] = p, p["count"], p["amount"]
        session["plan_facts"] = [p["count"], p["amount"]]
    else:
        # no plan any more ("mahine ke 10000", then "roz 800 tha"): the plan's count was months or weeks, never days;
        # a number the worker has not said is asked, not assumed
        session["plan_facts"] = None
        for slot in ("days", "rate"):
            if canon.get(slot):
                session["facts"][slot] = canon[slot]
            elif slot not in fixed:
                session["facts"].pop(slot, None)


def _ledger_plan(plan, days):
    """The plan of an agent session with a corrected day count."""
    if plan["unit"] == "month":
        return derive.monthly_plan(plan["monthly"], 1, None, plan.get("month"), days_worked=days,
                                   agreed_days=None if plan.get("agreed_assumed", True) else plan.get("agreed_days"))
    return None


def _step_core(session, text, extract):
    """One worker turn. `extract(field, question, text)` -> {"field", "value", "confidence"[, "parts"]}."""
    state = session["state"]
    text = (text or "").strip()
    record_turn(session, text, state)

    if state == FOLLOWUP:                               # reply to "thekedar ne kya kaha?"
        return followup_reply(session, text)

    if state == START:
        bare = re.fullmatch(r"\s*(\d{1,2})\s*[.!]?\s*", text or "")
        if bare and 1 <= int(bare.group(1)) <= 31 and "days" not in session["facts"]:
            # a bare "6" as the first answer: the days worked, said back at once so the worker can correct it
            # (the read-back confirms it again before any maths). Test run 100, case N5.
            session["facts"]["days"] = int(bare.group(1))
            said = (f"Theek hai, din {session['facts']['days']}. ", f"ठीक है, {session['facts']['days']} दिन। ")
            return _reply(session, _join(said, _ask(session, _next_missing(session))), facts=dict(session["facts"]),
                          parsed={"field": "days", "value": session["facts"]["days"]})
        stored = _merge_tagged(session, text)           # "6 din, 700 roz" in the first message counts
        ctx = rules_context(None, text)                 # "pichhle hafte bimar tha": say something human
        for note in rules_notes(text):
            _note(session, note)
        line = _ask(session, _next_missing(session))
        return _reply(session, _join(ctx["line"], line) if ctx and ctx["line"] else line,
                      **({"facts": dict(session["facts"])} if stored else {}))

    if state in (ASK_DAYS, ASK_RATE, ASK_ADVANCE, ASK_PAYMENTS):
        field = STATES[state]["extract_field"]
        tagged = tagged_facts(text)
        fixes = {f: v for f, v in tagged.items() if f != field and f in session["facts"]
                 and session["facts"][f] != v and LIMITS[f][0] <= v <= LIMITS[f][1]}
        if fixes and field not in tagged:              # "sorry, advance 500 tha": a correction, not this answer
            session["facts"].update(fixes)
            session["turns"][-1]["corrected"] = dict(fixes)
            f, v = next(iter(fixes.items()))
            said = (f"Theek hai, {SLOT_HI[f][0]} {to_words(v)} kar diya. ", f"ठीक है, {v} {SLOT_HI[f][1]} कर दिया। ")
            return _reply(session, _join(said, STATES[state]["question_hi"]), corrected=fixes,
                          facts=dict(session["facts"]))
        ctx = rules_context(field, text)
        if ctx:
            _note(session, ctx["note"])
        value = None if ctx and ctx["block"] else _accept_number(field, extract(field, session["last_agent_text"], text))
        if value is None:
            if ctx and ctx["block"]:                          # "3 saal" / "ek hafta" is not a day count: ask
                return _reply(session, ctx["line"], reasked=True, context=True)
            if ctx and ctx["line"]:                           # hospital, loan...: respond, then ask again
                return _reply(session, _join(ctx["line"], STATES[state]["question_hi"]), context=True)
            session["failures"] += 1
            if session["failures"] == 1:                      # re-ask once, simpler
                return _reply(session, _reask(session, state), reasked=True)
            # second miss: flag for help and move on where we safely can
            if field not in session["needs_assistance"]:
                session["needs_assistance"].append(field)
            if field in ("advance", "payments"):
                session["facts"][field] = 0
                return _reply(session, _ask(session, _next_missing(session), prefix=ASSIST_ZERO),
                              parsed={"field": field, "value": 0, "assumed": True})
            # days and rate cannot be guessed: keep asking, a different way each time
            return _reply(session, _reask(session, state), reasked=True)
        session["facts"][field] = value
        session["turns"][-1]["value"] = value
        if field in session["needs_assistance"]:
            session["needs_assistance"].remove(field)
        _merge_tagged(session, text, skip=field)         # other facts said in the same breath
        nxt = _ask(session, _next_missing(session))
        return _reply(session, _join(ctx["line"], nxt) if ctx and ctx["line"] else nxt,
                      parsed={"field": field, "value": value}, facts=dict(session["facts"]))

    if state == CONFIRM:
        if mentions_extras(text):                     # "haan, aur overtime bhi tha"
            return extras_step(session, text, first=True)
        ok = _accept_bool(extract("confirm", session["last_agent_text"], text))
        # "nahi, din 5 the", but also "500 mile" or "haan, 500 mile": a different number is a correction whether or
        # not the worker says "nahi"; confirming over it would keep a wrong number (corpus W015)
        fixed = {f: v for f, v in tagged_facts(text).items() if LIMITS[f][0] <= v <= LIMITS[f][1]
                 and session["facts"].get(f) != v}
        seen = observe.extract(text)
        # "एडवांस नहीं" / "advance nahi tha" over a read-back advance: the advance is 0, not a general "no"
        if "advance" not in fixed and session["facts"].get("advance") and any(
                o["type"] == "advance" and o.get("value") == 0 and not o.get("ambiguous") for o in seen):
            fixed["advance"] = 0
        # "har hafte chaar din": days a week, not a 4-day job; the day count is asked again through derive
        freq = next((o for o in seen if o["type"] == "frequency" and o.get("days_per_week")), None)
        if freq and fixed.get("days") == freq["days_per_week"] and current_plan(session):
            fixed.pop("days")          # a monthly or weekly wage: days a week do not change the count of months or weeks
            if not fixed and ok is None:
                d = freq["days_per_week"]
                return _reply(session, _ask(session, CONFIRM, prefix=(f"Hafte mein {d} din. ", f"हफ़्ते में {d} दिन। ")))
        if freq and fixed.get("days") == freq["days_per_week"]:
            fixed.pop("days")
            if fixed:
                _correct_at_readback(session, text, fixed)
            session["facts"].pop("days", None)
            # the day count read back is in question: ask how many weeks, not re-use it
            session["observations"][:] = [o for o in session["observations"] if o.get("type") != "explicit_days"]
            session["state"] = ASK_DAYS
            derived = derive_turn(session, text)
            if derived is not None:
                return derived
            return _reply(session, _ask(session, ASK_DAYS), facts=dict(session["facts"]))
        if ok is None and not fixed:
            session["failures"] += 1
            return _reply(session, STATES[CONFIRM]["simpler"], reasked=True)
        if fixed:                         # a number that differs from what was read back: fix it, read back again
            f, v = next(iter(fixed.items()))
            _correct_at_readback(session, text, fixed)
            session["turns"][-1]["corrected_at_readback"] = {"field": f, "value": v}
            said = (f"Theek hai, {SLOT_HI[f][0]} {to_words(v)} kar diya. ", f"ठीक है, {v} {SLOT_HI[f][1]} कर दिया। ")
            if f == "advance" and v == 0:
                said = ("Theek hai, koi advance nahi. ", "ठीक है, कोई एडवांस नहीं। ")
            return _reply(session, _ask(session, _next_missing(session), prefix=said), corrected=True,
                          parsed={"field": f, "value": v}, facts=dict(session["facts"]))
        said_again = [(_OBS_SLOT[o["type"]], o.get("value")) for o in observe.extract(text) if o["type"] in _OBS_SLOT and not o.get("range")]
        if not ok and not said_again and says_none(text) and session["facts"].get("payments") == 0 and set(tokens(text)) & observe.PAID:
            said_again = [("payments", 0)]             # "kuch nahi mila"
        if not ok and said_again and all(session["facts"].get(k) == v for k, v in said_again):
            return _reply(session, _ask(session, CONFIRM))     # "kuch nahi mila" again: the number already read back, not a "no"
        if not ok:                        # "nahi" / "no" / "नाही" / "ના": the edit panel, not a restart
            return _reply(session, EDIT_OPEN, edit_open=True, facts=dict(session["facts"]))
        return calculate(session)

    if state == ASK_EXTRAS:
        return extras_step(session, text)

    if state == ASK_SEND:
        picked = parse_actions(text)
        if not picked and wants_none(text):
            session["actions_checked"] = []
            lang = session.get("language", "hi")
            return _reply(session, none_line(lang), line_lang=lang, actions_checked=[])
        if not picked:
            session["failures"] += 1
            return _reply(session, STATES[ASK_SEND]["simpler"], reasked=True)
        session["actions_checked"] = picked
        lang = session.get("language", "hi")
        return _reply(session, actions_line(picked, lang), line_lang=lang, actions_checked=picked)

    if state == SHOW_PREVIEW:              # waiting for the button tap; words alone don't send
        return _reply(session, PREVIEW)

    return _reply(session, DONE_LINE)


# ---------- LLM dialogue policy: the LLM decides the next move, Python guards it ----------

ORDER = (("days", ASK_DAYS), ("rate", ASK_RATE), ("advance", ASK_ADVANCE), ("payments", ASK_PAYMENTS))
ASK_STATE = dict(ORDER)
WHAT_WRONG = ("Kya galat hai? Din, roz ki mazdoori, advance ya mila hua paisa: sahi number boliye.",
              "क्या गलत है? दिन, रोज़ की मज़दूरी, एडवांस या मिला हुआ पैसा: सही नंबर बोलिए।")
SORRY = ("Maaf kijiye, theek se samajh nahi aaya. ", "माफ़ कीजिए, ठीक से समझ नहीं आया। ")
# Phase 65d: a "no" at the read-back opens the edit panel (the four numbers, editable) instead of
# asking again which one is wrong.
EDIT_OPEN = ("Koi baat nahi. Neeche number badaliye, phir Dobara hisaab dabaiye.",
             "कोई बात नहीं। नीचे नंबर बदलिए, फिर दोबारा हिसाब दबाइए।")
STALL_LIMIT = 3        # one ask + two rephrases of the same number with nothing new -> Python moves on
TURN_CAP = 12          # worker turns; after this the agent stops collecting and points to help
HELPLINE = ("Abhi poora hisaab nahi ban paaya. Jo aapne bataya woh screen par hai. Kisi saathi, union ya "
            "India Labourline 1800-833-9020 se madad lijiye.",
            "अभी पूरा हिसाब नहीं बन पाया। जो आपने बताया वह स्क्रीन पर है। किसी साथी, यूनियन या "
            "इंडिया लेबरलाइन 1800-833-9020 से मदद लीजिए।")
_NO_ADVANCE = re.compile(r"\b(advance|एडवांस)\s+(nahi|nahin|nai|no|नहीं|नही)\b|\bno\s+advance\b|"
                         r"\b(koi|kuch)\s+advance\s+(nahi|nahin|नहीं)\b", re.I)


def _next_missing(session):
    for field, state in ORDER:
        if field not in session["facts"]:
            return state
    return CONFIRM


def _with(prefix, line):
    return _join(prefix, line) if prefix else line


def _norm(s):
    return " ".join("".join(ch for ch in s.lower() if ch.isalnum() or ch.isspace()).split())


def _note(session, note):
    if note and note.lower() not in (n.lower() for n in session["context_notes"]):
        session["context_notes"] = (session["context_notes"] + [note])[-6:]


def _recently_said(session, text):
    """Numbers in the worker's latest message and the one before it ("2000 ka loan" ... "haan,
    woh kaat liya" makes 2000 the advance)."""
    earlier = [t["worker"] for t in session["turns"][-2:-1] if t.get("worker")]
    return set(parse_amounts(text)).union(*(parse_amounts(w) for w in earlier))


def accept_extracted(session, text, decision):
    """Validate the numbers the policy heard. A number counts only if the worker actually said
    it (in this message or the one before), is in a plausible range, and (for ₹0) the worker said "nothing".
    Python adds multiple amounts. Returns (stored {slot: value}, rejected [slot])."""
    heard = _recently_said(session, text)
    stored, rejected = {}, []
    moving_on = decision["action"] in ("ask_slot", "conclude")
    for item in decision["extracted"]:
        slot, value = item["slot"], item["value"]
        if item["confidence"] != "high" and not moving_on:
            session["unresolved"] = sorted(set(session["unresolved"]) | {slot})   # e.g. two different rates
            continue
        # "shayad 600" and the policy moves on: keep it; the mandatory read-back will check it
        parts = value if isinstance(value, list) else [value]
        ok = all(p in heard or (p == 0 and says_nothing(text)) for p in parts)
        total = sum(parts)                       # Python adds, never the model
        lo, hi = LIMITS[slot]
        if total == 0 and slot in ("days", "rate"):
            ok = False
        if not ok or not lo <= total <= hi:
            rejected.append(slot)
            continue
        if session["facts"].get(slot) != total:  # new or changed only
            session["facts"][slot] = stored[slot] = total
        if slot in session["needs_assistance"]:
            session["needs_assistance"].remove(slot)
        session["unresolved"] = [u for u in session["unresolved"] if u != slot]
    return stored, rejected


def guard_line(session, text, decision):
    """The policy's line, if it is safe to say: not empty, not a word-for-word repeat of the last
    question, and no amount the worker did not say (so never a total or an amount owed)."""
    shown, spoken = decision["agent_text"], decision["agent_text_hi"]
    if not shown or _norm(shown) in {_norm(a) for a in _last_agent_lines(session)}:
        return None
    allowed = _recently_said(session, text) | set(session["facts"].values())
    digits = {int(d) for d in re.findall(r"\d+", (shown + " " + spoken).replace(",", ""))}
    # number words: only amounts of 100+ count ("saath" is also "together", not just 60)
    words = {n for n in parse_amounts(shown) + parse_amounts(spoken) if n >= 100}
    if any(n > 31 and n not in allowed for n in digits | words):
        return None
    return (shown, spoken)


def _last_agent_lines(session, n=2):
    """The agent's last n lines before this turn (the repetition detector compares against them)."""
    lines = [t["agent"] for t in session["turns"][-n:] if t.get("agent")]
    return lines or [session["last_agent_text"]]


def _question_of(line):
    parts = [p for p in re.split(r"(?<=[.!?।])\s+", line.strip()) if p]
    return _norm(parts[-1]) if parts else ""


def _statements(line):
    """The line without its question sentences: an acknowledgement to put before the read-back."""
    if not line:
        return None
    keep = [[p for p in re.split(r"(?<=[.!?।])\s+", x.strip()) if p and "?" not in p
             and not any(w in p.lower() for w in _PROMPT_WORDS)] for x in line]
    shown, spoken = " ".join(keep[0]), " ".join(keep[1])
    return (shown + " ", (spoken or shown) + " ") if shown and len(shown) <= 200 else None


def _python_first(session, text, state, stored):
    """What the rules path reads without doubt, taken on the policy path too (live corpus F5, D2,
    G12, G14). Returns Python's acknowledgement when it filled the number itself (the policy's line
    is then dropped: it was still asking for it), else None.
    - At the advance question, a plain no with no amount ("nahi", "nil", "nahi, woh alag hai") is ₹0.
    - Days or rate said again with their unit ("600 roz") but different from what is stored, and
      not picked up by the policy: stored as the new value, so the turn asks "kaunsa sahi hai?"."""
    f = session["facts"]
    for field, value in tagged_facts(text).items():
        if field in ("days", "rate") and field in f and field not in stored and f[field] != value \
                and LIMITS[field][0] <= value <= LIMITS[field][1]:
            f[field] = stored[field] = value
    if state == ASK_ADVANCE and "advance" not in f and not parse_amounts(text) and says_nothing(text):
        f["advance"] = stored["advance"] = 0
        if set(tokens(text)) & {"alag", "अलग"}:
            _note(session, "Private loan, not cut from wages")
            return ("Theek hai, woh alag udhaar hai; mazdoori ka advance 0 likhta hoon. ",
                    "ठीक है, वह अलग उधार है; मज़दूरी का एडवांस 0 लिखता हूँ। ")
        return ("Theek hai, koi advance nahi. ", "ठीक है, कोई एडवांस नहीं। ")
    return None


def backstop(session, text, decision, rejected=()):
    """Facts the policy missed but the worker clearly stated with a fact word ("rate 700",
    "advance nahi"). Only for numbers still missing that the policy did not mention at all, or
    whose value Python rejected because the worker never said it ("nabbe hazaar teen sau" read as
    90000 + 300): then Python's own reading of the sentence is used."""
    if decision["action"] not in ("ask_slot", "conclude"):
        return {}                                # the policy is clarifying: trust it, do not guess
    mentioned = {item["slot"] for item in decision["extracted"]} - set(rejected)
    stored = {}
    asked = SLOT_OF.get(session["state"])
    amounts = parse_amounts(text)
    if asked in rejected and asked not in session["facts"] and len(amounts) == 1 and \
            not tagged_facts(text).keys() - {asked}:
        lo, hi = LIMITS[asked]               # one amount, the answer to the question asked
        if lo <= amounts[0] <= hi and not (amounts[0] == 0 and asked in ("days", "rate")):
            session["facts"][asked] = stored[asked] = amounts[0]
    for field, value in tagged_facts(text).items():
        lo, hi = LIMITS[field]
        if field not in mentioned and field not in session["facts"] and lo <= value <= hi:
            session["facts"][field] = stored[field] = value
    if "advance" not in mentioned and "advance" not in session["facts"] and _NO_ADVANCE.search(text):
        session["facts"]["advance"] = stored["advance"] = 0
    return stored


def _reask(session, state):
    """A re-ask that changes with each miss and is never the same words as the last line."""
    options = [STATES[state]["simpler"], STATES[state].get("example"), _join(ASSIST_NUMBER, STATES[state]["simpler"]),
               STATES[state].get("question_hi")]
    options = [o for o in options if o and _norm(o[0]) != _norm(session["last_agent_text"])]
    return options[max(session["failures"] - 1, 0) % len(options)]


_PROMPT_WORDS = ("bataiye", "batayein", "bataye", "boliye", "batao", "bolo")


def _ends_with_question(line):
    """The line already asks something: a "?" or a closing "bataiye" / "boliye"."""
    last = re.split(r"(?<=[.!?।])\s+", line[0].strip())[-1].lower()
    return "?" in line[0] or any(w in last for w in _PROMPT_WORDS)


BETA_FIXED_HINDI = ("bn", "ta", "te")   # the LLM speaks these; Python's fixed lines stay Hindi


def _mix(session, llm, py):
    """The policy's line followed by one of Python's fixed lines, in one voice. Returns (line, lang)."""
    lang = session.get("language", "hi")
    if not llm:
        return py, None
    if lang in BETA_FIXED_HINDI:          # beta: never one reply in two voices; the fixed line wins
        return py, None
    if lang in ("mr", "gu", "en-mix"):
        if not _llm_ok(session, llm):     # BUG 2: a mixed LLM line is dropped; Python's fixed line stays
            return localise(session, py)[0], lang
        return _join(llm, localise(session, py)[0]), lang
    return _join(llm, py), None


_SCRIPT = {"mr": ("\u0900", "\u097F"), "gu": ("\u0A80", "\u0AFF"), "bn": ("\u0980", "\u09FF"), "ta": ("\u0B80", "\u0BFF"),
           "te": ("\u0C00", "\u0C7F"), "en-mix": ("A", "z")}


def _script_ok(session, line):
    """In Marathi, Bengali, Tamil and Telugu the policy's line must be in that script; a Roman
    Hinglish line would be read by the wrong voice."""
    rng = _SCRIPT.get(session.get("language", "hi"))
    if not rng or not line:
        return True
    letters = [ch for ch in line[0] if ch.isalpha()]
    return bool(letters) and sum(rng[0] <= ch <= rng[1] for ch in letters) / len(letters) > 0.6


# Phase 64c: the language rule is checked, not hoped for. If the worker's message is mostly one
# script and the policy's reply (the field that will be shown) is mostly not, ask the LLM once more.
LANG_NUDGE = {"latin": "Reply in English or Hinglish, not in Devanagari.",
              "deva": "Reply in Devanagari (Hindi or Marathi, as the worker wrote), not in Latin script.",
              "gu": "Reply in Gujarati script, not in Latin or Devanagari.",
              "english": "The worker wrote in English. Reply in English, not in Hinglish."}


def script_nudge(session, text, decision):
    """The re-prompt for a reply in the wrong script, or None. Worker >60% one script and reply <40% it."""
    import language
    if session.get("language_locked"):   # a chosen language: the reply must be in ITS script, not the worker's
        lang = session.get("language", "hi")
        want = {"gu": "gu", "mr": "deva", "en-mix": "latin"}.get(lang) or \
            ("deva" if session.get("hi_script") == "deva" else "latin")
        hindi_deva = lang == "hi" and want == "deva"
        shown = decision.get("agent_text_hi" if hindi_deva else "agent_text") or ""
        if language.script_mix(shown)[want] < 0.4:
            return LANG_NUDGE[want]
        if lang == "en-mix" and language.hinglish_words(shown) >= 2:
            return LANG_NUDGE["english"]
        return None
    worker = language.script_mix(text)
    for k in ("latin", "deva", "gu"):
        if worker[k] > 0.6:
            hindi_deva = k == "deva" and session.get("language") == "hi"
            shown = decision.get("agent_text_hi" if hindi_deva else "agent_text") or ""
            if language.script_mix(shown)[k] < 0.4:
                return LANG_NUDGE[k]
            # same script, wrong language: an English worker answered in Hinglish
            if k == "latin" and session.get("language") == "en-mix" and language.hinglish_words(shown) >= 2:
                return LANG_NUDGE["english"]
            return None
    return None


def decide_mirrored(session, text, decide):
    """decide(session, text, nudge=None) -> decision. At most one re-prompt; the turn log records it."""
    first = decide(session, text)
    nudge = first and script_nudge(session, text, first)
    if not nudge:
        return first
    again = decide(session, text, nudge=nudge)
    session["mirror_retry"] = {"nudge": nudge, "fixed": bool(again and not script_nudge(session, text, again))}
    return again or first


def _llm_lang(session):
    lang = session.get("language", "hi")
    return lang if lang in ("mr", "gu", "en-mix") + BETA_FIXED_HINDI else None


_CORRECTION = {"nahi", "nahin", "galat", "sorry", "actually", "matlab", "asal", "sahi", "दरअसल", "गलत", "नहीं",
               "maaf", "wait", "ruko", "balki", "बल्कि", "correction", "change"}
_OLD = {"pehla", "pehle", "pehlawala", "purana", "first", "old", "पहला", "पहले", "पुराना"}
_NEW = {"doosra", "dusra", "naya", "abhi", "second", "new", "latest", "दूसरा", "नया", "अभी"}
SLOT_HI = {"days": ("din", "दिन"), "rate": ("roz", "रुपये रोज़"), "advance": ("advance", "रुपये एडवांस"),
           "payments": ("mile", "रुपये मिले")}


def conflict_question(slot, old, new):
    w = SLOT_HI[slot]
    return (f"Aapne pehle {to_words(old)} {w[0]} kaha, ab {to_words(new)} {w[0]}: kaunsa sahi hai?",
            f"आपने पहले {old} {w[1]} कहा, अब {new} {w[1]}: कौन-सा सही है?")


def resolve_conflict(session, text):
    """The worker's answer to "kaunsa sahi hai?". Both values stay in the turn log."""
    c = session["pending_conflict"]
    session["pending_conflict"] = None
    words, said = set(tokens(text)), set(parse_amounts(text))
    if c["old"] in said and c["new"] not in said or words & _OLD:
        pick, how = c["old"], "worker chose the earlier value"
    elif c["new"] in said or words & _NEW or parse_yes_no(text) is True:
        pick, how = c["new"], "worker chose the later value"
    else:
        pick, how = c["new"], "unclear answer: the latest value is kept; the read-back checks it"
    session["facts"][c["slot"]] = pick
    session["turns"][-1]["conflict"] = {**c, "chosen": pick, "how": how}
    return c["slot"], pick


def _step_policy_core(session, text, decision):
    """One worker turn driven by the LLM dialogue policy. The policy chooses what to say and
    which number to go after; Python keeps the frame, accepts only numbers the worker said,
    breaks loops, forces the read-back before any maths, and does the maths."""
    state = session["state"]
    text = (text or "").strip()
    if state in (FOLLOWUP, ASK_EXTRAS) or (state == CONFIRM and mentions_extras(text)):
        return _step_core(session, text, local_extract)  # Python-only steps, same in both paths
    record_turn(session, text, state, action=decision["action"])
    session["turn_count"] += 1
    resolved = resolve_conflict(session, text) if session.get("pending_conflict") else None
    before = dict(session["facts"])
    if decision["context_delta"]:
        _note(session, decision["context_delta"])
    stored, rejected = accept_extracted(session, text, decision)
    if resolved:                       # the answer to "kaunsa sahi hai?" decides, not a re-extraction
        session["facts"][resolved[0]] = resolved[1]
        stored[resolved[0]] = resolved[1]
    python_said = None
    if state != CONFIRM:
        stored.update(backstop(session, text, decision, rejected))
        python_said = _python_first(session, text, state, stored)
    session["turns"][-1]["facts"] = stored
    line = None if rejected or python_said else guard_line(session, text, decision)
    if line is not None and not _script_ok(session, line):
        line = None
        session["turns"][-1]["guarded"] = "wrong language"
    elif line is None:
        session["turns"][-1]["guarded"] = "rejected number" if rejected else "unsafe or repeated line"
    extra = {"facts": dict(session["facts"]), "action": decision["action"]}
    if stored:
        extra["parsed"] = {"field": list(stored)[-1], "value": list(stored.values())[-1]}

    if state in (START, ASK_DAYS, ASK_RATE, ASK_ADVANCE, ASK_PAYMENTS):
        changed = [k for k in stored if k in before and before[k] != stored[k] and not resolved]
        if changed and not set(tokens(text)) & _CORRECTION:
            slot = changed[0]               # a different value with no "nahi"/"galat": ask, don't guess
            session["pending_conflict"] = {"slot": slot, "old": before[slot], "new": stored[slot]}
            session["turns"][-1]["conflict_asked"] = dict(session["pending_conflict"])
            return _reply(session, conflict_question(slot, before[slot], stored[slot]), action="python_conflict",
                          conflict=dict(session["pending_conflict"]), facts=dict(session["facts"]))
        progressed = bool(stored or decision["context_delta"])
        session["failures"] = 0 if progressed else session["failures"] + 1
        asked = STATES[state]["extract_field"] if state in STATES else None
        if asked and asked not in session["facts"] and not decision["context_delta"]:
            session["misses"][asked] = session["misses"].get(asked, 0) + 1
        nxt = _next_missing(session)
        if nxt == CONFIRM:                      # all four known: the read-back is Python's, always
            joined, lang = _mix(session, _statements(line), _ask(session, CONFIRM))
            return _reply(session, joined, line_lang=lang, **extra)
        if session["turn_count"] >= TURN_CAP:   # hard cap: stop collecting, point to help
            _advance_to(session, DONE)
            session["unresolved"] = sorted(set(session["unresolved"]) | {f for f, _ in ORDER if f not in session["facts"]})
            return _reply(session, HELPLINE, **extra, capped=True)
        prefix = None
        if asked and asked not in session["facts"] and session["misses"].get(asked, 0) >= STALL_LIMIT:
            # asked once and rephrased twice with nothing new: flag it and move on
            if asked not in session["needs_assistance"]:
                session["needs_assistance"].append(asked)
            session["unresolved"] = sorted(set(session["unresolved"]) | {asked})
            if asked in ("advance", "payments"):
                session["facts"][asked] = 0      # shown as "maana" (assumed); the read-back checks it
                session["failures"] = 0
                if _next_missing(session) == CONFIRM:
                    return _reply(session, _ask(session, CONFIRM, prefix=ASSIST_ZERO), action="python_assist",
                                  parsed={"field": asked, "value": 0, "assumed": True}, facts=dict(session["facts"]))
                extra.update(facts=dict(session["facts"]), action="python_assist",
                             parsed={"field": asked, "value": 0, "assumed": True})
                prefix = ASSIST_ZERO
            else:
                prefix = ASSIST_NUMBER           # days or rate cannot be guessed: other numbers first
            line = None
        open_ = [st for f, st in ORDER if f not in session["facts"] and session["misses"].get(f, 0) < STALL_LIMIT]
        nxt = open_[0] if open_ else _next_missing(session)
        target = decision["target_slot"]
        if prefix is None and target in ASK_STATE and ASK_STATE[target] in open_:
            nxt = ASK_STATE[target]             # the policy may choose which open number to go after
        field = STATES[nxt]["extract_field"]
        if prefix:
            moved = nxt != state
            _advance_to(session, nxt)
            q = STATES[nxt]["question_hi"] if moved else _reask(session, nxt)
            return _reply(session, _join(prefix, q), reasked=not moved, moved_on=asked, **extra)
        session["state"] = nxt
        ctx = rules_context(field, text) if line is None and not rejected else None
        if ctx and ctx["line"]:                 # policy line unusable, but the rules know this one
            return _reply(session, ctx["line"] if ctx["block"] else _join(ctx["line"], STATES[nxt]["question_hi"]),
                          guarded=True, **extra)
        if line and not progressed and _question_of(line[0]) in {_question_of(a) for a in _last_agent_lines(session)}:
            line = None                         # same question again with nothing new: rephrase instead
            session["turns"][-1]["guarded"] = "repeated question"
        if line is None:                        # unsafe or repeated line: Python's own question
            prefix = SORRY if rejected else python_said
            q = STATES[nxt]["question_hi"] if not session["failures"] else _reask(session, nxt)
            return _reply(session, _with(prefix, q), reasked=bool(session["failures"]), guarded=True, **extra)
        lang = _llm_lang(session)
        if not _ends_with_question(line):       # every collecting turn moves the hisaab forward
            line, lang = _mix(session, _space(line), STATES[nxt]["question_hi"])
        return _reply(session, line, line_lang=lang, reasked=bool(session["failures"]), **extra)

    if state == CONFIRM:
        if stored:                               # a correction: read everything back again
            _advance_to(session, CONFIRM)
            return _reply(session, readback(session["facts"], session.get("language", "hi"),
                                            extras=session.get("extras"), plan=current_plan(session)),
                          corrected=stored, **extra)
        rules_yes = parse_yes_no(text)
        if (decision["intent"] == "yes" and rules_yes is not False) or (rules_yes is True and decision["intent"] == "other"):
            return _step_core(_undo_turn(session), text, lambda *a: {"value": True, "confidence": "high"})
        if decision["intent"] == "no" or rules_yes is False:
            return _reply(session, EDIT_OPEN, edit_open=True, **extra)   # never guess which number is wrong
        session["failures"] += 1
        return _policy_reask(session, line, STATES[CONFIRM]["simpler"], extra)

    if state == ASK_SEND:
        if parse_actions(text) or wants_none(text):   # Python reads which actions were asked for, never the LLM
            return _step_core(_undo_turn(session), text, lambda *a: None)
        session["failures"] += 1           # unclear: ask once, Python's line ("Which ones — ...?"), not a menu
        return _reply(session, STATES[ASK_SEND]["simpler"], reasked=True, **extra)

    if state == SHOW_PREVIEW:
        return _reply(session, PREVIEW)
    return _reply(session, DONE_LINE)


def _llm_ok(session, line):
    """The policy's line keeps the chosen language (lock.violates: script share, and Hinglish in English)."""
    import lock
    lang = session.get("language", "hi")
    if not line or not session.get("language_locked") or lang not in lock.TEMPLATE or lang == "hi":
        return True
    return not lock.violates(line[0], lang)


def _policy_reask(session, line, reask, extra):
    if line and _ends_with_question(line) and _llm_ok(session, line):
        return _reply(session, line, line_lang=_llm_lang(session), reasked=True, **extra)
    joined, lang = _mix(session, _space(line), reask)
    return _reply(session, joined, line_lang=lang, reasked=True, **extra)


def _space(line):
    return (line[0].rstrip() + " ", line[1].rstrip() + " ") if line else None


def _undo_turn(session):
    """step() records the turn itself; drop the one step_policy() just added."""
    session["turns"].pop()
    session["turn_count"] -= 1
    return session


def _whole_weeks_reconcile(session):
    """Days and a daily rate that are exactly a weekly wage split over whole weeks (6 days × round(₹5,000 / 6) =
    ₹833, for a 6-day week said or assumed out loud) become the weekly wage itself before any sum: whole weeks are
    paid the full weekly wage, never ₹4,998. Any other day count keeps the daily path."""
    f = session.get("facts") or {}
    if session.get("wage_plan") or not isinstance(f.get("days"), int) or not isinstance(f.get("rate"), int):
        return
    obs = session.get("observations") or []
    weekly = _latest([o for o in obs if o.get("per") == "week" and not o.get("range")
                      and isinstance(o.get("value"), (int, float))], "rate")
    if not weekly:
        return
    freq = _latest(obs, "frequency")
    n = derive._num(freq["days_per_week"]) if freq else derive.DEFAULT_DAYS_PER_WEEK
    w = derive._num(weekly["value"])
    if not n or not float(n).is_integer():
        return
    n = int(n)
    if f["days"] >= n and f["days"] % n == 0 and f["rate"] == round(w / n):
        plan = derive.weekly_plan(w, f["days"] // n, n)
        session["wage_plan"] = plan
        f["days"], f["rate"] = plan["count"], plan["amount"]


def calculate(session):
    """CALCULATE → READ_RESULT inside one turn: Python does the maths, the agent reads every line."""
    _advance_to(session, CALCULATE)
    session["intent"] = "wage_dispute"             # a calculation is always a wage account
    f, x = session["facts"], session.get("extras", {})
    _whole_weeks_reconcile(session)
    plan = current_plan(session) or session.get("wage_plan")
    if plan and (f["days"], f["rate"]) != (plan["count"], plan["amount"]):
        # FIX A3: a monthly (or full-week weekly) wage must never be split into days; refuse to compute
        guard = f"{plan['unit']}ly_wage_was_converted"
        log.warning("%s: facts days=%s rate=%s, plan %s", guard, f["days"], f["rate"], plan)
        session.setdefault("guards", []).append(guard)
        _advance_to(session, CONFIRM)
        return _reply(session, readback(f, session.get("language", "hi"), extras=x, plan=plan), guarded=guard)
    if plan:   # a monthly or weekly wage: wage_math through the plan, never days × rate on the facts
        session["case"] = derive.plan_case(plan, f["advance"], f["payments"], x.get("overtime_hours", 0),
                                           x.get("overtime_rate", 0), x.get("deductions", 0), x.get("bonus", 0))
        session["case"].update(days=plan["count"], rate=plan["amount"])
    else:
        session["case"] = calculate_wages(f["days"], f["rate"], f["advance"], f["payments"],
                                          x.get("overtime_hours", 0), x.get("overtime_rate", 0),
                                          x.get("deductions", 0), x.get("bonus", 0))
    if plan:
        import i18n
        session["case"].update(wage_unit=plan["unit"], dispute_scope=plan["unit"], wage_amount=plan["amount"],
                               work_days=plan.get("work_days"), base=derive.plan_base(plan))
        if plan.get("days_worked") is not None:   # Fix 3: monthly ÷ agreed days × days worked
            session["case"].update(agreed_days=plan["agreed_days"], days_worked=plan["days_worked"],
                                   agreed_assumed=plan["agreed_assumed"],
                                   days_said=bool(plan.get("days_said") and plan.get("partial")))
        if plan["unit"] == "month":
            session["case"].update(months=plan["months"], monthly_wage=plan["monthly"])
        elif plan["unit"] == "job":                # a lump sum for the whole job
            session["case"].update(job_total=plan["total"])
        else:
            session["case"].update(weeks=plan["count"], weekly_wage=plan["weekly"])
        session["case"]["breakdown"] = i18n.monthly_breakdown(session["case"], plan, session.get("language", "hi"))
    import bill_dates                              # the work period the worker gave, and a line per month (calendar)
    session["case"].update(bill_dates.work_period(session, session["case"]))
    session["case"]["bill_dates"] = bill_dates.bill_lines(session["case"], session.get("language", "hi"))
    import drafts                                  # the amount to claim, one highlighted bar (drafts.claim)
    session["case"]["claim"] = drafts.claim(session["case"], session.get("language", "hi"))
    _advance_to(session, READ_RESULT)
    line = result_line(session["case"], session.get("language", "hi"))
    owed = session["case"]["outstanding"] > 0
    _advance_to(session, ASK_SEND if owed else DONE)
    # with money owed the case is saved only if the worker ticks "save" (app /actions); nothing owed: saved
    return _reply(session, line, save=not owed, confirmed=True,
                  message_draft=default_message(session) if owed else None)


EDIT_FIELDS = ("days", "rate", "advance", "payments")
EDIT_STATES = (CONFIRM, ASK_SEND, SHOW_PREVIEW, DONE, STAGE_ONE_OFFERED, STAGE_TWO_OFFERED, STAGE_THREE_OFFERED)


def apply_edit(session, values):
    """Phase 65: the worker changed numbers in the edit panel (typed, or dictated by Wispr Flow into
    the field). Each field is read like a spoken number; every change is logged in the transcript as
    {"edit": {"field", "old", "new", "turn"}}; wage_math recalculates. Returns the reply, or an error
    string for a missing or out-of-range number."""
    if session["state"] not in EDIT_STATES or not all(session["facts"].get(f) is not None for f in EDIT_FIELDS):
        return "nothing to edit yet"
    new = {}
    for f in EDIT_FIELDS:
        raw = str(values.get(f, session["facts"][f])).replace(",", "").strip()
        nums = [0] if says_none(raw) else parse_amounts(raw)
        if not nums or not LIMITS[f][0] <= nums[0] <= LIMITS[f][1]:
            return f"{f}: not a number in range"
        new[f] = int(nums[0])
    edits = [{"field": f, "old": session["facts"][f], "new": v, "turn": session["turn_count"]}
             for f, v in new.items() if session["facts"][f] != v]
    for e in edits:
        session["turns"].append({"at": _now(), "agent": session["last_agent_text"], "worker": None,
                                 "state": session["state"], "edit": {**e, "replaces_hash": session.get("case_hash")}})
    session["facts"].update(new)
    session.pop("choice", None)
    if edits:
        session["edited"] = True                 # the next save seals the edited case again
    reply = calculate(session)
    reply["edits"] = edits
    return reply


_CHOICE_WORDS = {
    "escalate": {"escalate", "escalation", "shikayat", "complaint", "commissioner", "samadhan", "takrar", "शिकायत",
                 "तक्रार", "एस्केलेट"},
    "save": {"save", "sev", "rakh", "rakho", "rakhiye", "rakhna", "bas", "सेव", "रख", "रखो"},
    "send": {"message", "msg", "bhej", "bhejo", "bhejun", "bhejiye", "bhejna", "whatsapp", "send", "मैसेज", "भेजो",
             "भेजूँ", "भेजिए", "पाठवा", "पाठव"},
}


log = logging.getLogger("conversation")
ACTIONS = ("save", "complaint", "message")          # the order /actions runs them in: the save
# comes first so the complaint and the WhatsApp message carry the case ID and the sealed hash; message last so
# it reflects both (it is the one the worker sends).
_ACTION_WORDS = {
    "save": _CHOICE_WORDS["save"] | {"सेव", "सेव्ह", "સેવ", "store", "keep"},
    "message": _CHOICE_WORDS["send"] | {"व्हाट्सऐप", "व्हाट्सएप", "વોટ્સએપ", "મેસેજ", "मेसेज", "मैसेज"},
    "complaint": _CHOICE_WORDS["escalate"] | {"draft", "ड्राफ़्ट", "ड्राफ्ट", "ફરિયાદ", "complain", "fariyad"},
}
_ALL_WORDS = {"teeno", "teenon", "tino", "tinon", "teeno", "sab", "sabhi", "saare", "sare", "all", "everything",
              "three", "teen", "तीन", "ત્રણ",
              "तीनों", "तीनो", "सब", "सभी", "सारे", "तिन्ही", "सगळे", "सगळं", "ત્રણેય", "બધું", "બધા"}
_NOT_WORDS = {"nahi", "nahin", "mat", "no", "not", "don't", "dont", "नहीं", "नही", "मत", "नको", "नाही", "ના", "નહીં"}


_NONE_WORDS = {"none", "nothing", "neither"}
_NONE_PHRASES = ("kuch nahi", "kuch nahin", "कुछ नहीं", "काही नको", "काहीच नको", "काही नाही", "કંઈ નહીં", "કશું નહીં")


def wants_none(text):
    """ "none" / "nothing" / "kuch nahi": the worker wants no action (tick nothing, do not ask again)."""
    low = unicodedata.normalize("NFC", (text or "").lower())
    return bool(set(tokens(text)) & _NONE_WORDS) or any(p in low for p in _NONE_PHRASES)


NONE_LINE = {"hi": ("Theek hai, kuch nahi chuna. Chahein to khud tick kar sakte hain.",
                    "ठीक है, कुछ नहीं चुना। चाहें तो ख़ुद टिक कर सकते हैं।"),
             "en-mix": "All right, nothing ticked. You can tick a box yourself.",
             "mr": "ठीक आहे, काहीही निवडलं नाही. हवं तर स्वतः टिक करा.",
             "gu": "ઠીક છે, કંઈ પસંદ કર્યું નથી. જોઈએ તો જાતે ટિક કરો."}


def none_line(lang="hi"):
    t = NONE_LINE.get(lang, NONE_LINE["hi"])
    return t if isinstance(t, tuple) else (t, t)


def parse_actions(text):
    """Which of the three actions the worker asked for, in ACTIONS order, or [] if none was named.
    "teeno karo" -> all, "message aur save" -> save+message, "message nahi, sirf save" -> save."""
    words = [unicodedata.normalize("NFC", w) for w in tokens(text)]
    if set(words) & _ALL_WORDS and not set(words) & _NOT_WORDS:
        return list(ACTIONS)
    picked = set()
    for i, w in enumerate(words):
        for action, names in _ACTION_WORDS.items():
            if w in names and not set(words[i + 1:i + 3]) & _NOT_WORDS:
                picked.add(action)
    return [a for a in ACTIONS if a in picked]


ACTION_NAMES = {"hi": {"save": ("case save", "केस सेव"), "message": ("WhatsApp message", "व्हाट्सऐप मैसेज"),
                       "complaint": ("shikayat ka draft", "शिकायत का ड्राफ़्ट")},
                "en-mix": {"save": "save", "message": "message", "complaint": "complaint"},
                "mr": {"save": "केस सेव्ह", "message": "व्हॉट्सॲप मेसेज", "complaint": "तक्रारीचा मसुदा"},
                "gu": {"save": "કેસ સેવ", "message": "વોટ્સએપ મેસેજ", "complaint": "ફરિયાદનો મુસદ્દો"}}


def actions_line(picked, lang="hi"):
    """ "Theek hai, chuna: case save, WhatsApp message. Ab Kar dijiye dabaiye." in the session language."""
    names = ACTION_NAMES.get(lang, ACTION_NAMES["hi"])
    if lang == "en-mix":
        t = f"Ticked: {', '.join(names[a] for a in ('message', 'complaint', 'save') if a in picked)}. Press Do it."
        return (t, t)
    if lang == "mr":
        t = f"ठीक आहे, निवडलं: {', '.join(names[a] for a in picked)}. आता करून द्या दाबा."
        return (t, t)
    if lang == "gu":
        t = f"ઠીક છે, પસંદ કર્યું: {', '.join(names[a] for a in picked)}. હવે કરી આપો દબાવો."
        return (t, t)
    return (f"Theek hai, chuna: {', '.join(names[a][0] for a in picked)}. Ab Kar dijiye dabaiye.",
            f"ठीक है, चुना: {', '.join(names[a][1] for a in picked)}। अब कर दीजिए दबाइए।")


def default_message(session):
    """The WhatsApp message the worker can edit before sending (Python's numbers only)."""
    msg = payment_request(session["case"])
    if session.get("case_hash"):
        msg += f"\nCase ID (sha256): {session['case_hash'][:12]}"
    return msg


def parse_choice(text):
    """"message bhejun" -> send, "escalate karo" -> escalate, "sirf save karo" -> save, else None."""
    words = set(tokens(text))
    for choice in ("escalate", "save", "send"):       # escalate/save win over a stray "message"
        if words & _CHOICE_WORDS[choice]:
            return choice
    return None


def choose(session, choice):
    session["choice"] = choice
    if choice == "send":
        msg = payment_request(session["case"])
        if session.get("case_hash"):          # set by the app when the case was sealed
            msg += f"\nCase ID (sha256): {session['case_hash'][:12]}"
        session["case"]["payment_request"] = msg
        _advance_to(session, SHOW_PREVIEW)   # preview first, then the Send button
        return _reply(session, PREVIEW, save=True, choice=choice)
    _advance_to(session, DONE)
    return _reply(session, ESCALATED if choice == "escalate" else SAVED, save=True, choice=choice,
                  escalate=choice == "escalate")


# ---------- optional overtime and deductions (offered in the read-back; never asked separately) ----------

_EXTRA_WORDS = {"overtime", "ot", "ओवरटाइम", "katauti", "katoti", "deduction", "deductions", "jurmana", "fine",
                "कटौती", "जुर्माना", "kapat", "कपात"}
_HOUR_WORDS = {"ghante", "ghanta", "ghanton", "hours", "hour", "hrs", "घंटे", "घंटा", "तास"}
_CUT_WORDS = {"katauti", "katoti", "deduction", "deductions", "jurmana", "fine", "kata", "kaata", "kaat", "kat",
              "कटौती", "जुर्माना", "कपात", "कटे", "काटा"}
_MONEY_WORDS = {"rupaye", "rupay", "rupees", "rs", "₹", "रुपये", "रुपए", "per", "prati", "har"}


def mentions_extras(text):
    return bool(set(tokens(text)) & _EXTRA_WORDS)


def parse_extras(text):
    """{overtime_hours, overtime_rate, deductions} found in the text. "10 ghante overtime, 100 rupaye
    ghanta, 200 katauti" -> {10, 100, 200}. Reading numbers only; Python does the maths later."""
    out = {}
    for value, before, after in amount_groups(text):
        nxt = [w for w in after[:3]]
        if nxt and nxt[0] in _HOUR_WORDS:
            out.setdefault("overtime_hours", value)
        elif nxt and nxt[0] in _MONEY_WORDS and set(nxt[1:3]) & _HOUR_WORDS:
            out.setdefault("overtime_rate", value)
        elif set(nxt[:2]) & _CUT_WORDS or (before and before[-1] in _CUT_WORDS):
            out.setdefault("deductions", value)
        elif before and set(before[-2:]) & _HOUR_WORDS and "overtime_hours" in out:
            out.setdefault("overtime_rate", value)        # "10 ghante, ghante ka 100"
    return out


def extras_step(session, text, first=False):
    """Collect the optional extras, then read everything back again (the read-back stays mandatory)."""
    if first:
        _advance_to(session, ASK_EXTRAS)
    found = parse_extras(text)
    x = session.setdefault("extras", {})
    x.update({k: v for k, v in found.items() if 0 <= v <= 100_000})
    if "overtime_hours" in found and observe.is_weekly(text):
        x["ot_per_week"] = found["overtime_hours"]      # "3 ghante har hafte": per week, times the weeks
        weekly_overtime(session)
    if not found and (says_none(text) or parse_yes_no(text) is False):
        session["extras"] = {}
        return _reply(session, _ask(session, CONFIRM), extras={})
    complete = ("overtime_hours" in x) == ("overtime_rate" in x) and (x.get("overtime_hours") or x.get("deductions"))
    if complete:
        x.setdefault("overtime_hours", 0)
        x.setdefault("overtime_rate", 0)
        x.setdefault("deductions", 0)
        return _reply(session, _ask(session, CONFIRM), extras=dict(x))
    session["failures"] += 1
    if session["failures"] >= 3:                       # give up on the extras, keep the four-number case
        session["extras"] = {}
        session["unresolved"] = sorted(set(session["unresolved"]) | {"extras"})
        return _reply(session, _join(ASSIST_NUMBER, _ask(session, CONFIRM)), extras={})
    if "overtime_hours" in x and "overtime_rate" not in x:
        q = ("Overtime ke ek ghante ka kitna milna tha?", "ओवरटाइम के एक घंटे का कितना मिलना था?")
    else:
        q = EXTRAS_Q if first or session["failures"] == 1 else EXTRAS_SIMPLER
    return _reply(session, q, reasked=not first, extras=dict(x))


# ---------- follow-up on a case sent more than a day ago ----------

# Fix 8: the 24-hour follow-up, triggered now for the demo ("Simulate 24h Follow-Up"), and the escalation
# when the contractor still does not pay. Each line in the session language.
FOLLOWUP_DEMO = {
    "en-mix": {"q": "24 hours have passed — what did the contractor say?",
               "refused": "Noted: still not paid. Here is the complaint draft with your case hash. You can also call "
                          "India Labourline 1800-833-9020 (toll-free) for help."},
    "hi-roman": {"q": "24 ghante beet gaye — thekedar ne kya kaha?",
                 "refused": "Note kar liya: abhi bhi paisa nahi mila. Yeh raha shikayat ka draft, case hash ke saath. "
                            "India Labourline 1800-833-9020 (toll-free) par bhi madad le sakte hain."},
    "hi": {"q": "24 घंटे बीत गए — ठेकेदार ने क्या कहा?",
           "refused": "नोट कर लिया: अभी भी पैसा नहीं मिला। यह रहा शिकायत का मसौदा, केस हैश के साथ। "
                      "इंडिया लेबरलाइन 1800-833-9020 (टोल-फ़्री) पर भी मदद ले सकते हैं।"},
    "mr": {"q": "24 तास झाले — ठेकेदार काय म्हणाला?",
           "refused": "नोंद केली: अजून पैसे मिळाले नाहीत. हा तक्रारीचा मसुदा, केस हॅशसह. "
                      "इंडिया लेबरलाइन 1800-833-9020 (टोल-फ्री) वरही मदत घेऊ शकता."},
    "gu": {"q": "24 કલાક થઈ ગયા — ઠેકેદારે શું કહ્યું?",
           "refused": "નોંધ કરી: હજી પૈસા મળ્યા નથી. આ રહ્યો ફરિયાદનો મુસદ્દો, કેસ હેશ સાથે. "
                      "ઇન્ડિયા લેબરલાઇન 1800-833-9020 (ટોલ-ફ્રી) પર પણ મદદ લઈ શકો છો."},
}
_REFUSED = re.compile(r"refus|won'?t pay|will not pay|didn'?t pay|did not pay|not pay|no money|denied|"
                      r"mana kar|manaa kar|nahi dega|nahin dega|nahi diya|nahin diya|nahi denge|paise nahi|"
                      r"मना कर|नहीं देगा|नहीं दिया|नहीं देंगे|इनकार|नाही देणार|नाही दिले|नकार|નહીં આપે|નથી આપ્યા|ના પાડી", re.I)


def _demo_line(session, key):
    lang = session.get("language", "hi")
    if lang == "hi":
        return FOLLOWUP_DEMO["hi-roman"][key], FOLLOWUP_DEMO["hi"][key]
    text = FOLLOWUP_DEMO.get(lang, FOLLOWUP_DEMO["en-mix"])[key]
    return text, text


def followup_opening(session, prior, demo=False):
    """Open with a question about the earlier case instead of the greeting. demo: the 24-hour follow-up,
    triggered now from the result screen or /case/<ref> ("Simulate 24h Follow-Up (Demo)")."""
    session["state"] = FOLLOWUP
    session["followup_of"] = prior["session_id"]
    session["node_path"] = [FOLLOWUP]
    session["followup_demo"] = bool(demo)
    return _reply(session, _demo_line(session, "q") if demo else FOLLOWUP_Q, followup_case=prior["session_id"])


def followup_reply(session, text):
    when = audit.commitment_from(text)
    if not when and _REFUSED.search(text or ""):
        # still unpaid: log it and give the escalation draft now, with the helpline and the case hash
        import database
        import drafts
        row = database.get_case(session.get("followup_of") or "")
        draft = drafts.complaint(audit.case_from_row(row), session.get("language", "hi"), row.get("case_hash"),
                                 saved=True) if row else None
        session["state"] = START
        return _reply(session, _demo_line(session, "refused"), followup={"at": _now(), "text": text, "unpaid": True},
                      followup_draft=draft)
    ack = ("Note kar liya. ", "नोट कर लिया। ")
    if when:
        d = datetime.fromisoformat(when)
        months = ("January February March April May June July August September October November December").split()
        hi_months = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
        ack = _join(ack, (f"Unhone {d.day} {months[d.month - 1]} tak dene ko kaha hai. Card par yaad dila dunga. ",
                          f"उन्होंने {d.day} {hi_months[d.month - 1]} तक देने को कहा है। कार्ड पर याद दिला दूँगा। "))
    ack = _join(ack, ("Na de to Escalate button se shikayat ka draft bana sakte hain. "
                      "Naya hisaab karna ho to bataiye, kya pareshani hai?",
                      "न दे तो एस्केलेट बटन से शिकायत का ड्राफ़्ट बना सकते हैं। नया हिसाब करना हो तो बताइए, क्या परेशानी है?"))
    session["state"] = START
    return _reply(session, ack, followup={"at": _now(), "text": text}, commitment_date=when)


# ---------- privacy: "mera case delete karo" (any time, after a spoken yes) ----------

_DELETE_WORDS = {"delete", "hatao", "hata", "mitao", "mita", "remove", "erase", "डिलीट", "हटाओ", "मिटाओ"}


def wants_delete(text):
    words = set(tokens(text))
    return bool(words & _DELETE_WORDS) and bool(words & {"case", "kes", "data", "hisaab", "record", "केस", "हिसाब"})


def promise_step(session, text, has_case):
    """"manager kal dega": the promised date is kept and a calendar button is offered as soon as there is a case.
    "mujhe yaad dilana" on a saved case: the same button, a week from today. None when neither was said."""
    import reminders
    lang, state = session.get("language", "hi"), session["state"]
    if state in (FOLLOWUP, CONFIRM_DELETE):
        return None                                     # the follow-up reads its own promise (followup_reply)
    if reminders.wants_reminder(text):
        day = reminders.today() + timedelta(days=reminders.REMIND_DAYS)
        record_turn(session, text, state, action="reminder")
        if has_case:
            session["reminder_date"] = day.isoformat()
            return _reply(session, reminders.line("remind", lang, day), action="reminder")
        if session.get("case"):
            return _reply(session, reminders.line("save_first", lang), action="reminder", actions_checked=["save"])
        session["reminder_date"] = day.isoformat()      # offered with the result
        return _reply(session, with_pending_question(session, reminders.line("remind", lang, day)), action="reminder")
    day = reminders.promised(text)
    if not day:
        return None
    session["reminder_date"] = session["promise_date"] = day.isoformat()
    if session.get("case"):
        record_turn(session, text, state, action="promise")
        return _reply(session, reminders.line("promise", lang, day), action="promise", commitment=day.isoformat())
    if parse_amounts(text) or any(o["type"] != "context" for o in observe.extract(text)):
        return None                                     # it also tells a number: the normal turn reads that
    record_turn(session, text, state, action="promise")
    return _reply(session, with_pending_question(session, reminders.line("early", lang, day)), action="promise")


def handle_command(session, text, has_case):
    """Commands that work in any state. Returns a reply, or None for a normal turn.
    `has_case`: a saved case exists for this session (or the earlier one being followed up)."""
    if session["state"] == CONFIRM_DELETE:
        record_turn(session, text, CONFIRM_DELETE)
        back = session.pop("before_delete", START)
        if parse_yes_no(text) is True:
            session["state"] = DONE
            session["case"] = None
            return _reply(session, DELETED, delete=True)
        session["state"] = back
        q = STATES[back]["question_hi"] if back in STATES and "question_hi" in STATES[back] else ("", "")
        return _reply(session, _join(NOT_DELETED, q) if q[0] else NOT_DELETED)
    if wants_delete(text):
        record_turn(session, text, session["state"])
        if not has_case:
            q = STATES[session["state"]].get("question_hi") if session["state"] in STATES else None
            return _reply(session, _join(NO_CASE, q) if q else NO_CASE)
        session["before_delete"] = session["state"]
        session["state"] = CONFIRM_DELETE
        return _reply(session, DELETE_ASK)
    return promise_step(session, text, has_case)


def mark_sent(session):
    """The worker tapped "Send to contractor" (SHOW_PREVIEW → DONE)."""
    if session["state"] != SHOW_PREVIEW:
        return None
    _advance_to(session, DONE)
    return _reply(session, SENT)


# Words that say which fact an amount belongs to: "6 din", "700 roz", "500 advance", "3000 mile".
_TAGS = {
    "days": {"din", "dino", "dinon", "day", "days", "दिन", "दिनों", "divas", "दिवस", "દિવસ"},
    "rate": {"roz", "roj", "rozana", "daily", "rate", "dihadi", "dihaadi", "mazdoori", "per", "रोज़", "रोज",
             "रोजाना", "रोज़ाना", "दिहाड़ी", "मज़दूरी", "मजदूरी", "मजुरी", "majuri", "रोजची", "રોજ", "રોજની",
             "મજૂરી"},
    "advance": {"advance", "advanced", "peshgi", "एडवांस", "पेशगी", "ॲडव्हान्स", "अ‍ॅडव्हान्स", "अॅडव्हान्स", "ऍडव्हान्स",
                "एडव्हान्स", "उचल", "એડવાન્સ", "ઉપાડ"},
    "payments": {"mile", "mila", "mili", "milaa", "paid", "received", "diye", "diya", "payment", "मिले", "मिला",
                 "मिली", "दिए", "दिया", "milale", "मिळाले", "मिळाला", "મળ્યા", "મળ્યો", "મળ્યું"},
}
_TAGS = {f: {unicodedata.normalize("NFC", w) for w in ws} for f, ws in _TAGS.items()}


def _tag(before, after):
    """Which fact an amount belongs to, from the nearest words after it, then before it."""
    for w in tuple(after) + tuple(before):
        for field, words in _TAGS.items():
            if w in words:
                return field
    return None


def tagged_facts(text):
    """{field: value} for amounts clearly tied to a fact word. Two different values for the same
    fact cancel out (unclear), and Python never adds them here."""
    found = {}
    obs = observe.extract(text)
    not_mine = {o.get("value") for o in obs
                if o["type"] in ("overtime_hours", "overtime_days") or o.get("per") == "hour"}
    for value, before, after in amount_groups(text):
        if value in not_mine:
            continue                      # Phase 67: overtime hours/days or a rate per hour
        if after and after[0] in _PERIOD_KEYS:
            continue                      # "teen saal", "do hafte": a duration, not days or money
        field = _tag(before, after)
        if field:
            found.setdefault(field, set()).add(value)
    out = {f: vals.pop() for f, vals in found.items() if len(vals) == 1}
    if out:
        # a bundled line ("…, advance 1000, kuch nahi mila" / "…took 1000 advance and got 2000"): the payment and
        # the advance that observe.py reads without doubt are kept too, so the last clause is never asked again
        for kind, field in (("payment", "payments"), ("advance", "advance")):
            seen = [o for o in obs if o["type"] == kind and not o.get("ambiguous")]
            if field not in out and len(seen) == 1 and isinstance(seen[0].get("value"), (int, float)):
                out[field] = round(seen[0]["value"])
    return out


def _merge_tagged(session, text, skip=None):
    stored = {}
    for field, value in tagged_facts(text).items():
        lo, hi = LIMITS[field]
        if skip and value == session["facts"].get(skip):
            continue                      # "advance 1000 mila tha": one amount, already the advance
        if field != skip and field not in session["facts"] and lo <= value <= hi:
            session["facts"][field] = stored[field] = value
    return stored


# Things a worker says outside the four numbers. The rules path responds to them like a person
# would (the LLM policy does this far better when a key is set), and keeps a note.
_W = lambda *ws: {unicodedata.normalize("NFC", w) for w in ws}  # noqa: E731
CONTEXT_RULES = (
    # keys, note kept for the hisaab, ack said before the usual question, and for the days question
    # only: a clarifying question asked INSTEAD of storing the number ("4 din hospital" is not 4
    # days of work; "3 saal" / "ek hafta" is not a day count).
    {"keys": _W("hospital", "aspatal", "aspataal", "bimar", "beemar", "bimaar", "bukhar", "sick", "ill", "chot",
                "injury", "injured", "अस्पताल", "बीमार", "बुखार", "चोट"),
     "note": "Was ill / in hospital for some days",
     "ack": ("Yeh sunkar dukh hua. Sirf jin dino kaam kiya, wahi ginenge. ",
             "यह सुनकर दुख हुआ। सिर्फ़ जिन दिनों काम किया, वही गिनेंगे। "),
     "days": ("Yeh sunkar dukh hua, ab aap theek rahiye. Hospital ya bimaari ke din chhod kar, kitne din kaam kiya?",
              "यह सुनकर दुख हुआ, अब आप ठीक रहिए। अस्पताल या बीमारी के दिन छोड़ कर, कितने दिन काम किया?")},
    {"keys": _W("loan", "udhaar", "udhar", "karz", "karza", "qarz", "karj", "borrowed", "उधार", "कर्ज़", "कर्ज", "लोन"),
     "note": "Took a loan",
     "ack": ("Samajh gaya. Jo loan aapki mazdoori se kaata gaya, use advance mein ginenge. ",
             "समझ गया। जो लोन आपकी मज़दूरी से काटा गया, उसे एडवांस में गिनेंगे। ")},
    {"keys": _W("saal", "year", "years", "baras", "साल", "बरस"),
     "note": "Has worked there for years",
     # Fix 9: said inside a bundled first message with the days named: acknowledged, never counted as days
     "ack": ("Itne saal se saath hain, samajh sakta hoon. Jis time ka paisa baaki hai, wahi ginenge. ",
             "इतने साल से साथ हैं, समझ सकता हूँ। जिस समय का पैसा बाकी है, वही गिनेंगे। "),
     "days": ("Lamba saath hai. Jis time ka paisa baaki hai, jaise pichhla hafta ya mahina, usme kitne din kaam kiya?",
              "लंबा साथ है। जिस टाइम का पैसा बाकी है, जैसे पिछला हफ़्ता या महीना, उसमें कितने दिन काम किया?")},
    {"keys": _W("mahina", "mahine", "mahino", "month", "months", "महीना", "महीने"),
     "days": ("Theek hai. Us mahine mein asal mein kitne din kaam kiya? Chhutti ke din chhod kar boliye.",
              "ठीक है। उस महीने में असल में कितने दिन काम किया? छुट्टी के दिन छोड़ कर बोलिए।")},
    {"keys": _W("hafta", "hafte", "hafton", "week", "weeks", "हफ़्ता", "हफ्ता", "हफ़्ते", "हफ्ते"),
     "days": ("Hafte mein kitne din kaam kiya, chhe ya saat? Ya jitne din gaye, utne boliye.",
              "हफ़्ते में कितने दिन काम किया, छह या सात? या जितने दिन गए, उतने बोलिए।")},
)
_PERIOD_KEYS = {"saal", "year", "years", "baras", "साल", "बरस", "mahina", "mahine", "mahino", "month", "months",
                "महीना", "महीने", "hafta", "hafte", "hafton", "week", "weeks", "हफ़्ता", "हफ्ता", "हफ़्ते", "हफ्ते"}


def rules_context(field, text):
    """{note, block, line} when the worker said something outside the plain number, else None."""
    words = set(tokens(text))
    for rule in CONTEXT_RULES:
        if not words & rule["keys"]:
            continue
        period = bool(rule["keys"] & _PERIOD_KEYS)
        if field == "days" and "days" in rule:
            work_named = words & {"kaam", "work", "worked", "काम"}
            if words & _TAGS["days"] and (period or ("ack" in rule and work_named)):
                if "ack" in rule:            # "hospital tha, 5 din kaam kiya": the days are named
                    return {"note": rule.get("note"), "block": False, "line": rule["ack"]}
                continue                     # "hafte mein 6 din": the days are named, fine
            return {"note": rule.get("note"), "block": True, "line": rule["days"]}
        if "ack" in rule:
            return {"note": rule.get("note"), "block": False, "line": rule["ack"]}
        if rule.get("note"):
            return {"note": rule["note"], "block": False, "line": None}
    return None


def rules_notes(text):
    """Every context note the rules recognise in the text."""
    words = set(tokens(text))
    return [r["note"] for r in CONTEXT_RULES if r.get("note") and words & r["keys"]]


def local_extract(field, question, text):
    """Rule-based reader for Wispr Flow text. Needs no API key. Handles digits ("700", "₹3,000"),
    Roman Hinglish ("saat sau", "teen hazaar") and Devanagari ("छह दिन"). When an answer holds
    several amounts, the one tagged for this question wins ("6 din, 700 roz" -> days 6)."""
    if field in ("confirm", "send"):
        value = parse_yes_no(text)
        return {"field": field, "value": value, "confidence": "high" if value is not None else "low"}
    groups = amount_groups(text)
    if field in ("days", "rate", "advance", "payments"):
        # Phase 67: hours of overtime, an hourly rate and overtime days are never days, a daily rate,
        # an advance or a payment ("overtime 3 ghante" at the advance question is not ₹3)
        not_mine = {o.get("value") for o in observe.extract(text)
                    if o["type"] in ("overtime_hours", "overtime_days") or o.get("per") == "hour"}
        groups = [g for g in groups if g[0] not in not_mine]
    amounts = [g[0] for g in groups]
    if field in ("advance", "payments") and not amounts and says_none(text):
        return {"field": field, "value": 0, "confidence": "high"}
    if len(amounts) == 1:
        return {"field": field, "value": amounts[0], "confidence": "high"}
    tags = [_tag(b, a) for _, b, a in groups]
    other_fact = any(t not in (None, field) for t in tags)
    if len(amounts) > 1 and field in ("advance", "payments") and not other_fact:
        # "do hazaar aur ek hazaar (mile)": several payments; Python adds the parts
        return {"field": field, "value": None, "parts": amounts, "confidence": "high"}
    mine = {v for (v, _, _), t in zip(groups, tags) if t == field}
    if len(mine) == 1:
        return {"field": field, "value": mine.pop(), "confidence": "high"}
    return {"field": field, "value": None, "confidence": "low"}


# ======================================================================================
# Phase 16: observations + derivation. The worker says what they remember ("kuch 5-6 mahine",
# "har hafte ke paanch din"); Python derives the number (derive.py) and the agent asks the worker
# to confirm it. The agent never asks for a number Python can compute from what was said.
#
#   worker text -> extract (LLM observations or observe.py) -> DERIVE -> validate (contradiction,
#   rephrase guard, context acknowledgement) -> reply
# ======================================================================================

COLLECT = (START, ASK_DAYS, ASK_RATE, ASK_ADVANCE, ASK_PAYMENTS)
SLOT_OF = {ASK_DAYS: "days", ASK_RATE: "rate", ASK_ADVANCE: "advance", ASK_PAYMENTS: "payments"}
FACT_TYPES = ("period", "frequency", "explicit_days", "rate", "trips", "advance", "payment", "deduction", "bonus",
              "month_name", "agreed_days", "date_range", "weekdays")
DERIVE_TYPES = ("period", "frequency", "trips", "deduction", "bonus", "month_name", "agreed_days", "date_range",
                "weekdays")
DATE_TYPES = ("date_range", "weekdays", "month_name", "frequency", "explicit_days")

# One line, before the next question, whenever the worker said something outside the numbers.
ACKS = {
    "health": ("Yeh sunkar dukh hua, samajh sakta hoon. ", "यह सुनकर दुख हुआ, समझ सकता हूँ। "),
    "health_hospital": ("Hospital mein the, samajh sakta hoon. ", "हॉस्पिटल में थे, समझ सकता हूँ। "),
    "threat": ("Dara mat, hum sirf hisaab nikal rahe hain. ", "डरिए मत, हम सिर्फ़ हिसाब निकाल रहे हैं। "),
    "question_identity": ("Main PagarSaathi, aapki pagar ka hisaab karne ke liye. ",
                          "मैं पगार साथी, आपकी पगार का हिसाब करने के लिए। "),
    "question_cost": ("Yeh bilkul free hai, koi paisa nahi lagta. ", "यह बिल्कुल फ़्री है, कोई पैसा नहीं लगता। "),
    "question_privacy": ("Aapka hisaab sirf aapke case mein rehta hai; 'mera case delete karo' bolkar mita sakte hain. ",
                         "आपका हिसाब सिर्फ़ आपके केस में रहता है; 'मेरा केस डिलीट करो' बोलकर मिटा सकते हैं। "),
    "emotion": ("Tension mat lijiye, ek ek karke dekhte hain. ", "टेंशन मत लीजिए, एक एक करके देखते हैं। "),
    "legal_court": ("Pehle pakka hisaab banate hain; usi se shikayat ka draft banega. ",
                    "पहले पक्का हिसाब बनाते हैं; उसी से शिकायत का ड्राफ़्ट बनेगा। "),
    "legal_proof": ("Hisaab ek Case ID ke saath save hoga, wahi aapka record hai. ",
                    "हिसाब एक केस आईडी के साथ सेव होगा, वही आपका रिकॉर्ड है। "),
    "legal_refusal": ("Thekedar mana kare to card se shikayat ka draft bana sakte hain. ",
                      "ठेकेदार मना करे तो कार्ड से शिकायत का ड्राफ़्ट बना सकते हैं। "),
    "legal_when": ("Paisa kab milega yeh thekedar par hai; hum hisaab aur message taiyaar karte hain. ",
                   "पैसा कब मिलेगा यह ठेकेदार पर है; हम हिसाब और मैसेज तैयार करते हैं। "),
    "wage_raise": ("Pagar badhwane se pehle, jo baaki hai uska hisaab pakka karte hain. ",
                   "पगार बढ़वाने से पहले, जो बाकी है उसका हिसाब पक्का करते हैं। "),
    "fear": ("Darne ki koi baat nahi, hum sirf hisaab nikal rahe hain. ",
             "डरने की कोई बात नहीं, हम सिर्फ़ हिसाब निकाल रहे हैं। "),
    "question_govt": ("Yeh sarkari app nahi hai; main PagarSaathi, aapki pagar ka hisaab karne ke liye. ",
                      "यह सरकारी ऐप नहीं है; मैं पगार साथी, आपकी पगार का हिसाब करने के लिए। "),
    "absconded": ("Thekedar gayab ho to bhi pakka hisaab aur shikayat ka draft kaam aayega. ",
                  "ठेकेदार ग़ायब हो तो भी पक्का हिसाब और शिकायत का ड्राफ़्ट काम आएगा। "),
    "private_loan": ("Woh alag udhaar hai, use mazdoori mein nahi ginenge. ",
                     "वह अलग उधार है, उसे मज़दूरी में नहीं गिनेंगे। "),
    "market_rate": ("Market rate nahi, jo aapke saath tay hua tha wahi ginenge. ",
                    "मार्केट रेट नहीं, जो आपके साथ तय हुआ था वही गिनेंगे। "),
}
# A reply counts as acknowledging when it holds one of these (Python's lines and the rules' lines).
CONTEXT_NOTES = {"private_loan": "Private loan, not cut from wages", "fear": "Is afraid",
                 "absconded": "Contractor has gone missing", "threat": "Was threatened", "legal_court": "Talked of going to court",
                 "legal_refusal": "Worried the contractor will refuse", "wage_raise": "Asked for a raise",
                 "market_rate": "Asked about the market rate", "emotion": "Is stressed"}
ACK_MARKERS = ("darne ki koi baat", "sarkari app nahi", "draft kaam aayega", "alag udhaar", "samajh sakta", "dukh hua", "dara mat", "main pagarsaathi", "tension mat", "free hai",
               "case mein rehta", "case id ke saath", "shikayat ka draft", "thekedar par hai", "pagar badhwane",
               "tay hua tha wahi", "lamba saath", "samajh gaya", "theek rahiye", "chinta mat", "ghabraiye mat")


def _ack_for(o):
    cat = o.get("category", "")
    if cat == "health" and str(o.get("text", "")).lower() in ("hospital", "aspatal", "aspataal", "अस्पताल"):
        return ACKS["health_hospital"]
    return ACKS.get(cat)


def _heard_numbers(text):
    """Every number the worker said, including both ends of "5-6" and fractions ("aadha")."""
    t = (text or "").lower()
    heard = set(parse_amounts(text))
    for lo, hi, _, _ in observe._ranges(observe._norm(text)):
        heard |= {lo, hi}
    for w, v in (("aadha", 0.5), ("adha", 0.5), ("dedh", 1.5), ("dhai", 2.5), ("sava", 1.25), ("paune", 0.75),
                 ("alternate", 3.5), ("chhod", 3.5)):
        if w in t:
            heard.add(v)
    return heard


def _valid_llm_observations(raw, text, rules_obs):
    """The LLM's observations, kept only if every number in them was actually said (or the rules
    read the same thing). The LLM tags; it never invents or converts."""
    heard = _heard_numbers(text)
    ok = []
    for o in raw or []:
        if not isinstance(o, dict) or o.get("type") not in FACT_TYPES + ("context",):
            continue
        if o["type"] == "context":
            ok.append(o)
            continue
        nums = []
        if o["type"] == "frequency":
            nums = [o.get("days_per_week")]
        elif o["type"] == "trips":
            nums = [o.get("per_day")]
        else:
            rng = o.get("range")
            nums = list(rng) if isinstance(rng, list) and len(rng) == 2 else [o.get("value")]
            if isinstance(o.get("value"), str) and "-" in o["value"] and not rng:
                nums = [float(x) for x in o["value"].split("-", 1) if x.strip().replace(".", "", 1).isdigit()]
        try:
            nums = [float(n) for n in nums]
        except (TypeError, ValueError):
            continue
        same_as_rules = any(r["type"] == o["type"] and all(r.get(k) == o.get(k) for k in ("value", "days_per_week",
                                                                                            "per_day"))
                            for r in rules_obs)
        if all(n in heard or (n == 0 and says_nothing(text)) for n in nums) or same_as_rules:
            ok.append(o)
    return ok


def _latest(observations, kind):
    found = [o for o in observations if o.get("type") == kind]
    return found[-1] if found else None


def _confirm_line(slot, entry, observations):
    """"5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?" Numbers as digits, so the
    worker sees exactly what Python computed; the assumption is always said."""
    v = entry["value"]
    if slot == "days":
        period, freq = _latest(observations, "period"), _latest(observations, "frequency")
        p = derive.describe(period) if period else ("", "")
        if freq and period and period.get("unit") != "day":
            f = derive.describe(freq)
            return (f"{p[0]}, {f[0]} — matlab kareeb {v} din. Sahi hai?",
                    f"{p[1]}, {f[1]} — मतलब क़रीब {v} दिन। सही है?")
        if period and period.get("unit") == "month":
            return (f"{p[0]}, mahine ke {derive.WORK_DAYS_PER_MONTH} kaam ke din — matlab kareeb {v} din. "
                    f"Sahi hai, ya hafte mein kam din jaate the?",
                    f"{p[1]}, महीने के {derive.WORK_DAYS_PER_MONTH} काम के दिन — मतलब क़रीब {v} दिन। "
                    f"सही है, या हफ़्ते में कम दिन जाते थे?")
        if period and period.get("unit") == "week":
            return (f"{p[0]}, hafte ke {derive.DEFAULT_DAYS_PER_WEEK} din — matlab {v} din. "
                    f"Sahi hai, ya hafte mein kam din the?",
                    f"{p[1]}, हफ़्ते के {derive.DEFAULT_DAYS_PER_WEEK} दिन — मतलब {v} दिन। सही है, या हफ़्ते में कम दिन थे?")
        if period:                                 # "6-7 din"
            return (f"{p[0]} bole: {v} din likhun?", f"{p[1]} बोले: {v} दिन लिखूँ?")
    if slot == "rate":
        r = _latest([o for o in observations if o.get("per") != "hour"], "rate")
        said = derive.describe(r) if r else ("", "")
        if r and r.get("per") == "month":
            return (f"{said[0]} — matlab roz ke kareeb {v} rupaye ({derive.WORK_DAYS_PER_MONTH} kaam ke din). Sahi hai?",
                    f"{said[1]} — मतलब रोज़ के क़रीब {v} रुपये ({derive.WORK_DAYS_PER_MONTH} काम के दिन)। सही है?")
        if r and r.get("per") == "week":
            return (f"{said[0]} — matlab roz ke kareeb {v} rupaye ({derive.DEFAULT_DAYS_PER_WEEK} din ka hafta). Sahi hai?",
                    f"{said[1]} — मतलब रोज़ के क़रीब {v} रुपये ({derive.DEFAULT_DAYS_PER_WEEK} दिन का हफ़्ता)। सही है?")
        if r and r.get("per") == "trip":
            t = _latest(observations, "trips")
            n = derive._fmt(t["per_day"]) if t else "?"
            return (f"{said[0]}, din mein {n} trip — matlab roz ke {v} rupaye. Sahi hai?",
                    f"{said[1]}, दिन में {n} ट्रिप — मतलब रोज़ के {v} रुपये। सही है?")
    return (f"Kareeb {v}. Sahi hai?", f"क़रीब {v}। सही है?")


def _derived_slots(session):
    return {s: e for s, e in session["derivation"].items() if s in ("days", "rate")}


WAGE_KINDS = ("regular_days", "daily_rate", "weekly_rate", "monthly_rate", "period_months", "period_weeks",
              "days_per_week")


def current_plan(session):
    """The wage plan that matches the stored facts (days = count, rate = amount): the session's, the agent
    memory's, or the one from the worker's own words. A turn the agent did not finish is answered by the
    rules, which may adopt a plan the session never stored; the read-back still says it the worker's way."""
    f = session.get("facts") or {}
    cands = [session.get("wage_plan")]
    if session.get("ledger"):
        cands.append(derive.derive_ledger(session["ledger"]).get("wage_plan"))
    cands.append(derive.derive(session.get("observations") or [])["canonical"].get("wage_plan"))
    for p in cands:
        if p and (f.get("days"), f.get("rate")) == (p["count"], p["amount"]):
            session["wage_plan"] = p
            return p
    return None


def _ledger_has_wage(session):
    """True when the agent's memory holds a wage or day fact; only then does its plan replace the rules' one
    (an agent that stored just the advance and payment leaves the wage to what the worker's words gave)."""
    return any(e.get("kind") in WAGE_KINDS and e.get("status", "active") in ("active", "confirmed")
               for e in session.get("ledger") or [])


def _refresh(session):
    out = derive.derive(session["observations"])
    session["canonical"], session["derivation"], session["ambiguity"] = out["canonical"], out["derivation"], out["ambiguity"]
    if not _ledger_has_wage(session):      # the agent's memory decides the plan when it holds the wage (agent.sync)
        session["wage_plan"] = out["canonical"].get("wage_plan")
    x = session.setdefault("extras", {})
    for k in ("deductions", "bonus"):
        if k in out["canonical"]:
            x[k] = out["canonical"][k]
    # Phase 67: overtime hours × an hourly rate, kept apart from days × the daily rate
    # the agent's memory counts too: a rate it stored and hours the rules path read are one overtime
    led = [e for e in session.get("ledger", []) if e.get("entity", "worker") == "worker"
           and e.get("status", "active") in ("active", "confirmed")]
    hours = [o for o in session["observations"] if o.get("type") == "overtime_hours"] + \
        [e for e in led if e["kind"] == "overtime_hours"]
    hourly = [o for o in session["observations"] if o.get("type") == "rate" and o.get("per") == "hour"
              and isinstance(o.get("value"), (int, float))] + [e for e in led if e["kind"] == "overtime_rate_per_hour"]
    if hours and hourly:
        x["overtime_hours"], x["overtime_rate"] = round(hours[-1]["value"]), round(hourly[-1]["value"])
        h = hours[-1]
        if h.get("per") == "week" or observe.is_weekly(h.get("quote")):
            x["ot_per_week"] = round(h["value"])
        else:
            x.pop("ot_per_week", None)
            x.pop("ot_weeks", None)
        weekly_overtime(session)
    return out


def _month_scope(session):
    """(months, month number) when the dispute is a month (a monthly plan or a period in months), else None."""
    plan = current_plan(session) if session.get("facts") else session.get("wage_plan")
    named = next((o["month"] for o in reversed(session.get("observations") or []) if o.get("type") == "month_name"),
                 None) or next((e["value"] for e in reversed(session.get("ledger") or [])
                                if e.get("kind") == "dispute_month" and e.get("status", "active") != "superseded"), None)
    if plan and plan.get("unit") == "month":
        return plan["months"], plan.get("month") or named      # months, never the days worked in one
    period = next((o for o in reversed(session.get("observations") or []) if o.get("type") == "period"), None)
    if period and period.get("unit") == "month" and isinstance(period.get("value"), (int, float)):
        return int(period["value"]), named
    if any(e.get("kind") == "period_months" for e in session.get("ledger") or []):
        return 1, named
    return None


def weekly_overtime(session):
    """3b: overtime said per week ("3 ghante har hafte") in a month dispute is per week × weeks in that month
    (a named month from the calendar: February 2026 is 4.0; the weeks the worker said; with neither, the fallback
    4.3, said aloud): 3 a week in February is 12 hours, not 3. Said aloud in the read-back."""
    x = session.get("extras") or {}
    pw = x.get("ot_per_week")
    if pw is None:
        return
    x.pop("ot_weeks_assumed", None)
    if x.get("ot_weeks_said"):                       # "4 hafte": the worker's own weeks, multiplied exactly
        x["overtime_hours"], x["ot_weeks"] = round(pw * x["ot_weeks_said"]), x["ot_weeks_said"]
        return
    scope = _month_scope(session)
    if not scope:
        x["overtime_hours"] = pw
        x.pop("ot_weeks", None)
        return
    year = next((o.get("year") for o in reversed(session.get("observations") or [])
                 if o.get("type") == "month_name" and o.get("month") == scope[1]), None)
    rng = _latest(session.get("observations") or [], "date_range") or \
        next((o for o in reversed((session.get("dates") or {}).get("obs") or []) if o.get("type") == "date_range"), None)
    dates = (rng["start"], rng["end"]) if rng else None     # the worker's dates: their weeks, never 4.3
    x["overtime_hours"], x["ot_weeks"] = derive.monthly_overtime_hours(pw, scope[1], scope[0], year, dates)
    if not scope[1] and not dates:
        x["ot_weeks_assumed"] = True


OVERWRITE_GUARDED = (("extras", "overtime_hours"), ("extras", "overtime_rate"), ("facts", "rate"),
                     ("emergency", "amount"))
_CORRECTION_WORDS = re.compile(r"\b(?:nahi|nahin|nai|no|not|wrong|galat|incorrect)\b|नहीं|गलत|ग़लत|नाही|चुकीचं|चुकीचे|"
                               r"નહીં|નથી|ખોટું", re.I)


def guard_overwrite(session, before, text):
    """3b: a rules turn (often a fallback after the LLM) never wipes a known overtime or wage number back to
    nothing or a default 1, unless the worker said it was wrong. Returns the restored keys."""
    if _CORRECTION_WORDS.search(text or ""):
        return []
    restored = []
    for (where, key), old in zip(OVERWRITE_GUARDED, before):
        box = session.get(where)
        if box is None:
            continue
        if old not in (None, 0, 1) and box.get(key) in (None, 1):
            if (where, key) == ("facts", "rate") and any(
                    o.get("type") == "rate" and o.get("per") in ("week", "month", "job") and o.get("value") == old
                    for o in session.get("observations") or []):
                continue      # a weekly or monthly wage held as a plan's amount, dropped because the plan no longer
                #               holds: never restored as a daily rate (fuzz I12: ₹5,000 a week became ₹5,000 a day)
            box[key] = old
            restored.append(key)
    if restored:
        session.setdefault("guards", []).append("fallback_overwrite_blocked")
        log.warning("fallback_overwrite_blocked: %s restored", restored)
    return restored


def overwrite_snapshot(session):
    return [(session.get(where) or {}).get(key) for where, key in OVERWRITE_GUARDED]


def _sync_observations(session):
    """Numbers the core stored straight into facts (the plain "6 din" path) are observations too,
    so derive.py and the frame never disagree with what will be calculated."""
    obs = session["observations"]
    canon = derive.derive(obs)["canonical"]
    f = session["facts"]
    if "days" in f and canon.get("days") != f["days"] and not session.get("pending_derived"):
        obs.append({"type": "explicit_days", "value": f["days"], "source": "slot", "confirmed": True})
    if "rate" in f and canon.get("rate") != f["rate"] and not session.get("pending_derived"):
        obs.append({"type": "rate", "value": f["rate"], "per": "day", "source": "slot", "confirmed": True})
    for slot, kind in (("advance", "advance"), ("payments", "payment")):
        if slot in f and canon.get(slot) != f[slot]:
            obs[:] = [o for o in obs if o.get("type") != kind] + [{"type": kind, "value": f[slot], "source": "slot"}]
    _refresh(session)


def _ask_next(session, prefix=None):
    return _ask(session, _next_missing(session), prefix=prefix)


def _ambiguity_question(session):
    """The first blocking ambiguity not asked yet: asked once only."""
    for a in session["ambiguity"]:
        key = f"{a['slot']}:{a['kind']}:{a.get('value', '')}"
        if a.get("blocking") and key not in session["asked"]:
            session["asked"].append(key)
            return a
    return None


def _confirm_pending(session, prefix=None, also=None):
    """The worker agreed to the derived number: it becomes a fact (with any other number said in
    the same breath: "20 din" right after "…577 rupaye roz. Sahi hai?")."""
    p = session["pending_derived"]
    session["pending_derived"] = None
    kinds = {"days": ("period", "frequency", "date_range", "weekdays", "month_name"), "rate": ("rate", "trips")}[p["slot"]]
    for o in session["observations"]:
        if o.get("type") in kinds:
            o["confirmed"] = True
    session["facts"][p["slot"]] = p["value"]
    session.setdefault("derived_facts", {})[p["slot"]] = p["value"]   # may be re-derived from later detail
    session["turns"][-1]["derived_confirmed"] = dict(p)
    _refresh(session)            # "…130 din, roz 700, advance nahi, 90,300 mila": keep the rest of the bundle
    also = dict(also or {})
    for slot in ("days", "rate", "advance", "payments"):
        e = session["derivation"].get(slot)
        if slot not in session["facts"] and slot not in also and e and e["confirmed"]:
            also[slot] = e["value"]
    said = (f"Theek hai, {p['value']} {'din' if p['slot'] == 'days' else 'rupaye roz'}. ",
            f"ठीक है, {p['value']} {'दिन' if p['slot'] == 'days' else 'रुपये रोज़'}। ")
    for slot, v in (also or {}).items():
        session["facts"][slot] = v
        said = _with(said, (f"{SLOT_HI[slot][0].capitalize()} {v}. ", f"{v} {SLOT_HI[slot][1]}। "))
    for slot in ("rate", "days"):
        e = session["derivation"].get(slot)
        if slot != p["slot"] and slot not in session["facts"] and e and not e["confirmed"] and \
                not said_local(session.get("language"), p["slot"], p["value"], also or {}):
            # "mahine ka 12000" said while "…12 din. Sahi hai?" waited: the wage is proposed next, never asked again
            # as a type (fuzz I10)
            return _present(session, slot, e, _join(prefix, said) if prefix else said)
    local = said_local(session.get("language"), p["slot"], p["value"], also or {})
    if local:                    # Marathi / Gujarati: the acknowledgement and the next question both localised
        nxt = _join(local, localise(session, _ask_next(session))[0])
        nxt = _join(prefix, nxt) if prefix else nxt
    else:
        nxt = _ask_next(session, prefix=_join(prefix, said) if prefix else said)
    return _reply(session, nxt, action="python_confirmed_derived", qtype="ask_number:" + SLOT_OF.get(session["state"], ""),
                  parsed={"field": p["slot"], "value": p["value"]}, facts=dict(session["facts"]))


def _dates_due(session, slot, entry):
    """A day count that would rest on an assumption (4.33 weeks or 26 days a month, 6 days a week) is not
    proposed until the worker has been asked for the dates: two date questions ("pata nahi" to both) and only then
    the assumption, said out loud. Languages without the date lines keep the stated-assumption read-back."""
    if slot != "days" or not entry.get("assumption_used") or not dates_talk.supported(session.get("language")):
        return False
    d = session.setdefault("dates", {"asked": 0, "unknown": 0})
    return d["unknown"] < 2 and d["asked"] < 2


def _ask_dates(session, prefix=None, period=None):
    """The next date question: the dates first; then, for a period in months, the month(s) and year; for a
    period in weeks, the days a week. The worker is never asked for a total or for arithmetic. `period`: the
    agent path's period (its memory, not the rules' observations)."""
    d = session.setdefault("dates", {"asked": 0, "unknown": 0})
    period = period or _latest(session["observations"], "period")
    if d["unknown"] == 0 and d["asked"] == 0:
        kind = "dates"
    elif period and period.get("unit") == "week":
        kind = "per_week" if derive._span(period)[0] == derive._span(period)[1] else "weeks"
    elif period and period.get("unit") == "month" and derive._span(period) != (1, 1):
        kind = "months"
    else:
        kind = "month"
    d["asked"] += 1
    d["last"] = kind
    session["pending_derived"] = None
    session["state"] = ASK_DAYS
    session["py_line"] = dates_talk.question(session.get("language"), kind)
    return _reply(session, _with(prefix, dates_talk.question(session.get("language"), kind)), action="ask_dates",
                  qtype=f"ask_dates:{kind}")


def _week_days_due(session, slot, entry):
    """A weekly wage split into a daily rate needs the worker's own days a week: asked once before ₹5,000 ÷ 6 is
    ever proposed. After "pata nahi" the 6-day week is said out loud and needs a yes."""
    return slot == "rate" and entry.get("source") == "per week" and bool(entry.get("assumption_used")) \
        and dates_talk.supported(session.get("language")) and not (session.get("week_days") or {}).get("asked")


def _ask_python(session, kind, state, prefix=None, line=None):
    """A question Python asks instead of assuming a number (qtype ask_<kind>)."""
    session["pending_derived"] = None
    session["state"] = state
    session["py_line"] = line or dates_talk.question(session.get("language"), kind)
    return _reply(session, _with(prefix, session["py_line"]),
                  action="ask_" + kind, qtype="ask_" + kind)


_EXTRA_ACK = {
    "same": {"hi": ("Theek hai, extra din bhi {d} roz ke hisaab se. ", "ठीक है, एक्स्ट्रा दिन भी {d} रोज़ के हिसाब से। "),
             "en-mix": "All right, the extra day at {d} rupees a day too. ", "mr": "ठीक आहे, जास्तीचा दिवसही रोज {d} प्रमाणे. ",
             "gu": "ઠીક છે, વધારાનો દિવસ પણ રોજ {d} પ્રમાણે. "},
    "paid": {"hi": ("Theek hai: {n} din {d} roz ke, aur extra din ke {x}. ", "ठीक है: {n} दिन {d} रोज़ के, और एक्स्ट्रा दिन के {x}। "),
             "en-mix": "All right: {n} days at {d} rupees a day, and {x} for the extra day. ",
             "mr": "ठीक आहे: {n} दिवस रोज {d}, आणि जास्तीच्या दिवसाचे {x}. ",
             "gu": "ઠીક છે: {n} દિવસ રોજ {d}, અને વધારાના દિવસના {x}. "},
    "unknown": {"hi": ("Extra din bhi {d} roz ke hisaab se gin raha hoon; read-back mein badal sakte hain. ",
                       "एक्स्ट्रा दिन भी {d} रोज़ के हिसाब से गिन रहा हूँ; आख़िर में बदल सकते हैं। "),
                "en-mix": "I am counting the extra day at {d} rupees a day too; you can change it at the read-back. ",
                "mr": "जास्तीचा दिवसही रोज {d} प्रमाणे धरतो; शेवटी बदलू शकता. ",
                "gu": "વધારાનો દિવસ પણ રોજ {d} પ્રમાણે ગણું છું; છેલ્લે બદલી શકો. "},
}


def _local(session, table, **kw):
    lang = session.get("language") or "hi"
    lang = "hi" if lang == "hi-roman" else lang
    v = table[lang]
    if lang == "hi":
        return (v[0].format(**kw), v[1].format(**kw))
    return dates_talk._out(lang, {lang: v.format(**kw)})


def _refines(old_v, new_v):
    """The new number lies inside the range said before ("5-6 mahine", then "6 mahine")."""
    if not old_v.get("range") or new_v.get("range"):
        return False
    try:
        lo, hi = derive._span(old_v)
        return lo <= derive._num(_obs_number(new_v)) <= hi
    except (TypeError, ValueError, KeyError):
        return False


def _conflict_sidestep(session, pc, text, facts_new, words, said, prefix):
    """"900 roz or 550 roz?" answered with another number ("4 din"): that number is kept and the choice asked once
    more, instead of taking the new one silently and asking the wage again (fuzz I2). None: the worker chose."""
    old_v, new_v = pc["old"], pc["new"]
    if _refines(old_v, new_v):
        return None                                 # "6 mahine" after "5-6 mahine": an update, taken as before
    chose = words & _OLD or _obs_number(old_v) in said or _obs_number(new_v) in said   # "haan" picks neither (fuzz I10)
    others = [o for o in facts_new if _OBS_SLOT.get(o["type"]) and o["type"] != pc["slot"] and o.get("value") is not None
              and not o.get("ambiguous") and not o.get("range") and o.get("per") != "hour"]
    if chose or pc.get("reasked") or not (others or parse_yes_no(text) is not None):
        return None
    ack = None
    for o in others:
        slot = _OBS_SLOT[o["type"]]
        v = session["facts"][slot] = round(derive._num(o["value"]))
        session["observations"].append({**o, "confirmed": True})
        ack = _with(ack, (f"Theek hai, {SLOT_HI[slot][0]} {v}. ", f"ठीक है, {v} {SLOT_HI[slot][1]}। "))
    _refresh(session)
    session["pending_obs_conflict"] = {**pc, "reasked": True}
    old, new_ = derive.describe(old_v), derive.describe(new_v)
    lead = _with(prefix, ack) if ack else prefix
    return _reply(session, _with(lead, (f"Aapne pehle {old[0]} kaha, ab {new_[0]} — kaunsa sahi hai?",
                                                      f"आपने पहले {old[1]} कहा, अब {new_[1]} — कौन-सा सही है?")),
                  action="python_conflict", qtype="clarify:conflict", clarify="conflict")


def _typed_elsewhere(session, facts_new, asking, pend, rules_path, prefix):
    """A number the worker's own words put in another slot than the one asked ("This week I worked 6 days" at the
    advance question, "I took ₹3,000 advance" while "833 a day?" waits for a yes) is never filed under the asked slot
    by the core (fuzz I12: a ₹6 advance, a ₹3,000 daily rate). Advance and payments are stored as said; days and rate
    go through the derivation (proposed or asked as usual); a waiting proposal is asked again. None: not this case."""
    if not rules_path:
        return None
    if pend and pend["slot"] in session["facts"]:
        pend = None                                 # a proposal already settled is not the one waiting
    targets = {asking, (pend or {}).get("slot")} - {None}
    other = [o for o in facts_new if _OBS_SLOT.get(o["type"]) and o.get("value") is not None and not o.get("ambiguous")
             and not o.get("range") and o.get("per") != "hour" and _OBS_SLOT[o["type"]] not in targets]
    mine = [o for o in facts_new if _OBS_SLOT.get(o["type"]) in targets]
    if not other or mine:
        return None
    said = None
    for o in other:
        slot = _OBS_SLOT[o["type"]]
        if slot in ("advance", "payments"):
            v = session["facts"][slot] = round(derive._num(o["value"]))
            said = _with(said, (f"Theek hai, {SLOT_HI[slot][0]} {v}. ", f"ठीक है, {v} {SLOT_HI[slot][1]}। "))
    out = _refresh(session)
    for slot in ("days", "rate"):
        e = out["derivation"].get(slot)
        if e and e["confirmed"] and (any(_OBS_SLOT[o["type"]] == slot for o in other) or slot not in session["facts"]):
            session["facts"][slot] = e["value"]
            said = _with(said, (f"Theek hai, {SLOT_HI[slot][0]} {e['value']}. ", f"ठीक है, {e['value']} {SLOT_HI[slot][1]}। "))
    if pend:
        entry = out["derivation"].get(pend["slot"])
        if entry and not entry["confirmed"]:
            return _present(session, pend["slot"], entry, _with(prefix, said))
    for slot in ("days", "rate"):
        e = out["derivation"].get(slot)
        if e and not e["confirmed"] and slot not in session["facts"]:
            return _present(session, slot, e, _with(prefix, said))
    return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                  facts=dict(session["facts"]), qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")


def _week_days_answer(session, text, facts_new, prefix):
    """The answer to "In a normal week, how many days do you work?": the days a week become a fact and the
    weekly wage is divided by them; a week longer than normal asks about the extra day. None when the turn
    is not this answer (the caller goes on)."""
    wd = session.setdefault("week_days", {"asked": True})
    # a frequency ("6 days a week") or a bare small number ("6", "chhe"); never the 7 of "7 hours of overtime"
    groups = amount_groups(text)
    bare = len(groups) == 1 and 1 <= groups[0][0] <= 7 and all(
        o["type"] in ("explicit_days", "rate") and o.get("value") == groups[0][0] and o.get("per", "day") == "day"
        for o in facts_new)
    freq = next((o for o in facts_new if o["type"] == "frequency"), None)
    n = freq["days_per_week"] if freq else (groups[0][0] if bare else None)
    stored = session["observations"]
    if n is None:
        said = None
        for o in facts_new:                         # "No advance." in answer: kept, and the split still proposed
            slot = _OBS_SLOT.get(o["type"])
            if slot in ("advance", "payments") and o.get("value") is not None and not o.get("ambiguous"):
                v = session["facts"][slot] = round(derive._num(o["value"]))
                stored.append({**o, "confirmed": True})
                said = _with(said, (f"Theek hai, {SLOT_HI[slot][0]} {v}. ", f"ठीक है, {v} {SLOT_HI[slot][1]}। "))
        if said:
            _refresh(session)
            if not wd.get("reasked"):                # another answer ("advance nahi"): kept, and the days asked once more
                wd["reasked"] = True
                return _ask_python(session, "week_days", ASK_RATE, _with(prefix, said) if prefix else said)
        wd["unknown"] = True                        # "pata nahi": the 6-day week is said out loud, with a yes
        entry = session["derivation"].get("rate")
        if entry and not [o for o in facts_new if _OBS_SLOT.get(o["type"]) not in ("advance", "payments", "days")]:
            return _present(session, "rate", entry, _with(prefix, said) if said else prefix)
        return None
    stored[:] = [o for o in stored if o.get("type") != "frequency"] + \
        [{"type": "frequency", "days_per_week": n, "explicit_off": None, "confirmed": True, "source": "week_days"}]
    rest = [o for o in facts_new if o["type"] not in ("frequency", "explicit_days") and
            not (o["type"] == "rate" and o.get("value") == n)]
    out = _refresh(session)
    plan = out["canonical"].get("wage_plan")
    if plan and plan.get("unit") == "week" and plan.get("days_per_week") == n:
        # all the days of whole weeks: the weekly wage itself (derive.derive), never ₹5,000 / 6 × 6 = ₹4,998
        session["wage_plan"] = plan
        session["facts"]["days"], session["facts"]["rate"] = plan["count"], plan["amount"]
        for k in ("advance", "payments"):              # said in the same breath: kept, never asked again
            if k in out["canonical"] and k not in session["facts"]:
                session["facts"][k] = out["canonical"][k]
        said = dates_talk.full_week(session.get("language"), plan["weekly"], n, plan["count"])
        if rest:
            return None
        return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                      facts=dict(session["facts"]), qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")
    entry = out["derivation"].get("rate")
    if not entry or entry.get("assumption_used"):
        return None
    session["facts"]["rate"] = entry["value"]
    weekly = next((o["value"] for o in reversed(stored) if o.get("type") == "rate" and o.get("per") == "week"), None)
    said = dates_talk.weekly_split(session.get("language"), weekly, n, entry["value"]) if weekly else None
    days = session["facts"].get("days") or (out["derivation"].get("days") or {}).get("value")
    de = out["derivation"].get("days") or {}
    if "days" not in session["facts"] and de.get("confirmed") and de.get("value"):
        session["facts"]["days"] = de["value"]       # "This week I worked 6 days", said before this answer: kept (fuzz I12)
    if rest:
        return None                                  # more facts in the same breath: the usual path stores them
    if days and days > n and not wd.get("extra_asked"):
        wd["extra_asked"], wd["per_week"], wd["worked"] = True, n, days
        return _ask_python(session, "extra_day", ASK_RATE, _with(prefix, said),
                           dates_talk.extra_day(session.get("language"), days, n, entry["value"]))
    return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                  facts=dict(session["facts"]), qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")


def _extra_day_answer(session, text, prefix):
    """The answer to "Was the extra day paid at the same rate, or a different amount?"."""
    wd = session["week_days"]
    n, rate = wd["per_week"], session["facts"].get("rate")
    amounts = [v for v, *_ in amount_groups(text) if v > 7]
    if amounts:                                      # a different amount: n normal days, the extra day as its own line
        x = amounts[0]
        session["observations"] = [o for o in session["observations"] if o.get("type") != "explicit_days"] + \
            [{"type": "explicit_days", "value": n, "confirmed": True, "source": "extra_day"},
             {"type": "bonus", "value": x, "promised": False, "reason": "extra day", "source": "extra_day"}]
        _refresh(session)
        session["facts"]["days"] = n
        said = _local(session, _EXTRA_ACK["paid"], n=n, d=rate, x=x)
    elif parse_yes_no(text) is True or re.search(r"\b(same|utne|utna|wahi|vahi|ussi|usi)\b|उतने|वही|तेवढे|એટલા", text.lower()):
        said = _local(session, _EXTRA_ACK["same"], d=rate)
    else:
        said = _local(session, _EXTRA_ACK["unknown"], d=rate)
    return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                  facts=dict(session["facts"]), qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")


_KIND_WORDS = {
    "job": re.compile(r"\b(?:poore|pure|pura|poora|puri|poori|whole|entire)\s+(?:kaam|job|work|kam)|\bkaam ka total\b|"
                      r"\btotal (?:kaam|job|work)\b|\b(?:theka|thekedari|lump ?sum)\b|पूरे काम|पूरा काम|पूर्ण काम|आख[ाे] काम|આખા કામ", re.I),
    "month": re.compile(r"\b(?:mahin\w*|mahine|month\w*|salary|pagaar|pagar)\b|महीन|महिन|મહિન", re.I),
    "week": re.compile(r"\b(?:haft\w*|week\w*)\b|हफ़्त|हफ्त|आठवड|અઠવાડ", re.I),
    "day": re.compile(r"\b(?:roz\w*|daily|dihadi|dehadi|diyadi|per day|a day|din ka|din ke)\b|रोज़|रोज|दिहाड़ी|રોજ", re.I),
}


def rate_kind(text):
    """The wage type the worker named ("mahine ka", "roz ka", "poore kaam ka"), or None (none or more than one)."""
    found = [k for k, rx in _KIND_WORDS.items() if rx.search(text or "")]
    if "job" in found:
        return "job"
    return found[0] if len(found) == 1 else None


def month_in_play(session):
    """A month is the period: months said, a month named, the agreed days of a month, or dates over whole months."""
    obs = session.get("observations") or []
    p = _latest(obs, "period")
    if (p and p.get("unit") == "month") or _latest(obs, "month_name") or _latest(obs, "agreed_days"):
        return True
    rng = _latest(obs, "date_range")
    if rng:
        s, e = (calendar_utils.date.fromisoformat(rng[k]) for k in ("start", "end"))
        return s.day == 1 and e == calendar_utils.month_end(e.year, e.month)
    return False


def _rate_type_turn(session, text, facts_new, prefix):
    """(reply or None, extra observations). The answer to "Mazdoori kaise tay hui thi — mahine ka, hafte ka, ya roz
    ka?": a type alone asks that type's amount; an amount alone is that type, or monthly when a month is in play, or
    asks its type once ("10,000 mahine ka hai, hafte ka, roz ka, ya poore kaam ka total?"). Never a daily rate the
    worker did not choose. Languages without these lines (the beta five) keep the plain number."""
    if not dates_talk.supported(session.get("language")) or \
            any(o["type"] == "rate" and o.get("per") != "hour" for o in facts_new):
        session.pop("rate_ask", None)
        return None, []
    if facts_new or tagged_facts(text) or observe.extract(text):   # an advance, a loan, days said instead: their own path
        return None, []
    ra = session.setdefault("rate_ask", {})
    kind = rate_kind(text)
    not_mine = {o.get("value") for o in observe.extract(text)
                if o["type"] in ("overtime_hours", "overtime_days") or o.get("per") == "hour"}
    amounts = [v for v, *_ in amount_groups(text) if v not in not_mine and v >= 10]
    obs = lambda k, v: [{"type": "rate", "value": v, "per": k, "range": None, "confirmed": True}]   # noqa: E731
    if ra.get("pending") and kind:                    # the answer to "10,000 mahine ka hai, … ya poore kaam ka total?"
        v = ra.pop("pending")
        if kind == "day" and len(amounts) != 1:       # "roz": the amount was said last turn, so Python stores it here
            session["observations"].append(obs("day", v)[0])
            _refresh(session)
            session["facts"]["rate"] = v
            said = dates_talk.daily_taken(session.get("language"), v)
            return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                          facts=dict(session["facts"]), parsed={"field": "rate", "value": v}), []
        return None, obs(kind, amounts[0] if len(amounts) == 1 else v)
    if kind and len(amounts) == 1:
        ra.pop("pending", None)
        return None, obs(kind, amounts[0])
    if kind and not amounts:                          # "mahine ka": that type's amount, next
        ra["kind"] = kind
        return _ask_python(session, "rate_amount_" + kind, ASK_RATE, prefix), []
    if len(amounts) == 1:
        k = ra.get("kind") or ("month" if month_in_play(session) else None)
        if k:
            return None, obs(k, amounts[0])
        if not ra.get("asked_kind"):                  # one clarifying question, never an assumption
            ra.update(pending=amounts[0], asked_kind=True)
            return _ask_python(session, "rate_kind", ASK_RATE, prefix, dates_talk.rate_kind(session.get("language"),
                                                                                            amounts[0])), []
    return None, []


def _pyq_answer(session, kind, text, facts_new, prefix):
    """The month ("February 2026"), the month's working days ("25"), or the overtime weeks ("4 hafte"), then the
    read-back; anything else ("pata nahi") and the read-back says the fallback out loud and waits for a yes. None
    when the worker changed a wage number instead (the usual path takes it)."""
    if kind == "advance_exceeds":            # "the advance is more than the earnings — is that right?"
        if parse_yes_no(text) is False:
            session["state"] = CONFIRM
            return _reply(session, _with(prefix, EDIT_OPEN), edit_open=True, facts=dict(session["facts"]))
        return _reply(session, _ask(session, CONFIRM, prefix), action="python_derived")
    stored = session["observations"]
    month = next((o for o in facts_new if o["type"] == "month_name"), None)
    if month and not month.get("year"):
        month["year"] = calendar_utils.most_recent(None, month["month"])[0]
    groups = [v for v, *_ in amount_groups(text)]
    if [o for o in facts_new if o["type"] in ("rate", "advance", "payment") and (o.get("value") or 0) > 31]:
        return None
    if kind in ("work_month", "ot_month") and month:
        stored[:] = [o for o in stored if o.get("type") != "month_name"] + [{**month, "confirmed": True}]
    elif kind == "work_month" and len(groups) == 1 and 15 <= groups[0] <= 31:
        stored[:] = [o for o in stored if o.get("type") != "agreed_days"] + \
            [{"type": "agreed_days", "value": groups[0], "confirmed": True}]
    elif kind == "ot_weeks" and len(groups) == 1 and 1 <= groups[0] <= 6:
        session.setdefault("extras", {})["ot_weeks_said"] = groups[0]
    elif kind == "ot_month":
        session["ot_month_unknown"] = True
    out = _refresh(session)
    plan = out["canonical"].get("wage_plan")
    if plan and plan.get("unit") == "month":
        session["wage_plan"] = plan
        session["facts"]["days"], session["facts"]["rate"] = plan["count"], plan["amount"]
    weekly_overtime(session)
    return _reply(session, _ask(session, CONFIRM, prefix), action="python_derived", facts=dict(session["facts"]))


def _present(session, slot, entry, prefix=None):
    if _dates_due(session, slot, entry):
        return _ask_dates(session, prefix)
    if _week_days_due(session, slot, entry):
        session.setdefault("week_days", {})["asked"] = True
        return _ask_python(session, "week_days", ASK_RATE, prefix)
    rate = _latest([o for o in session["observations"] if o.get("per") != "hour"], "rate")
    days_o = _latest(session["observations"], "explicit_days")
    if slot == "rate" and rate and rate.get("per") == "week" and not _latest(session["observations"], "frequency") \
            and days_o and isinstance(days_o.get("value"), (int, float)) and not days_o.get("range") \
            and float(days_o["value"]).is_integer() and days_o["value"] >= derive.DEFAULT_DAYS_PER_WEEK \
            and days_o["value"] % derive.DEFAULT_DAYS_PER_WEEK == 0:
        # a weekly wage and 6 (or 12…) days, days a week not said: the usual 6-day week, said out loud, so whole
        # weeks get the weekly wage itself, never ₹5,000 / 6 × 6 = ₹4,998
        session["observations"].append({"type": "frequency", "days_per_week": derive.DEFAULT_DAYS_PER_WEEK,
                                        "explicit_off": None, "confirmed": False, "source": "assumed"})
        out = _refresh(session)
        plan = out["canonical"].get("wage_plan")
        if plan and plan.get("unit") == "week":
            session["wage_plan"], session["pending_derived"] = plan, None
            session["facts"]["days"], session["facts"]["rate"] = plan["count"], plan["amount"]
            for k in ("advance", "payments"):          # said in the same breath: kept, never asked again
                if k in out["canonical"] and k not in session["facts"]:
                    session["facts"][k] = out["canonical"][k]
            said = dates_talk.full_week(session.get("language"), plan["weekly"], derive.DEFAULT_DAYS_PER_WEEK,
                                        plan["count"], assumed=True)
            return _reply(session, _ask_next(session, prefix=_with(prefix, said) if said else prefix),
                          action="python_derived", facts=dict(session["facts"]),
                          qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")
        session["observations"].pop()
        _refresh(session)
    if slot == "rate" and rate and rate.get("per") == "month" and _latest(session["observations"], "date_range") \
            and "days" not in session["facts"] and dates_talk.supported(session.get("language")):
        # a monthly wage over the worker's own dates stays monthly: say it as it was said and ask how many
        # days were worked in the range, never "₹2,000 a month ≈ ₹77 a day" (the live July bug)
        session["pending_derived"] = None
        session["state"] = ASK_DAYS
        said = dates_talk.monthly_said(session.get("language"), derive._num(rate["value"]))
        return _reply(session, _with(_with(prefix, said), dates_talk.question(session.get("language"), "range_days")),
                      action="clarify", qtype="clarify:range_days", clarify="range_days")
    if slot == "days" and entry.get("assumption_used") and rate and rate.get("per") == "month" \
            and dates_talk.supported(session.get("language")) and "month_days_worked" not in session.setdefault("pyq_done", []):
        session["pyq_done"].append("month_days_worked")  # a monthly wage over part of a month: the days worked, asked
        return _ask_python(session, "month_days_worked", ASK_DAYS, prefix)
    lang = session.get("language")
    if slot == "days" and (entry.get("calendar") or {}).get("approx") and dates_talk.supported(lang):
        # dates and days a week, but not which days: "…16 din, hafte mein 4 din — kareeb 9 din." said, then the next
        # question; the read-back confirms it with everything else (no separate yes for an estimate of which days)
        for o in session["observations"]:
            if o.get("type") == "frequency":
                o["confirmed"] = True
        _refresh(session)
        session["facts"]["days"] = entry["value"]
        said = tuple(x + " " for x in dates_talk.confirm(lang, entry, ask=False))
        return _reply(session, _ask_next(session, prefix=_with(prefix, said)),
                      action="python_derived", facts=dict(session["facts"]), parsed={"field": "days", "value": entry["value"]})
    session["pending_derived"] = {"slot": slot, "value": entry["value"], "formula": entry["formula"]}
    session["state"] = ASK_STATE[slot]
    obs = session["observations"]
    fallback = dates_talk.assumption(lang, entry, _latest(obs, "period"), _latest(obs, "frequency")) \
        if slot == "days" and (session.get("dates") or {}).get("asked") else None
    line = (dates_talk.confirm(lang, entry) if slot == "days" else None) or fallback or \
        confirm_line_local(lang, slot, entry, obs) or _confirm_line(slot, entry, obs)
    if session["node_path"][-1] != "DERIVE":
        session["node_path"].append("DERIVE")
    return _reply(session, _with(prefix, line), action="confirm_derived", qtype=f"confirm_derived:{slot}",
                  derivation={"slot": slot, "formula": entry["formula"], "assumption": entry.get("assumption"),
                              "assumption_used": bool(entry.get("assumption_used")), "path": entry.get("path")})


_SLOT_OBS = {"days": "explicit_days", "rate": "rate", "advance": "advance", "payments": "payment"}
_OBS_SLOT = {v: k for k, v in _SLOT_OBS.items()}


def _obs_for(slot, value):
    o = {"type": _SLOT_OBS[slot], "value": value, "correction": True, "value_correction": True}
    if slot == "rate":
        o["per"] = "day"
    if slot == "advance":
        o["ambiguous"] = False
    return o


def _value_corrections(session, text):
    """Corrections with no unit, read against what is already stored: "arre 6 nahi 5",
    "pehle 700 bola tha, 650 sahi hai", "advance nahi tha". [] when nothing matches."""
    f = session["facts"]
    words = set(tokens(text))
    nums = [v for v, *_ in amount_groups(text)]
    if len(nums) == 2 and nums[0] != nums[1] and (words & _CORRECTION or words & _OLD):
        x, y = nums
        slots = [k for k in _SLOT_OBS if f.get(k) == x]
        if len(slots) == 1:
            return [_obs_for(slots[0], y)]
    if not nums and words & observe.ADVANCE and f.get("advance") and session["state"] != ASK_ADVANCE and \
            (parse_yes_no(text) is False or words & {"nahi", "nahin", "नहीं"}):
        return [_obs_for("advance", 0)]
    return []


def _yes_no_again(session, pend, prefix=None):
    return _reply(session, _with(prefix, (f"Haan ya nahi boliye: kareeb {pend['value']} "
                                          f"{'din' if pend['slot'] == 'days' else 'rupaye roz'}, sahi hai?",
                                          f"हाँ या नहीं बोलिए: क़रीब {pend['value']} "
                                          f"{'दिन' if pend['slot'] == 'days' else 'रुपये रोज़'}, सही है?")),
                  action="confirm_derived", qtype="yes_no:" + pend["slot"], reasked=True)


def derive_turn(session, text, llm_observations=None):
    """The DERIVE node. Returns a reply when derivation has something to say this turn (a number to
    confirm, one clarification, a contradiction), else None and the core handles the turn as before."""
    state = session["state"]
    asking = SLOT_OF.get(state)
    rules_obs = observe.extract(text, {"asking": asking})
    new = _valid_llm_observations(llm_observations, text, rules_obs) if llm_observations else []
    have = {o["type"] for o in new}
    new += [o for o in rules_obs if o["type"] not in have]          # rules fill what the LLM did not tag
    cats = {o.get("category") for o in new if o["type"] == "context"}
    new += [o for o in rules_obs if o["type"] == "context" and "context" in have and o.get("category") not in cats]
    fixes = _value_corrections(session, text)
    if fixes:
        new = [o for o in new if o["type"] not in FACT_TYPES] + fixes
    stored = session["observations"]
    freq = _latest(new, "frequency") or _latest(stored, "frequency")
    pend = session.get("pending_derived")
    if freq:   # "...7 din mein se 5 din kaam kiye. 5 din": the frequency again, not a 5-day job
        new = [o for o in new if not (o["type"] == "explicit_days" and o.get("value") == freq["days_per_week"]
                                      and o["value"] <= 7 and (pend or _latest(new, "frequency")))]
    if llm_observations is not None:   # the LLM policy handles loans itself (it asks "kaata gaya?")
        new = [o for o in new if not (o["type"] == "advance" and o.get("ambiguous"))]
    # "haan, 2000 kaat liye" right after "2000 ka loan liya": the loan being cut, not a wage deduction
    earlier = set().union(*(parse_amounts(t["worker"]) for t in session["turns"][-2:-1] if t.get("worker"))) \
        if len(session["turns"]) > 1 else set()
    new = [o for o in new if not (o["type"] == "deduction" and o.get("value") in earlier
                                  and not set(tokens(text)) & {"katauti", "jurmana", "khana", "khane", "tools"})]
    contexts = [o for o in new if o["type"] == "context"]
    # Python's reading of the worker's own words leads ("thekedar bhaag gaya" is absconded, even if the
    # LLM labelled it a threat); the LLM's other contexts follow
    contexts = [o for o in contexts if o in rules_obs] + [o for o in contexts if o not in rules_obs]
    facts_new = [o for o in new if o["type"] in FACT_TYPES]
    # Phase 67: overtime hours / days and an hourly rate are kept as their own observations (a later one
    # of the same kind replaces the earlier); they never touch the days or the daily rate
    def _ot_kind(o):
        return "hourly" if o["type"] == "rate" and o.get("per") == "hour" else \
            o["type"] if o["type"] in ("overtime_hours", "overtime_days") else None
    for o in [o for o in new if _ot_kind(o)]:
        stored[:] = [x for x in stored if _ot_kind(x) != _ot_kind(o)] + [o]
    if any(_ot_kind(o) for o in new):
        _refresh(session)
    facts_new = [o for o in facts_new if not _ot_kind(o)]
    session["turns"][-1]["observations"] = new
    session["_turn_context"] = contexts
    for c in contexts:
        _note(session, CONTEXT_NOTES.get(c.get("category")))
    prefix = next((a for a in map(_ack_for, contexts) if a), None)   # the first context Python has a line for
    if prefix is None and session["state"] == START and len(facts_new) >= 2:
        # Fix 9: context inside a bundled first message ("teen saal se is thekedar ke paas hoon, …6 din, roz 700…")
        ctx = rules_context(None, text)
        prefix = ctx["line"] if ctx and ctx.get("line") else None

    # the answer to "Kya woh 5000 mazdoori mein se kaate gaye?"
    if session.get("last_question_type") == "clarify:is_advance":
        loan = next((o for o in stored if o.get("type") == "advance" and o.get("ambiguous")), None)
        if loan:
            cut = parse_yes_no(text) is True or bool(set(tokens(text)) & observe.CUT)
            # Fix 8: "kuch nahi mila" / "2000 mile" answers the payment, not this question (its "nahi" is not a
            # "no, not cut"): store the payment and ask the cut question once more
            pay = [o for o in observe.extract(text, {"asking": "payments"}) if o["type"] == "payment"]
            if pay and not cut and set(tokens(text)) & observe.PAID and not session.get("_loan_reasked"):
                session["_loan_reasked"] = True
                v = round(derive._num(pay[0]["value"]))
                session["facts"]["payments"] = v
                stored.append({"type": "payment", "value": v, "ambiguous": False, "confirmed": True})
                _refresh(session)
                q = next((a["question"] for a in session["ambiguity"] if a.get("kind") == "is_advance"), None) or (
                    f"Kya woh {loan['value']} rupaye aapki mazdoori mein se kaate gaye ya katenge?",
                    f"क्या वह {loan['value']} रुपये आपकी मज़दूरी में से काटे गए या कटेंगे?")
                return _reply(session, _with(_with(prefix, (f"Theek hai, mile {v}. ", f"ठीक है, {v} रुपये मिले। ")), q),
                              action="clarify", qtype="clarify:is_advance", clarify="is_advance",
                              facts=dict(session["facts"]), intentional_repeat=True)
            if cut or parse_yes_no(text) is False:
                loan["ambiguous"] = False
                if not cut:
                    stored.remove(loan)
                    _note(session, "Private loan, not cut from wages")
                facts_new = [o for o in facts_new if not (o["type"] in ("deduction", "advance")
                                                          and o.get("value") == loan["value"])]
                _refresh(session)
                if cut:
                    session["facts"]["advance"] = session["canonical"].get("advance", loan["value"])
                    said = (f"Theek hai, {loan['value']} advance mein gine. ", f"ठीक है, {loan['value']} एडवांस में गिने। ")
                elif "advance" not in session["facts"]:
                    session["facts"]["advance"] = session["canonical"].get("advance", 0)
                    said = ("Theek hai, woh alag udhaar hai, mazdoori mein nahi ginenge. ",
                            "ठीक है, वह अलग उधार है, मज़दूरी में नहीं गिनेंगे। ")
                else:
                    said = ("Theek hai. ", "ठीक है। ")
                if not facts_new:
                    return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                                  facts=dict(session["facts"]), parsed={"field": "advance", "value": session["facts"]["advance"]})

    # a contradiction asked last turn: the worker's answer decides, both stay in the transcript
    pc = session.get("pending_obs_conflict")
    if pc:
        session["pending_obs_conflict"] = None
        words, said = set(tokens(text)), _heard_numbers(text)
        old_v, new_v = pc["old"], pc["new"]
        sidestep = _conflict_sidestep(session, pc, text, facts_new, words, said, prefix)
        if sidestep is not None:
            return sidestep
        if pc.get("reasked") and not _refines(old_v, new_v) and \
                not (words & _OLD or _obs_number(old_v) in said or _obs_number(new_v) in said):
            pc = None          # asked twice and never chosen: what was said first stands; nothing changes silently
    if pc:
        pick = old_v if (words & _OLD or (_obs_number(old_v) in said and _obs_number(new_v) not in said)) else new_v
        session["observations"] = [o for o in stored if o is not old_v and o.get("type") != pc["slot"]] + [pick]
        session["turns"][-1]["conflict"] = {"slot": pc["slot"], "old": old_v, "new": new_v, "chosen": pick}
        _refresh(session)
        stored = session["observations"]
        facts_new = [o for o in facts_new if o["type"] != pc["slot"]]
        if pc["slot"] in ("explicit_days",):
            session["facts"].pop("days", None)
        if pc["slot"] == "rate":
            session["facts"].pop("rate", None)
        slot = _OBS_SLOT.get(pc["slot"])
        e = session["derivation"].get(slot) if slot else None
        if not facts_new and e and e["confirmed"]:
            session["facts"][slot] = e["value"]
            said = (f"Theek hai, {SLOT_HI[slot][0]} {e['value']}. ", f"ठीक है, {e['value']} {SLOT_HI[slot][1]}। ")
            return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                          facts=dict(session["facts"]), parsed={"field": slot, "value": e["value"]})

    # the same line again while a number waits for a yes (a network retry, a double tap): not a "haan"
    prev = session["turns"][-2].get("worker") if len(session["turns"]) > 1 else None
    if pend and prev and _norm(prev) == _norm(text) and parse_yes_no(text) is None:
        session["turns"][-1]["resent"] = True
        return _yes_no_again(session, pend, prefix)

    # the wage type: "mahine ka" (then the amount), "10,000" (its type, asked once unless a month is in play)
    if state == ASK_RATE and not pend and llm_observations is None and str(session.get("last_question_type") or "").startswith(
            ("ask_number:rate", "ask_rate_", "angle:rate", "simpler:rate", "example:rate")):
        r, extra = _rate_type_turn(session, text, facts_new, prefix)
        if r is not None:
            return r
        facts_new += extra

    # the answer to a question Python asked instead of the read-back (the month, its working days, overtime weeks)
    pyq = session.pop("pyq", None)
    if pyq and not pend:
        r = _pyq_answer(session, pyq, text, facts_new, prefix)
        if r is not None:
            return r

    # "how many days did you work in this period?" answered with "pata nahi": ask once more in simpler words,
    # then state the calendar days in the range (not the month's weekdays) and wait for a yes
    if not pend and not facts_new and _WONT_SAY.search(text) and \
            str(session.get("last_question_type") or "").startswith("clarify:range_days"):
        rng = _latest(session["observations"], "date_range")
        if rng:
            n = calendar_utils.days_in_range(calendar_utils.date.fromisoformat(rng["start"]),
                                             calendar_utils.date.fromisoformat(rng["end"]))
            tries = session.get("range_days_unknown", 0) + 1
            session["range_days_unknown"] = tries
            if tries == 1:
                return _reply(session, _with(prefix, dates_talk.question(session.get("language"), "range_days_simple")),
                              action="clarify", qtype="clarify:range_days_simple", clarify="range_days")
            session["pending_derived"] = {"slot": "days", "value": n, "formula": f"{n} calendar days in the date range"}
            session["state"] = ASK_DAYS
            return _reply(session, _with(prefix, dates_talk.range_fallback(session.get("language"), n)),
                          action="confirm_derived", qtype="yes_no:days")

    # the answer to "In a normal week, how many days do you work?" and to the extra-day question
    if session.get("last_question_type") == "ask_week_days" and not pend:
        r = _week_days_answer(session, text, facts_new, prefix)
        if r is not None:
            return r
        facts_new = [o for o in facts_new if not (o["type"] in ("explicit_days", "rate") and o.get("value") in range(1, 8))]
    if session.get("last_question_type") == "ask_extra_day" and not pend:
        return _extra_day_answer(session, text, prefix)

    # the answer to "Kis tareekh se kis tareekh tak?" (or the month, or the days a week)
    if str(session.get("last_question_type") or "").startswith("ask_dates:") and not pend:
        for o in facts_new:
            if o["type"] == "month_name" and not o.get("year"):     # "February": the most recent one that has ended
                o["year"] = calendar_utils.most_recent(None, o["month"])[0]
        if not any(o["type"] in DATE_TYPES or (o["type"] == "period" and o.get("unit") == "week") for o in facts_new):
            session["dates"]["unknown"] += 1              # "pata nahi", or nothing the calendar can count
            entry = session["derivation"].get("days")
            if not facts_new and entry and "days" not in session["facts"]:
                return _present(session, "days", entry, prefix)

    # pending "…kareeb 130 din. Sahi hai?"
    if pend and not facts_new:
        yes = parse_yes_no(text)
        if yes is True:
            return _confirm_pending(session, prefix)
        if yes is False:
            session["pending_derived"] = None
            rng = next((a for a in session["ambiguity"] if a["slot"] == pend["slot"] and a["kind"] == "range"), None)
            key = f"{pend['slot']}:range:"
            if rng and key not in session["asked"]:
                session["asked"].append(key)
                return _reply(session, _with(prefix, rng["question"]), action="clarify", qtype="clarify:range",
                              clarify="range")
            monthly = _latest([o for o in stored if o.get("per") != "hour"], "rate")
            if pend["slot"] == "rate" and (monthly or {}).get("per") == "month" and dates_talk.supported(session.get("language")) \
                    and "month_days_worked" not in session.setdefault("pyq_done", []):
                # "no" to "₹10,000 a month = ₹385 a day?": the monthly amount is asked again as a monthly amount,
                # never the wage type with "roz ka" in it (fuzz I10)
                session["pyq_done"].append("month_days_worked")
                session.setdefault("rate_ask", {})["kind"] = "month"
                return _ask_python(session, "rate_amount_month", ASK_RATE, prefix)
            q = ("Theek hai. To kul kitne din kaam kiya, andaaz se boliye?", "ठीक है। तो कुल कितने दिन काम किया, अंदाज़ से बोलिए?") \
                if pend["slot"] == "days" else ("Theek hai. " + STATES[ASK_RATE]["question_hi"][0],
                                                 "ठीक है। " + STATES[ASK_RATE]["question_hi"][1])
            return _reply(session, _with(prefix, q), action="clarify", qtype=f"ask_number:{pend['slot']}")
        if not contexts and not parse_amounts(text):
            return _yes_no_again(session, pend, prefix)
        if contexts and not parse_amounts(text):
            entry = session["derivation"].get(pend["slot"])
            if entry:
                return _present(session, pend["slot"], entry, prefix)

    # "bhai se 1000 udhaar liya, woh alag hai": a private loan is not an advance and not any other
    # number; the core would otherwise store the 1000 in whatever slot is being asked
    private = [x for x in contexts if x.get("category") == "private_loan"]
    if private and llm_observations is None and not facts_new and not pend and asking:
        line = _with(prefix, _ack_for(private[0])) if prefix != _ack_for(private[0]) else prefix
        if asking == "advance":
            session["facts"]["advance"] = 0
            stored.append({"type": "advance", "value": 0, "ambiguous": False, "confirmed": True, "source": "private loan"})
            _refresh(session)
            line = _with(line, ("To mazdoori ka advance 0 likhta hoon. ", "तो मज़दूरी का एडवांस 0 लिखता हूँ। "))
            return _reply(session, _ask_next(session, prefix=line), action="python_derived",
                          facts=dict(session["facts"]), parsed={"field": "advance", "value": 0})
        return _reply(session, _ask(session, state, prefix=line), action="python_derived",
                      qtype=f"ask_number:{asking}")
    if not facts_new:
        return None
    rules_path = llm_observations is None
    # "dost se 2000 udhaar liya, woh alag hai, advance nahi mila": no advance, though a number was said
    zero_adv = any(o["type"] == "advance" and o.get("value") == 0 for o in facts_new) and bool(parse_amounts(text))
    monthly_on_books = any(x.get("type") == "rate" and x.get("per") == "month" for x in stored + new)
    # a day count only goes through derive for a monthly wage over PART of a month: a whole named month stays one
    # month, and a full month with its days said is never shown as "÷ 25 × 25" (tests/test_post_run_fixes.py)
    _rng = _latest(stored + new, "date_range")
    _partial_month = bool(_rng) and not (
        calendar_utils.date.fromisoformat(_rng["start"]).day == 1
        and calendar_utils.date.fromisoformat(_rng["end"]) == calendar_utils.month_end(
            calendar_utils.date.fromisoformat(_rng["end"]).year, calendar_utils.date.fromisoformat(_rng["end"]).month))
    relevant = [o for o in facts_new if zero_adv and o["type"] == "advance"] + [o for o in facts_new if o["type"] in DERIVE_TYPES
                or (o["type"] == "rate" and (o.get("per", "day") != "day" or o.get("range")))
                or (o["type"] == "period")
                or (rules_path and o["type"] == "explicit_days" and monthly_on_books and _partial_month)
                or (o["type"] == "advance" and o.get("ambiguous"))
                or (rules_path and o.get("correction")) or o.get("value_correction")
                or (rules_path and _OBS_SLOT.get(o["type"]) in ("days", "rate") and not o.get("correction")
                    and session["facts"].get(_OBS_SLOT[o["type"]]) not in (None, o.get("value"))
                    and not (parse_yes_no(text) is False or set(tokens(text)) & _CORRECTION))]
    adv = next((o for o in facts_new if o["type"] == "advance" and (o.get("value") or 0) > 0
                and not o.get("ambiguous")), None)
    none_else = next((o for o in facts_new if o["type"] == "payment" and o.get("value") == 0), None)
    if adv and none_else and not relevant and not pend and asking in ("advance", "payments"):
        # "₹2,000 advance, nothing else": both answers in one line; the payments question is not asked
        session["facts"]["advance"], session["facts"]["payments"] = round(derive._num(adv["value"])), 0
        stored.extend([{**adv, "confirmed": True}, {**none_else, "confirmed": True}])
        _refresh(session)
        said = (f"Theek hai, advance {session['facts']['advance']}. Mile 0. ",
                f"ठीक है, {session['facts']['advance']} एडवांस। मिले 0। ")
        return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                      facts=dict(session["facts"]), qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")
    if not relevant and not pend and not pc and asking and rules_path:
        # "700 roz milta tha" when the days were asked: keep the rate, ask the days again
        slots_said = {_OBS_SLOT.get(o["type"]) for o in facts_new} - {None}
        ahead = {o["type"]: o for o in facts_new if _OBS_SLOT.get(o["type"]) not in (None, asking)
                 and _OBS_SLOT[o["type"]] not in session["facts"] and not o.get("range")
                 and not (o["type"] == "advance" and o.get("ambiguous")) and o.get("value") is not None}
        if ahead and asking not in slots_said and not (asking == "days" and _latest(new, "period")):
            said = None
            for o in ahead.values():
                slot = _OBS_SLOT[o["type"]]
                session["facts"][slot] = round(derive._num(o["value"]))
                stored.append({**o, "confirmed": True})
                said = _with(said, (f"Theek hai, {SLOT_HI[slot][0]} {session['facts'][slot]}. ",
                                    f"ठीक है, {session['facts'][slot]} {SLOT_HI[slot][1]}। "))
            _refresh(session)
            return _reply(session, _ask_next(session, prefix=_with(prefix, said)), action="python_derived",
                          facts=dict(session["facts"]), qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")
    if not relevant and not pend and not pc:
        return None                 # plain numbers ("6 din, 700 roz"): the core handles them as before

    # a restatement of what is already stored ("hafte mein 5 din" again) while a number waits for a yes
    def same(o):
        return any(s.get("type") == o["type"] and derive.contradiction([s], o) is None for s in stored)
    if pend and all(same(o) for o in facts_new):
        return _confirm_pending(session, prefix)

    # contradictions: never overwrite; ask once which one is right
    said_no = parse_yes_no(text) is False or bool(set(tokens(text)) & _CORRECTION)
    for o in facts_new:
        c = derive.contradiction(stored, o)
        # refining a number that is still waiting for a yes ("nahi, 5 mahine") is an update, not a conflict
        updating = pend and ((pend["slot"] == "days" and c and c["slot"] in ("period", "frequency", "explicit_days"))
                             or (pend["slot"] == "rate" and c and c["slot"] in ("rate", "trips")))
        # the answer to "5 ya 6 mahine — kitne mahine?" settles the range: it is not a contradiction
        answering = session.get("last_question_type") == "clarify:months_range" and c and c["slot"] == "period"
        if c and not updating and not said_no and not answering:
            session["pending_obs_conflict"] = {"slot": c["slot"], "old": c["old"], "new": c["new"]}
            session["turns"][-1]["conflict_asked"] = {"slot": c["slot"]}
            old, new_ = derive.describe(c["old"]), derive.describe(c["new"])
            return _reply(session, _with(prefix, (f"Aapne pehle {old[0]} kaha, ab {new_[0]} — kaunsa sahi hai?",
                                                  f"आपने पहले {old[1]} कहा, अब {new_[1]} — कौन-सा सही है?")),
                          action="python_conflict", qtype="clarify:conflict", clarify="conflict")

    # store: a correction replaces the earlier observation of its type; a repeat is not counted twice
    for o in facts_new:
        single = o["type"] in ("period", "frequency", "explicit_days", "rate", "trips", "month_name", "agreed_days",
                               "date_range", "weekdays")
        if o.get("correction") or single or said_no and o["type"] in ("advance", "payment"):
            # the new one replaces it (a regular rate never replaces the hourly overtime rate)
            stored[:] = [s for s in stored if s.get("type") != o["type"] or s.get("per") == "hour"]
            slot = {"explicit_days": "days", "rate": "rate", "advance": "advance", "payment": "payments"}.get(o["type"])
            if slot and (o.get("correction") or said_no):
                session["facts"].pop(slot, None)
        elif any(s.get("type") == o["type"] and s.get("value") == o.get("value") for s in stored):
            continue                                   # the same amount said again is not a second payment
        stored.append(o)
    if any(o["type"] == "explicit_days" for o in facts_new) and pend and pend["slot"] == "days":
        session["pending_derived"] = None
    out = _refresh(session)
    plan = out["canonical"].get("wage_plan")
    stale = session.get("plan_facts")
    if not plan and stale and (session["facts"].get("days"), session["facts"].get("rate")) == tuple(stale):
        # the plan these numbers came from no longer holds ("mahine ke 15000", then "kuch 5-6 mahine"): they
        # are dropped, never kept as days × a monthly wage
        session["facts"].pop("days", None)
        session["facts"].pop("rate", None)
        session["plan_facts"] = None
    if plan and (session["facts"].get("days"), session["facts"].get("rate")) != (plan["count"], plan["amount"]):
        # FIX A/B: a monthly wage for whole months is the earning; the days are context, never asked or
        # confirmed on their own (they are said in the read-back), so a pending day count is dropped
        if pend and pend["slot"] in ("days", "rate"):
            session["pending_derived"] = None
        session.get("derived_facts", {}).pop("days", None)
        session["facts"]["days"], session["facts"]["rate"] = plan["count"], plan["amount"]
        session["plan_facts"] = [plan["count"], plan["amount"]]
        for o in facts_new:                       # an advance or payment said in the same breath
            slot = {"advance": "advance", "payment": "payments"}.get(o["type"])
            if slot and slot not in session["facts"] and out["canonical"].get(slot) is not None:
                session["facts"][slot] = out["canonical"][slot]
        return _reply(session, _ask_next(session, prefix=prefix), action="python_derived",
                      facts=dict(session["facts"]), qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}")
    corrected = {o["type"] for o in facts_new if o.get("correction")}
    # "haan" to "…156 din" (26 a month assumed), then "hafte mein 5 din": the new detail changes a number
    # the worker only agreed to as an estimate, so it is proposed again instead of silently dropped
    redo = None
    inputs = {"days": ("period", "frequency"), "rate": ("rate", "trips")}
    for slot, kinds in inputs.items():
        entry, had = out["derivation"].get(slot), session.get("derived_facts", {}).get(slot)
        if entry and had is not None and session["facts"].get(slot) == had and entry["value"] != had \
                and any(o["type"] in kinds for o in facts_new):
            session["facts"].pop(slot)
            session["derived_facts"].pop(slot)
            for o in stored:
                if o.get("type") in kinds:
                    o["confirmed"] = False
            out = _refresh(session)
            redo = (slot, had)
            break
    if redo:
        entry = out["derivation"].get(redo[0])
        unit = ("din", "दिन") if redo[0] == "days" else ("rupaye roz", "रुपये रोज़")
        return _present(session, redo[0], {**entry, "confirmed": False},
                        _with(prefix, (f"Pehle {redo[1]} {unit[0]} likhe the. ", f"पहले {redo[1]} {unit[1]} लिखे थे। ")))

    # 1. a derived number waiting for the worker's yes (days first, then rate). New detail that lands
    #    on the number already proposed ("ek hafta" -> 6, then "hafte mein 6 din") is a yes.
    for slot in ("days", "rate"):
        entry = out["derivation"].get(slot)
        if entry and not entry["confirmed"] and slot not in session["facts"]:
            if pend and pend["slot"] == slot and pend["value"] == entry["value"]:
                session["pending_derived"] = {**pend, "formula": entry["formula"]}
                also = {}
                for o in facts_new:
                    other = _OBS_SLOT.get(o["type"])
                    oe = out["derivation"].get(other) if other else None
                    if other and other != slot and other not in session["facts"] and oe and oe["confirmed"]:
                        also[other] = oe["value"]
                return _confirm_pending(session, prefix, also)
            return _present(session, slot, entry, prefix)
    # 2. one clarification Python cannot do without (asked once)
    amb = _ambiguity_question(session)
    if amb:
        if amb["slot"] in ASK_STATE:
            session["state"] = ASK_STATE[amb["slot"]]
        q = (dates_talk.question(session.get("language"), "weekdays") if amb["kind"] == "weekdays" else None) \
            or amb["question"]
        return _reply(session, _with(prefix, q), action="clarify", qtype=f"clarify:{amb['kind']}",
                      clarify=amb["kind"])
    # 3. numbers that need no confirmation go straight into the facts
    stored_now = {}
    for slot in ("days", "rate", "advance", "payments"):
        e = out["derivation"].get(slot)
        if e and e["confirmed"] and session["facts"].get(slot) != e["value"]:
            if slot in session["facts"] and not corrected:
                continue                            # the core's conflict handling owns plain slot changes
            session["facts"][slot] = stored_now[slot] = e["value"]
    if session.get("pending_derived") and stored_now.get(session["pending_derived"]["slot"]) is not None:
        session["pending_derived"] = None
    extras_now = {k: out["canonical"][k] for k in ("deductions", "bonus") if k in out["canonical"]}
    # a weekly, monthly or whole-job wage is never a plain number for the core: it would store ₹5,000 a week as ₹5,000 a
    # day ("6 days a week normally", then "They pay me ₹5,000 a week": fuzz I12)
    unit_rate = any(o["type"] == "rate" and o.get("per") not in (None, "day", "hour") for o in facts_new)
    derive_only = any(o["type"] in DERIVE_TYPES for o in facts_new) or corrected or zero_adv or unit_rate
    if not derive_only:
        if stored_now:                              # plain numbers: let the core reply as it always did
            for slot in stored_now:
                session["facts"].pop(slot, None)
        typed = _typed_elsewhere(session, facts_new, asking, pend, rules_path, prefix)
        if typed is not None:
            return typed
        return None
    said = []
    if extras_now.get("deductions"):
        said.append((f"{extras_now['deductions']} rupaye katauti note kar li. ", f"{extras_now['deductions']} रुपये कटौती नोट कर ली। "))
    if extras_now.get("bonus"):
        said.append((f"{extras_now['bonus']} rupaye bonus note kar liya. ", f"{extras_now['bonus']} रुपये बोनस नोट कर लिया। "))
    # a daily rate worked out from a monthly or weekly wage ("10,000 a month ≈ 385 a day") is kept for the next
    # question only: it is never said or shown as the worker's daily rate, which he may just have refused ("नहीं" to
    # "…रोज़ के क़रीब 385 रुपये?", then "10000" again); the monthly or weekly plan replaces it once the days are known
    split = "rate" in stored_now and (out["derivation"]["rate"].get("source") in ("per month", "per week"))
    # ...unless no plan will replace it: a weekly wage over dates that are not whole weeks (5-20 November) is paid by
    # the day, so the split is said aloud and shown, never first heard as "2500 रुपये रोज़" at the read-back
    weekly_by_day = None
    if split and out["derivation"]["rate"].get("source") == "per week" and "days" in session["facts"] \
            and not current_plan(session):
        wk = _latest([o for o in session["observations"] if o.get("per") == "week"], "rate")
        per = re.search(r"÷ (\d+(?:\.\d+)?) d", out["derivation"]["rate"].get("formula") or "")
        if wk and per:
            weekly_by_day = (round(derive._num(wk["value"])), derive._fmt(float(per.group(1))), stored_now["rate"])
            split = False
    for slot, v in stored_now.items():
        if slot == "rate" and weekly_by_day:
            w, d, r = weekly_by_day
            said.append((f"Theek hai, {w} hafte ke, hafte mein {d} din: roz ke {r}. ",
                         f"ठीक है, {w} हफ़्ते के, हफ़्ते में {d} दिन: रोज़ के {r}। "))
        elif not (slot == "rate" and split):
            said.append((f"Theek hai, {SLOT_HI[slot][0]} {v}. ", f"ठीक है, {v} {SLOT_HI[slot][1]}। "))
    line = prefix
    for x in said:
        line = _with(line, x)
    nxt = _ask_next(session, prefix=line)
    if split:
        session["rate_unshown"] = stored_now.pop("rate")
    return _reply(session, nxt, action="python_derived", facts=shown_facts(session),
                  qtype=f"ask_number:{SLOT_OF.get(session['state'], '')}",
                  **({"parsed": {"field": list(stored_now)[-1], "value": list(stored_now.values())[-1]}} if stored_now else {}))


def shown_facts(session):
    """The facts the page shows: without a daily rate that only splits a monthly or weekly wage for the next question
    (derive_turn sets it aside; the plan's amount replaces it once the days are known)."""
    f = dict(session["facts"])
    if session.get("rate_unshown") is not None and f.get("rate") == session["rate_unshown"] and not current_plan(session):
        f.pop("rate")
    return f


def _obs_number(o):
    for k in ("value", "days_per_week", "per_day"):
        if k in o:
            v = o[k]
            return derive._num(v.split("-")[-1]) if isinstance(v, str) else v
    return None


# ---------- validate: the rephrase guard and the acknowledgement rule, on every collecting turn ----------

def _similar(a, b):
    return difflib.SequenceMatcher(None, _norm(a), _norm(b)).ratio()


def _qtype(session, reply):
    if reply.get("qtype"):
        return reply["qtype"]
    if session.get("pyq") and reply.get("state") != CONFIRM:
        return "ask_" + session["pyq"]              # Python's month / weeks question before the read-back
    st = reply.get("state")
    if st == CONFIRM:
        return "readback"
    if reply.get("context") or reply.get("conflict") or reply.get("corrected"):
        return "clarify:context" if reply.get("context") else "clarify:conflict" if reply.get("conflict") else "ack"
    slot = SLOT_OF.get(st)
    return f"ask_number:{slot}" if slot else st.lower()


def _set_line(session, reply, line):
    shown, spoken = localise(session, line, None)[0]
    reply["agent_text"], reply["speak_text"] = shown, spoken
    session["last_agent_text"] = shown


ANGLES = ("angle", "example", "simpler")


def _question_only(line):
    """The LLM's own question without its own acknowledgement: "Aapki baat samajh mein aayi, …
    Kitne din kaam kiya?" -> "Kitne din kaam kiya?". The whole line when it asks nothing."""
    parts = re.split(r"(?<=[.?!।])\s+", (line or "").strip())
    asks = [i for i, p in enumerate(parts) if p.endswith("?")]
    return " ".join(parts[asks[-1]:]) if asks else line


_SLOT_ASKS = {"days": re.compile(r"kitne din|kitne dino|कितने दिन"),
              "rate": re.compile(r"\broz(ana)?\b[^?]*kit?n|mazdoori kitni|mazdoori kaise|ek din ke kitne|din ka kitna|"
                                 r"रोज़?[^?]*कितन|मज़दूरी कैसे"),
              "advance": re.compile(r"advance|एडवांस"),
              "payments": re.compile(r"kitne paise mile|kitna paisa mila|ab tak kitn|kitne rupaye mile|अब तक कितन")}


def _asks_many(line):
    """Slots asked in the line's question sentences: "kitne din kaam kiya aur roz kitna milta tha?" -> 2."""
    qs = " ".join(p for p in re.split(r"(?<=[.?!।])\s+", (line or "").lower()) if p.endswith("?"))
    return [k for k, rx in _SLOT_ASKS.items() if rx.search(qs)]


def _one_question(reply, state):
    """The LLM's statements, then Python's one question for this state (never two numbers at once)."""
    def keep(line):
        return " ".join(p for p in re.split(r"(?<=[.?!।])\s+", (line or "").strip()) if p and not p.endswith("?"))
    q = STATES[state]["question_hi"]
    shown, spoken = keep(reply["agent_text"]), keep(reply["speak_text"])
    return (_join((shown + " ", (spoken or shown) + " "), q) if shown else q)


def _post(session, text, reply, before_state, policy=False):
    """Every collecting reply passes here: one acknowledgement for context, never a near-repeat,
    and a rephrase changes the question's type, not only its words."""
    if before_state not in COLLECT and before_state not in (CONFIRM,):
        if session.get("pyq") and not reply.get("qtype") and reply.get("state") != CONFIRM:
            reply["qtype"] = session["last_question_type"] = "ask_" + session["pyq"]   # asked after the extras
        return reply
    prev = session["turns"][-1]["agent"] if session["turns"] else ""
    contexts = session.pop("_turn_context", None) or []
    st = reply.get("state")
    qtype = _qtype(session, reply)
    py_wait = reply.get("action") in ("side_question", "general_query", "empty_turn") and \
        str(session.get("last_question_type") or "").startswith(PY_ASKS)
    if py_wait:
        qtype = session["last_question_type"]        # Python's question is still the one waiting for an answer
    slot_state = st if st in SLOT_OF and not py_wait else None
    if policy and slot_state and not str(reply.get("action") or "").startswith("python_") and \
            len(_asks_many(reply["agent_text"])) > 1:
        _set_line(session, reply, _one_question(reply, st))
        session["turns"][-1]["guarded"] = "one question"
    if slot_state and st in STATES and session.get("language", "hi") in ("hi", "bho"):
        # "…52 din. Sahi hai?" then "…26 din. Sahi hai?" is a new number, not a repeat
        new_number = reply.get("action") == "confirm_derived" and \
            set(re.findall(r"\d+", reply["agent_text"])) != set(re.findall(r"\d+", prev))
        repeated = prev and not new_number and _similar(reply["agent_text"], prev) > 0.8 and \
            reply.get("action") != "python_conflict"    # the choice asked once more, after another number was kept
        same_type = reply.get("reasked") and qtype == session.get("last_question_type")
        if repeated or same_type:
            used = session.setdefault("angles_used", {}).setdefault(st, [])
            for kind in ANGLES:
                alt = STATES[st].get(kind)
                if alt and kind not in used and _similar(alt[0], prev) <= 0.8:
                    used.append(kind)
                    _set_line(session, reply, alt)
                    qtype = f"{kind}:{SLOT_OF[st]}"
                    session["turns"][-1]["guarded"] = "rephrase changed type" if same_type else "near-repeat"
                    break
    if contexts and before_state in COLLECT:
        ack = next((a for a in map(_ack_for, contexts) if a), None)
        lang = session.get("language", "hi")
        if ack and lang not in ("hi", "bho"):
            ack = localise(session, ack)[0]    # Fix 9: the acknowledgement in English, Marathi or Gujarati too
        already = any(m in reply["agent_text"].lower() for m in ACK_MARKERS) or (ack and ack[0].strip() in reply["agent_text"])
        if ack and not already and (lang in ("hi", "bho") or not __import__("lock").violates(ack[0], lang)):
            body = (reply["agent_text"], reply["speak_text"])
            if policy:            # the LLM acknowledged in its own words: one acknowledgement, Python's
                body = (_question_only(body[0]), _question_only(body[1]))
            _set_line(session, reply, _join(ack, body))
            session["turns"][-1]["ack_added"] = contexts[0].get("category")
    session["last_question_type"] = qtype
    reply["qtype"] = qtype
    if before_state in COLLECT:
        _sync_observations(session)
    session["transcript"].append({"worker": text, "agent": reply["agent_text"]})
    if session.get("derivation"):
        reply["derivation_all"] = {k: v["formula"] for k, v in session["derivation"].items()}
    return reply


def _pre(session, text, llm_observations, policy):
    state = session["state"]
    if state not in COLLECT or session.get("pending_conflict"):
        return None, state
    text = (text or "").strip()
    record_turn(session, text, state, action="derive")
    if policy:
        session["turn_count"] += 1
    reply = derive_turn(session, text, llm_observations)
    if reply is None:                 # the core records the turn itself
        ctx = session.get("_turn_context")
        session["turns"].pop()
        if policy:
            session["turn_count"] -= 1
        session["_turn_context"] = ctx
        return None, state
    return _post(session, text, reply, state), state


def emergency_step(session, text):
    """The emergency-advance intent: the worker asks for money now (a medical or family emergency), not
    for unpaid wages. Only the amount and the reason are asked; no days, no daily rate, no payments.
    Returns a reply, or None when the turn is not part of an emergency request."""
    import emergency
    state, text = session["state"], (text or "").strip()
    em = session.get("emergency")
    if em is None:
        found = emergency.detect(text)
        if not found or session["facts"] or state not in (START, ASK_DAYS, ASK_RATE):
            return None
        em = session["emergency"] = {"amount": None, "reason": None, "manager": None}
        session["intent"] = emergency.INTENT
    else:
        found = None
    if session.get("case") or state not in (START, ASK_DAYS, ASK_RATE, ASK_ADVANCE, ASK_PAYMENTS, CONFIRM):
        return None                                   # the three actions: the usual ASK_SEND handling
    lang = session.get("language", "hi")
    record_turn(session, text, state, action="emergency")
    if state == CONFIRM:
        yes = parse_yes_no(text)
        if yes is True:
            session["case"] = emergency.summary(em)
            session["case"]["breakdown"] = emergency.breakdown(session["case"], lang)
            _advance_to(session, ASK_SEND)
            ready = emergency.line(lang, "ready", em)
            choices = localise(session, CHOICES)[0]         # the action menu in the session language
            return _post(session, text, _reply(session, _join((ready[0] + " ", ready[1] + " "), choices),
                                               confirmed=True), state)
        if yes is False and emergency.amount_in(text) is None:
            em["amount"] = None
            _advance_to(session, ASK_DAYS)
            return _post(session, text, _reply(session, emergency.line(lang, "again", em)), state)
    found = found or {"amount": emergency.amount_in(text), "reason": emergency.reason_in(text),
                      "manager": emergency.manager_in(text)}
    for k in ("amount", "reason", "manager"):
        if found.get(k):
            em[k] = found[k]
    if not em["reason"] and em["amount"] and state in (ASK_DAYS, ASK_RATE) and session.get("_em_asked") == "reason" \
            and not found.get("amount"):
        em["reason"] = "urgent"                       # an answer to "what for?" that names no known reason
    if not em["amount"]:
        session["_em_asked"] = "amount"
        _advance_to(session, ASK_DAYS)
        return _post(session, text, _reply(session, emergency.line(lang, "ask_amount", em)), state)
    first_draft = not session.get("_em_drafted")
    session["_em_drafted"] = True                     # the WhatsApp request is drafted as soon as the amount is known
    ack = emergency.line(lang, "drafted", em) if first_draft and not em["reason"] else None
    if not em["reason"]:
        session["_em_asked"] = "reason"
        _advance_to(session, ASK_DAYS)
        q = emergency.line(lang, "ask_reason", em)
        return _post(session, text, _reply(session, _join((ack[0] + " ", ack[1] + " "), q) if ack else q,
                                           advance_draft=emergency.draft(em, lang),
                                           advance_draft_title=emergency.draft_title(lang)), state)
    _advance_to(session, CONFIRM)
    q = emergency.line(lang, "confirm", em)
    return _post(session, text, _reply(session, _join((ack[0] + " ", ack[1] + " "), q) if ack else q,
                                       advance_draft=emergency.draft(em, lang),
                                       advance_draft_title=emergency.draft_title(lang)), state)


EMPTY = {"en-mix": "I didn't catch that. Please say it again.", "hi-roman": "Kuch sunai nahi diya. Ek baar phir boliye.",
         "hi": "कुछ सुनाई नहीं दिया। एक बार फिर बोलिए।", "mr": "काही ऐकू आलं नाही. पुन्हा एकदा सांगा.",
         "gu": "કંઈ સંભળાયું નહીં. ફરી એક વાર કહો."}


_NOISE_WORDS = {"hmm", "hm", "hmmm", "uh", "um", "umm", "uhh", "err", "huh"}


def is_noise(text):
    """Nothing to read: empty, punctuation only ("?", "-", "..."), or a filler sound ("hmm", "uh")."""
    t = (text or "").strip().lower()
    return not re.sub(r"[\W_]+", "", t) or re.sub(r"[\W_]+", "", t) in _NOISE_WORDS


def empty_turn(session):
    """Fix 11: an empty turn: "please say it again" and the question that was pending; nothing changes."""
    lang, state = session.get("language", "hi"), session["state"]
    line = (EMPTY["hi-roman"], EMPTY["hi"]) if lang == "hi" else (EMPTY.get(lang, EMPTY["en-mix"]),) * 2
    ask = state if state in STATES and STATES[state].get("question_hi") else ASK_DAYS   # at the start: the first question
    q = localise(session, _py_pending(session) or STATES[ask]["question_hi"])[0]
    line = (f"{line[0]} {q[0]}", f"{line[1]} {q[1]}")
    record_turn(session, "", state, action="empty_turn")
    return _reply(session, line, action="empty_turn", intentional_repeat=True)


def attach_citations(session, text):
    """Before the reply: a message with a wage-dispute signal (unpaid, overtime, a cut, an advance, the minimum wage, a
    complaint, proof) gets the three closest sections of law on the frame. Other messages get none, and no search."""
    import rag
    session["citations"] = rag.for_message(text)


PY_ASKS = ("ask_week_days", "ask_extra_day", "ask_dates:", "ask_month_days_worked", "ask_work_month", "ask_ot_")


def _py_pending(session):
    """The question Python asked instead of assuming a number, when it is still unanswered (a side question or an
    empty turn came in between): restated as asked, never the state's generic question."""
    if session.get("pyq"):
        return dates_talk.question(session.get("language"), session["pyq"])
    if str(session.get("last_question_type") or "").startswith(PY_ASKS):
        return session.get("py_line")
    return None


def with_pending_question(session, line):
    """The line, then the question the worker has not answered yet, once and unchanged (none at the start)."""
    state = session["state"]
    ask = _py_pending(session) or STATES.get(state, {}).get("question_hi") or \
        (STATES[CONFIRM]["simpler"] if state == CONFIRM else None)
    if state == START or not ask:
        return line
    q = localise(session, ask)[0]
    return f"{line[0]} {q[0]}", f"{line[1]} {q[1]}"


BACK_TO_WAGE = {"hi": ("Theek hai, hisaab par lautte hain.", "ठीक है, हिसाब पर लौटते हैं।"),   # app.back_to_wage
                "en-mix": "All right, back to your wages.", "mr": "ठीक आहे, हिशोबाकडे परत जाऊ.",
                "gu": "ઠીક છે, હિસાબ પર પાછા જઈએ."}
# after a side answer ("2+2 = 4."), in place of the pending wage question (fuzz I13); the question still waits
BACK_TO_MONEY = {"hi": ("Jab tayyar hon, paison ka hisaab wahin se aage badhayenge.",
                        "जब तैयार हों, पैसों का हिसाब वहीं से आगे बढ़ाएँगे।"),
                 "en-mix": "Whenever you are ready, we will carry on with your money from where we were.",
                 "mr": "तयार असाल तेव्हा, पैशांचा हिशोब तिथूनच पुढे नेऊ.",
                 "gu": "તૈયાર હો ત્યારે, પૈસાનો હિસાબ ત્યાંથી જ આગળ વધારીશું."}


def general_step(session, text):
    """A general employment question ("can my employer cut my pay for coming late?"): one short answer in the
    session language and the offer to calculate or draft a message. The current step is not changed, so the
    worker can carry on with the sum at any time; nothing is asked twice."""
    import worker_help
    state = session["state"]
    if state in (ASK_SEND, SHOW_PREVIEW, DONE) and session.get("intent") != "advance_request":
        # after the result: a law question ("what is the law on overtime?") gets its checked, cited answer; an action
        # ("complaint draft banao", "kya complaint bhi bhej sakte hain?") is still an action and is never answered here
        key = worker_help.labour_question(text) or worker_help.topic(text)
        if not key or key == "other" or parse_actions(text) or any(o["type"] in FACT_TYPES for o in observe.extract(text)):
            return None
        text = (text or "").strip()
        record_turn(session, text, state, action="general_query")
        return _post(session, text, _reply(session, worker_help.plain_answer(session.get("language", "hi"), key),
                                           action="general_query"), state)
    if state not in (START, ASK_DAYS, ASK_RATE, ASK_ADVANCE, ASK_PAYMENTS, CONFIRM) or session.get("intent") == "advance_request":
        return None
    lang = session.get("language", "hi")
    side = worker_help.side_topic(text)
    labour = worker_help.labour_question(text)
    if state == CONFIRM and not side and not labour:
        return None                    # at the read-back only a side question is answered here; the rest is yes, no or a fix
    if side:
        # not about labour ("2+2", "who built you", "mera beta bimar hai", a joke): answer or decline in one line,
        # then the question that was pending, so the side question never lands in the wage flow
        line = worker_help.side_answer(lang, side)
        if line is None:
            return None
        waiting = session.get("last_question_type")
        # an off-topic question (a sum, who built you, the weather, a joke): never a wage question right after it;
        # empathy (family illness) and a hostile line keep the pending question
        offq = state != START and side[0] in ("calc", "identity", "offtopic")
        back = BACK_TO_MONEY.get(lang) if offq else None
        if back:     # fuzz I13: the answer, never a wage question right after it; the pending one still waits
            if not re.search(r"lautte|लौटते|back to|परत|પાછા", line[0] + line[1], re.I):
                b = back if isinstance(back, tuple) else (back, back)
                line = (f"{line[0]} {b[0]}", f"{line[1]} {b[1]}")
        elif not offq:
            line = with_pending_question(session, line)
        back = back or offq          # the beta languages: the answer alone (no line of ours to add in them)
        text = (text or "").strip()
        record_turn(session, text, state, action="side_question")
        reply = _post(session, text, _reply(session, line, action="side_question"), state)
        if back:
            session["last_question_type"] = waiting
            reply["qtype"] = "side_answer"
        return reply
    if labour and (session["facts"] or state != START):
        # in the middle of a hisaab: the checked answer, then the question that was pending, not the offer to start
        text = (text or "").strip()
        record_turn(session, text, state, action="general_query")
        line = with_pending_question(session, worker_help.plain_answer(lang, labour))
        return _post(session, text, _reply(session, line, action="general_query"), state)
    key = worker_help.topic(text) or labour
    if key is None or any(o["type"] in FACT_TYPES for o in observe.extract(text)):
        return None
    if not session["facts"]:
        session["intent"] = worker_help.INTENT
    text = (text or "").strip()
    record_turn(session, text, state, action="general_query")
    return _post(session, text, _reply(session, worker_help.answer(lang, key), action="general_query"), state)


def detect_escalation(text):
    """True when the worker asks for outside help: NGO, government, labour office or commissioner, union, legal aid,
    sarkari madad, a helpline number (escalate.WORDS, English, Hindi, Marathi, Gujarati; lowercased). Checked before any
    state's own handling (app.run_turn), so Stage Two opens from any state."""
    import escalate
    return escalate.matches(text)


_MENU_WORDS = re.compile(r"escalat|एस्केलेट|draft|drafat|ड्राफ़्ट|ड्राफ्ट|ड्राफ़्ट|मसौदा|masauda|message|मैसेज|save|सेव|teeno|tino|all three|तीनों|"
                         r"मसुदा|મુસદ્દો|ડ્રાફ્ટ", re.I)


def menu_pick(text):
    """True when the line picks from the action menu: two or more of its actions, or one named as the draft
    ("shikayat ka draft"); "shikayat karni hai" alone is a request for outside help."""
    acts = parse_actions(text)
    return bool(acts) and (len(acts) > 1 or bool(_MENU_WORDS.search(text or "")))


def escalation_applies(session, text):
    """detect_escalation, minus three lines that already have their own checked reply: a question about us or the
    labour office ("Are you a government app?", "Who is the labour commissioner?"), "shikayat" naming the complaint
    draft in the action menu, and "shikayat kaise karun?" (a law question)."""
    import escalate
    import worker_help
    if not detect_escalation(text):
        return False
    state = session["state"]
    if state in (STAGE_ONE_OFFERED, STAGE_TWO_OFFERED, STAGE_THREE_OFFERED):
        state = session.get("_before_ladder") or DONE       # the ladder answers as the state before it was offered
    if state in (ASK_SEND, SHOW_PREVIEW, DONE) and session.get("case"):
        # after the result (the action menu, or done): an escalation word opens Stage Two, never the menu again (fuzz
        # I8: "Are you a government app?" at the menu got the menu). Only a line that picks drafts from the menu
        # ("shikayat ka draft", "message aur shikayat") ticks them, as before.
        return not menu_pick(text)
    question = bool(worker_help._QUESTION.search(text or ""))
    if question and worker_help.fixed_answer(text):
        return False
    if escalate.only_complaint(text) and (question or (state == ASK_SEND and parse_actions(text))):
        return False
    return True


def dispatch(session, text, llm=False):
    """The one place that decides who takes a turn, in this order:
    1. an escalation word (detect_escalation): agentic.respond forced to offer_escalation -> ("escalate", out);
    2. with an LLM (llm=True and agentic.enabled()), on every turn: agentic.respond reads the frame, with the retrieved
       law and contacts as context, and decides. answer (the model's line, its sections checked against what was
       retrieved), answer_legal, answer_offtopic -> ("reply", reply), then wait for the worker; offer_escalation -> ("escalate",
       out); ask_slot, acknowledge_context, confirm_numbers, conclude -> ("continue", out): its context note goes into
       the frame and the existing wage path takes the turn;
    3. otherwise ("continue", None): the existing path (agent, policy, or these rules) unchanged.
    The rules path itself (step) is not changed by any of this; ?mode=scripted never reaches step 2."""
    import agentic
    import emergency
    lang, state = session.get("language", "hi"), session["state"]
    if escalation_applies(session, text):
        return "escalate", agentic.respond(agentic_frame(session), session["turns"], text, lang,
                                           force="offer_escalation", session=session)
    if detect_legal(session, text):
        reply = route_step(session, text)            # medical leave and the like: the checked answer with its section
        if reply is not None:
            return "reply", reply
    if not session["facts"] and not session.get("emergency") and emergency.detect(text):
        return "continue", None                      # "₹2,000 advance chahiye": Python's advance request and its draft
    if llm and state == ASK_SEND and menu_pick(text):
        return "continue", None              # action menu: Python ticks the boxes, never the LLM (which was
                                              # calling the word "complaint" an escalation and skipping the save)
    if not (llm and agentic.enabled() and state in COLLECT + (CONFIRM, ASK_SEND, DONE)):
        return "continue", None              # no model, or a Python-only step (follow-up, extras)
    out = agentic.respond(agentic_frame(session), session["turns"], text, lang, session=session)
    if out is None:
        return "continue", None
    session["agentic_turn"] = out["action"]
    if out["context_note"]:
        _note(session, out["context_note"])
    cut = out["slots_update"].get("deduction")
    if cut and not (session.get("extras") or {}).get("deductions"):
        session.setdefault("extras", {})["deductions"] = cut     # a cut the worker said ("cutting ₹500"): Python adds it up
    if out["action"] == "offer_escalation":
        return "escalate", out
    if out["action"] in ("answer", "answer_legal", "answer_offtopic"):
        record_turn(session, text, state, action=f"agentic_{out['action']}")
        if out["action"] in ("answer", "answer_legal"):
            session["citations"] = list({(h["act"], h["section"]): h for h in reversed(out["citations"])}.values())[::-1]
        line = (out["agent_text"], out.get("speak_text") or out["agent_text"])
        if not session["facts"] and state == START:
            session["pending_return"] = "money"           # "haan" next: the first wage question (route_step)
        return "reply", _reply(session, line, action=f"agentic_{out['action']}", line_lang=lang,
                               agentic=out["action"], intentional_repeat=True)
    return "continue", out


def detect_legal(session, text):
    """Medical leave, sick leave, the emergency fund (router.medical) before any days or rate: a law question, answered
    with the checked text and its section on every path, never by the model's own words."""
    import router
    return router.medical(text) and state_collecting(session) and not {"days", "rate"} & set(session["facts"])


def state_collecting(session):
    return session["state"] in COLLECT


# "the manager is not giving me the money" with nothing else yet: the contacts and a complaint draft are shown with
# the first wage question (escalate.py), so he has them whether or not the sum is finished
_UNPAID = re.compile(r"not (?:giving|paying)|(?:won'?t|will not|doesn'?t|does not|didn'?t|did not) pay|is not paying|"
                     r"hasn'?t paid|has not paid|not paid|unpaid|(?:nahi|nahin) (?:de raha|de rahe|deta|diya|diye|di|mila|mile)|"
                     r"नहीं (?:दे रहा|दे रहे|दिया|दिए|मिला|मिले)|पैसे नहीं|देत नाही|दिले नाहीत|મળ્યા નથી|આપતો નથી|આપ્યા નથી", re.I)


def detect_unpaid(session, text):
    import observe
    from hinglish_numbers import parse_amounts
    t = text or ""
    if session["facts"] or session["state"] != START or not _UNPAID.search(t) or re.search(r"\d", t):
        return False
    return not parse_amounts(t) and not [o for o in observe.extract(t) if o.get("type") != "context"]


def agentic_frame(session):
    import agent_llm
    return agent_llm.frame(session)


def routed(session, text):
    """The router's label for this turn, or None when it does not apply: only on the opening turn, before any wage slot
    is filled, outside an emergency request (router.py). Later side lines keep general_step's one-line answer."""
    import router
    if router.medical(text) and session["state"] in COLLECT and not {"days", "rate"} & set(session["facts"]):
        return "legal"     # medical leave or the emergency fund, before any wage number: the law answer, not an advance
    if session["facts"] or session.get("emergency") or session["state"] != START \
            or session.get("intent") not in (None, "wage_dispute"):
        return None
    return router.classify(text)


SAVE_WORDS = re.compile(r"\b(?:save|sev|rakh(?:o|iye|na)?|note)\b|सेव|रख|नोट|सेव्ह|સેવ", re.I)
NOTE_OFFER = {"hi": ("Chahein to is baat ko note ki tarah save kar sakte hain: 'save' boliye.",
                     "चाहें तो इस बात को नोट की तरह सेव कर सकते हैं: 'सेव' बोलिए।"),
              "en-mix": "If you like, I can save this as a note: say 'save'.",
              "mr": "हवं असल्यास हे नोट म्हणून सेव्ह करू शकतो: 'सेव्ह' म्हणा.", "gu": "ઇચ્છો તો આ વાત નોંધ તરીકે સેવ કરી શકું: 'સેવ' બોલો.",
              "bn": "চাইলে এটা নোট হিসেবে সেভ করতে পারি: 'save' বলুন।", "kn": "ಬೇಕಾದರೆ ಇದನ್ನು ನೋಟ್ ಆಗಿ ಸೇವ್ ಮಾಡಬಹುದು: 'save' ಎನ್ನಿ.",
              "pa": "ਚਾਹੋ ਤਾਂ ਇਹ ਗੱਲ ਨੋਟ ਵਜੋਂ ਸੇਵ ਕਰ ਸਕਦੇ ਹਾਂ: 'save' ਕਹੋ।", "ta": "வேண்டுமானால் இதைக் குறிப்பாக சேமிக்கலாம்: 'save' சொல்லுங்கள்.",
              "te": "కావాలంటే దీన్ని నోట్‌గా సేవ్ చేయగలను: 'save' అనండి."}
NOTE_SAVED = {"hi": ("Note save ho gaya. Yeh ek hafte tak 'Mere case' mein dikhega.", "नोट सेव हो गया। यह एक हफ़्ते तक 'मेरे केस' में दिखेगा।"),
              "en-mix": "Saved as a note. It stays under 'My cases' for a week.",
              "mr": "नोट सेव्ह झाली. ती एक आठवडा 'माझे केस' मध्ये दिसेल.", "gu": "નોંધ સેવ થઈ. તે એક અઠવાડિયા સુધી 'મારા કેસ'માં દેખાશે.",
              "bn": "নোট সেভ হয়েছে। এক সপ্তাহ 'আমার কেস'-এ থাকবে।", "kn": "ನೋಟ್ ಸೇವ್ ಆಯಿತು. ಒಂದು ವಾರ 'ನನ್ನ ಕೇಸ್'ನಲ್ಲಿ ಇರುತ್ತದೆ.",
              "pa": "ਨੋਟ ਸੇਵ ਹੋ ਗਿਆ। ਇਹ ਇੱਕ ਹਫ਼ਤਾ 'ਮੇਰੇ ਕੇਸ' ਵਿੱਚ ਰਹੇਗਾ।", "ta": "குறிப்பு சேமிக்கப்பட்டது. ஒரு வாரம் 'என் கேஸ்கள்' பகுதியில் இருக்கும்.",
              "te": "నోట్ సేవ్ అయింది. ఒక వారం 'నా కేసులు'లో ఉంటుంది."}


def _fixed(table, lang):
    v = table.get(lang) or table["en-mix"]
    return v if isinstance(v, tuple) else (v, v)


def route_step(session, text):
    """A first line that is not about unpaid wages: a labour-law question gets the curated answer with its section, an
    off-topic line gets the sum, who we are, or a polite no; both end with "shall we talk about the money?". The reply
    to that ("haan" -> the first wage question; "nahi" -> thanks and the offer to save a note) is handled here too.
    Returns a reply, or None for the wage flow. Never calls the LLM."""
    import router
    lang, state, raw = session.get("language", "hi"), session["state"], (text or "").strip()
    pending = session.pop("pending_return", None)
    if pending and not session["facts"] and state == START:
        if pending == "note" and SAVE_WORDS.search(raw):
            session["note"] = session.get("routed_question") or ""
            record_turn(session, raw, state, action="note_saved")
            return _post(session, raw, _reply(session, _fixed(NOTE_SAVED, lang), action="note_saved", line_lang=lang), state)
        yes = parse_yes_no(raw) if not observe.extract(raw) else None
        if yes is True:
            _advance_to(session, ASK_DAYS)
            record_turn(session, raw, state, action="route_return")
            q = localise(session, STATES[ASK_DAYS]["question_hi"])[0]
            return _post(session, raw, _reply(session, q, action="route_return"), state)
        if yes is False and pending != "note":
            session["pending_return"] = "note"
            record_turn(session, raw, state, action="route_decline")
            line = router.line("no_thanks", lang)
            offer = _fixed(NOTE_OFFER, lang)
            return _post(session, raw, _reply(session, (f"{line[0]} {offer[0]}", f"{line[1]} {offer[1]}"),
                                              action="route_decline", line_lang=lang), state)
    label = routed(session, raw)
    if label not in ("legal", "offtopic"):
        return None
    if label == "legal":
        import worker_help                                  # "I want medical leave": "Paise ka hisaab karein?"; a
        medical = router.medical(raw)                       # question about leave keeps the usual return line
        if medical and worker_help._QUESTION.search(raw):
            medical = None
        line, hits = router.legal(raw, lang, close="hisaab" if medical else "not_wage")
        session["citations"] = list({(h["act"], h["section"]): h for h in reversed(hits)}.values())[::-1]   # one per section
        session["routed_question"] = raw + (f" ({hits[0]['citation']})" if hits else "")
        action = "legal_qa"
        if router.medical(raw):
            _note(session, "Asked about medical leave")      # kept with the case if a wage request follows
    else:
        line, kind = router.offtopic(raw, lang)
        session["citations"] = []
        session["routed_question"] = raw
        action = f"offtopic_{kind}"
    session["pending_return"] = "money"
    record_turn(session, raw, state, action=action)
    return _post(session, raw, _reply(session, line, action=action, routed=label, line_lang=lang), state)


def danger_step(session, text):
    """Someone is hurt or in danger now (danger.py): stop the wage flow, name 112 / 108, offer to save the case.
    No number is calculated. The state stays where it was, so the case can be finished later."""
    import danger
    return danger_reply(session, text) if danger.detect(text) else None


def danger_reply(session, text):
    """The checked 112 / 108 line in the session language. Also used when the live agent flags danger in words the
    patterns do not know (respond danger=true): the agent never writes an emergency line itself."""
    import danger
    state, text = session["state"], (text or "").strip()
    record_turn(session, text, state, action="danger")
    session["danger"] = True
    _note(session, "Said someone was hurt or in danger; told to call 112 / 108")
    return _reply(session, danger.line(session.get("language", "hi")), action="danger", intentional_repeat=True)


BARE_RATE = {"hi": ("{n} rupaye: yeh ek din ki mazdoori hai? Haan ya nahi boliye.", "{n} रुपये: यह एक दिन की मज़दूरी है? हाँ या नहीं बोलिए।"),
             "en-mix": ("{n} rupees: is that the pay for one day? Please say yes or no.",) * 2,
             "mr": ("{n} रुपये: ही एका दिवसाची मजुरी आहे का? हो किंवा नाही सांगा.",) * 2,
             "gu": ("{n} રૂપિયા: આ એક દિવસની મજૂરી છે? હા કે ના કહો.",) * 2}
GUESS_DAYS = 6                                          # one working week
DAYS_GUESS = {"hi": ("Theek hai. Andaaze se ek hafte ke {n} din maan loon? Yeh sirf andaaza hai, baad mein badal sakte hain. Haan ya nahi boliye.",
                     "ठीक है। अंदाज़े से एक हफ़्ते के {n} दिन मान लूँ? यह सिर्फ़ अंदाज़ा है, बाद में बदल सकते हैं। हाँ या नहीं बोलिए।"),
              "en-mix": ("All right. Shall I assume {n} days, one working week? It is only an estimate and you can change it later. Please say yes or no.",) * 2,
              "mr": ("ठीक आहे. अंदाजे एका आठवड्याचे {n} दिवस धरू का? हा फक्त अंदाज आहे, नंतर बदलू शकता. हो किंवा नाही सांगा.",) * 2,
              "gu": ("ઠીક છે. અંદાજે એક અઠવાડિયાના {n} દિવસ ગણું? આ ફક્ત અંદાજ છે, પછી બદલી શકો. હા કે ના કહો.",) * 2}
_WONT_SAY = re.compile(unicodedata.normalize("NFC",
    r"\b(?:pata|yaad|maloom) (?:nahi|nahin|nai)\b|\bnahi (?:pata|yaad|maloom|bata\w*|bol\w*)\b|\bdon'?t (?:know|remember|want to (?:say|tell))\b|"
    r"\bno idea\b|\bnot sure\b|\bwon'?t (?:say|tell)\b|\bwill not (?:say|tell)\b|\b(?:can't|cannot) remember\b|"
    r"(?:पता|याद|मालूम) (?:नहीं|नही)|नहीं (?:पता|याद|बता)|माहीत नाही|माहित नाही|आठवत नाही|सांगणार नाही|ખબર નથી|યાદ નથી|નહીં કહું"), re.I)


def offer_guess(session, text):
    """Two dead ends at the start, answered with a number to say yes or no to; never stored without the yes.
    A bare "700" as the first answer: is it one day's pay? Days refused or forgotten three times: one working week,
    said to be an estimate."""
    lang, state, t = session.get("language", "hi"), session["state"], (text or "").strip()
    if state == START and not session["facts"] and not session.get("pending_derived"):
        m = re.fullmatch(r"(?:₹|rs\.?)?\s*(\d{3,4})\s*(?:rs\.?|rupees?|rupaye|रुपये|રૂપિયા)?\s*[.!।]?", t, re.I)
        if m and 100 <= int(m.group(1)) <= 5000:
            n = int(m.group(1))
            record_turn(session, t, state)
            session["pending_derived"] = {"slot": "rate", "value": n, "formula": "a bare first number"}
            session["state"] = ASK_RATE
            return _reply(session, tuple(x.format(n=n) for x in BARE_RATE.get(lang, BARE_RATE["en-mix"])), action="python_derived",
                          qtype="confirm_derived:rate")
    if state in (START, ASK_DAYS) and "days" not in session["facts"] and not session.get("pending_derived") and _WONT_SAY.search(t) \
            and not parse_amounts(t):
        session["days_refused"] = session.get("days_refused", 0) + 1
        if session["days_refused"] >= 3 and not session.get("days_guessed"):
            session["days_guessed"] = True              # offered once
            record_turn(session, t, state)
            session["pending_derived"] = {"slot": "days", "value": GUESS_DAYS, "formula": "an estimate: one working week"}
            session["state"] = ASK_DAYS
            _note(session, f"Days are an estimate ({GUESS_DAYS}, one working week); the worker did not give a number")
            return _reply(session, tuple(x.format(n=GUESS_DAYS) for x in DAYS_GUESS.get(lang, DAYS_GUESS["en-mix"])), action="python_derived",
                          qtype="confirm_derived:days")
    return None


def step(session, text, extract):
    """One worker turn on the rules path. `extract(field, question, text)` -> {"field", "value", "confidence"}."""
    dg = danger_step(session, text)              # safety first, before any number is read
    if dg is not None:
        return dg
    rt = route_step(session, text)               # a law question or an off-topic first line (router.py)
    if rt is not None:
        return rt
    em = emergency_step(session, text)
    if em is not None:
        return em
    gq = general_step(session, text)
    if gq is not None:
        return gq
    guess = offer_guess(session, text)
    if guess is not None:
        return guess
    reply, state = _pre(session, text, None, policy=False)
    if reply is not None:
        return reply
    return _post(session, (text or "").strip(), _step_core(session, text, extract), state)


def step_policy(session, text, decision):
    """One worker turn driven by the LLM dialogue policy (see _step_policy_core); observations it
    tagged go through derive.py first."""
    retry = session.pop("mirror_retry", None)
    reply, state = _pre(session, text, decision.get("observations") or [], policy=True)
    if reply is None:
        reply = _post(session, (text or "").strip(), _step_policy_core(session, text, decision), state, policy=True)
    if retry and session["turns"]:
        session["turns"][-1]["mirror_retry"] = retry
    return reply


# ---------- Phase 67: one repeat guard for every path (agent, LLM policy, rules fallback) ----------

REPEAT_SORRY = ("Maaf kijiye, shayad main theek se samjha nahi. ", "माफ़ कीजिए, शायद मैं ठीक से समझा नहीं। ")
REPEAT_EXAMPLE = ("Ek baar poori baat number ke saath boliye, jaise: 7 ghante overtime, 500 rupaye ghanta.",
                  "एक बार पूरी बात नंबर के साथ बोलिए, जैसे: 7 घंटे ओवरटाइम, 500 रुपये घंटा।")


def _plain(line):
    return re.sub(r"[^\w\s]", " ", _norm(line or "")).split()


def same_question(a, b):
    """True when line `a` asks the same question as line `b` (whitespace, punctuation and case
    ignored; near-identical wording counts)."""
    la, lb = _plain(a), _plain(b)
    if not la or not lb:
        return False
    if set(re.findall(r"\d+", (a or "").replace(",", ""))) != set(re.findall(r"\d+", (b or "").replace(",", ""))):
        return False                                  # new numbers ("about 20 days" after "about 22") are new information
    if difflib.SequenceMatcher(None, " ".join(la), " ".join(lb)).ratio() > 0.9:
        return True                                   # the whole line again
    qa, qb = _plain(_question_of(a or "")), _plain(_question_of(b or ""))
    if len(qa) < 4 or len(qb) < 4:
        return False                                  # "Sahi hai?" alone is not the same question
    return qa == qb or difflib.SequenceMatcher(None, " ".join(qa), " ".join(qb)).ratio() > 0.9


def guard_repeat(session, reply, source):
    """Called on every reply, whichever path wrote it. If it asks the question the agent asked just
    before (an LLM line then a rules line, or the other way round), the second one is replaced by a
    different way of asking, so the worker never hears the same question twice in a row.
    A read-back with changed numbers is not a repeat (its words differ)."""
    if reply.get("action") in ("side_question", "general_query") or reply.pop("intentional_repeat", False):
        return reply     # an answer to a side question (or one deliberate re-ask), then the question again: not a loop
    turns = session.get("turns") or []
    prev = turns[-1].get("agent") if turns and turns[-1].get("worker") is not None else None
    # the shown line may be Roman and the earlier one Devanagari (or the reverse): compare both forms
    if not prev or not (same_question(reply.get("agent_text"), prev) or same_question(reply.get("speak_text"), prev)):
        # fuzz I1: nor the reply before that, word for word ("How was the wage fixed…?", then an answer that only
        # stored a detail, then the same line again)
        before = turns[-2].get("agent") if len(turns) > 1 else None
        if not before or _norm(reply.get("agent_text") or "") not in (_norm(before), _norm(prev or "")) and \
                _norm(reply.get("speak_text") or "") not in (_norm(before), _norm(prev or "")):
            return reply
        prev = before
    state = reply.get("state") or session.get("state")
    st = STATES.get(state, {})
    options = [st.get(k) for k in ("example", "simpler", "question_hi") if st.get(k)]
    if state == ASK_EXTRAS:
        options = [EXTRAS_SIMPLER] + options
    options.append(_join(REPEAT_SORRY, REPEAT_EXAMPLE))
    alt = next((o for o in options if not same_question(o[0], prev) and not same_question(o[1], prev)
                and _norm(o[0]) != _norm(reply["agent_text"])), None)
    line, lang = localise(session, alt)
    reply["agent_text"], reply["speak_text"] = line
    reply["line_lang"] = lang
    session["last_agent_text"] = line[0]
    turns[-1]["guarded"] = f"cross-path repeat ({source})"
    reply["repeat_suppressed"] = True
    return reply
