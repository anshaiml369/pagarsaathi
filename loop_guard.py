"""The repeat guard for the tool loop (AGENT_LOOP=1). Python only: no model call, no prompt change.

Every loop reply is compared with the loop's last two lines (difflib ratio > 0.85 = a repeat). A repeat is never shown:
  - the worker asked for an action (WhatsApp, complaint, save, helpline / government / NGO): the action runs here;
  - the worker gave a fact (a number, a date, yes / no): calculate() runs; if it refuses, the missing facts are named;
  - otherwise: the three-way menu (hisaab / shikayat / NGO), tappable.
The same recovery twice in a row becomes the menu. A recovery never says the calculation is done unless it is.
"""
import difflib
import re

THRESHOLD = 0.85

_ACTIONS = (
    ("message", re.compile(r"whats\s*app|\bwa\b|message|msg|मैसेज|संदेश|व्हाट्स", re.I)),
    ("complaint", re.compile(r"complain|shikayat|shikaayat|शिकायत|तक्रार|ફરિયાદ", re.I)),
    ("save", re.compile(r"\bsave\b|record|सेव|सहेज", re.I)),
    ("contacts", re.compile(r"help\s*line|government|sarkar|sarkaar|सरकार|\bngo\b|contact|labour office|commissioner|"
                            r"number|नंबर|हेल्पलाइन|संपर्क", re.I)),
)
_FACT = re.compile(r"\d|[०-९]|\b(haan|han|ha|nahi|nahin|na|yes|no|nothing|zero|kuch nahi|advance|received|mila|"
                   r"din|days?|week|month|hafte|mahina|roz|daily)\b|हाँ|हां|नहीं|कुछ नहीं|मिला|दिन|हफ्ते|महीने", re.I)

LINES = {
    "act": {"hi": "समझ गया। मैं आपके लिए {what} तैयार करता हूँ।",
            "mr": "समजलं. मी तुमच्यासाठी {what} तयार करतो.",
            "en-mix": "Understood. I am preparing the {what} for you."},
    "what": {"hi": {"message": "व्हाट्सऐप मैसेज", "complaint": "शिकायत का ड्राफ़्ट", "save": "केस सेव",
                    "contacts": "हेल्पलाइन नंबर"},
             "mr": {"message": "व्हॉट्सॲप मेसेज", "complaint": "तक्रारीचा मसुदा", "save": "केस सेव",
                    "contacts": "हेल्पलाइन नंबर"},
             "en-mix": {"message": "WhatsApp message", "complaint": "complaint draft", "save": "saved case",
                        "contacts": "helpline numbers"}},
    "fact": {"hi": "ठीक है, मैंने यह नोट कर लिया। अब हिसाब करता हूँ।",
             "mr": "ठीक आहे, मी हे नोंदवलं. आता हिशोब करतो.",
             "en-mix": "All right, I have noted that. Now I will work out the amount."},
    "need": {"hi": "हिसाब के लिए मुझे {miss} चाहिए। बताइए।",
             "mr": "हिशोबासाठी मला {miss} हवं आहे. सांगा.",
             "en-mix": "To work out the amount I need: {miss}. Please tell me."},
    "owed": {"hi": "कुल कमाई ₹{earned}, मिला ₹{received}, बाकी ₹{outstanding}।",
             "mr": "एकूण कमाई ₹{earned}, मिळाले ₹{received}, बाकी ₹{outstanding}.",
             "en-mix": "Earned ₹{earned}, received ₹{received}, outstanding ₹{outstanding}."},
    "menu": {"hi": "मैं आपकी बात समझ रहा हूँ। बताइए — पैसे का हिसाब, शिकायत, या NGO की मदद?",
             "mr": "मी तुमचं म्हणणं समजतोय. सांगा — पैशांचा हिशोब, तक्रार, की NGO ची मदत?",
             "en-mix": "I understand. Tell me: work out the money, a complaint, or help from an NGO?"},
}
MISSING = {
    "hi": {"rate": "मज़दूरी की दर", "rate_unit": "दर रोज़ की, हफ्ते की या महीने की", "advance": "एडवांस (नहीं तो 'नहीं')",
           "payments": "अब तक कितना मिला", "days": "कितने दिन काम किया", "days_per_week": "हफ्ते में कितने दिन"},
    "mr": {"rate": "मजुरीचा दर", "rate_unit": "दर रोजचा, आठवड्याचा की महिन्याचा", "advance": "ॲडव्हान्स (नसेल तर 'नाही')",
           "payments": "आतापर्यंत किती मिळाले", "days": "किती दिवस काम केलं", "days_per_week": "आठवड्यात किती दिवस"},
    "en-mix": {"rate": "the wage rate", "rate_unit": "whether it is per day, week or month", "advance": "any advance (or 'no')",
               "payments": "how much you have received", "days": "how many days you worked", "days_per_week": "days in a normal week"},
}


def _lang(session):
    lang = session.get("language", "hi")
    return lang if lang in ("hi", "mr") else "en-mix"


def is_repeat(line, previous):
    a = (line or "").strip().lower()
    return bool(a) and any(difflib.SequenceMatcher(None, a, (p or "").strip().lower()).ratio() > THRESHOLD
                           for p in previous if p)


def intent(text):
    return next((k for k, rx in _ACTIONS if rx.search(text or "")), None)


def _money(n):
    return f"{int(n):,}" if float(n).is_integer() else f"{n:,}"


def _calculate(session, lang):
    """calculate(); the outstanding line if it worked, the missing facts if not. Never claims a result it has not."""
    import agent_loop
    L = agent_loop.loop(session)
    if not L.get("calculated"):
        r = agent_loop.calculate(session)
        if not r.get("ok"):
            names = MISSING[lang]
            miss = ", ".join(names.get(m, m) for m in r.get("missing") or []) or names["payments"]
            return False, LINES["need"][lang].format(miss=miss)
    case = session["case"]
    return True, LINES["owed"][lang].format(earned=_money(case["expected"]), received=_money(case["received"]),
                                            outstanding=_money(case["outstanding"]))


def _menu(session, out, lang):
    import escalate
    _, options = escalate.menu(session.get("language", "hi"))
    session["path_menu"] = True                  # a tap or a spoken choice is read as the menu answer
    out.update(agent_text=LINES["menu"][lang], options=options, action="path_menu")
    return "menu"


def check(session, text, out):
    """Called on every loop reply (app.py). Returns the reply, with a repeat replaced by a recovery."""
    import agent_loop
    L = agent_loop.loop(session)
    lang = _lang(session)
    wanted = intent(text)
    if wanted == "message" and out.get("whatsapp_url"):
        out["actions_checked"] = ["message"]     # ticks the message box on the page
    previous = L["said"][-3:-1]                  # the loop's two lines before this one
    if not is_repeat(out.get("agent_text"), previous):
        L["guard_last"] = None
        return out
    kind = None
    if wanted and L.get("guard_last") == "act:" + wanted:   # the same recovery again: the menu instead
        kind = _menu(session, out, lang)
    elif wanted:
        lines = [LINES["act"][lang].format(what=LINES["what"][lang][wanted])]
        if wanted == "contacts":
            r = agent_loop.search_law(session, text, "contacts", "")
            out["contacts"] = r["contacts"]
            lines.append(" · ".join(f"{c.get('name', '')}: {c.get('phone', '')}".strip(": ") for c in r["contacts"]))
        else:
            ok, line = _calculate(session, lang)
            if not ok:
                lines = [line]
            else:
                tool = {"message": agent_loop.send_whatsapp, "complaint": agent_loop.draft_complaint,
                        "save": agent_loop.save_case}[wanted]
                tool(session)
                lines.append(line)
                for k in ("whatsapp_url", "reference_id", "complaint"):
                    if L.get(k):
                        out[k] = L[k]
                if L.get("complaint"):
                    out["escalation_draft"] = L["complaint"]
                out["actions_checked"] = [wanted]
                out["case"], out["case_data"] = session.get("case"), session.get("case")
        out["agent_text"], kind = " ".join(lines), "act:" + wanted
    elif _FACT.search(text or ""):
        ok, line = _calculate(session, lang)
        out["agent_text"] = (LINES["fact"][lang] + " " + line) if ok else line
        if ok:
            out["case"], out["case_data"] = session.get("case"), session.get("case")
        kind = "fact"
    else:
        kind = _menu(session, out, lang)
    if kind != "menu" and kind == L.get("guard_last"):
        kind = _menu(session, out, lang)
    out["speak_text"] = out["agent_text"]
    out["state"] = session["state"]
    L["said"][-1] = session["last_agent_text"] = out["agent_text"]
    L["guard_last"] = kind
    L.setdefault("guarded", 0)
    L["guarded"] += 1
    if session["turns"]:
        session["turns"][-1]["guarded"] = "loop repeat: " + kind
    L["messages"].append({"role": "assistant", "content": "(said instead) " + out["agent_text"]})
    return out
