"""The worker asks for outside help, or the agent is about to ask the same thing a third time.

1. Escalation words ("I want to contact the NGO", "government se baat karni hai"), found by
   conversation.detect_escalation, open Stage Two from any state: the opening, mid-flow, the action menu, DONE, the
   edit panel, even before the wage is worked out. With a saved case it is the ladder's own Stage
   Two (ladder.py). Without one, the same contacts and a complaint draft built from the facts collected so far, with a
   note that the calculation is not finished.
2. The two-strike rule: after two re-asks in the same state with nothing new, the third reply is not the question again
   but a three-way choice: the wage calculation, a complaint, or NGO help (tappable, and understood by voice).

No LLM: fixed lines in nine languages (bn, kn, pa, ta, te written by the build, no native review).
"""
import re
import unicodedata

N = lambda s: unicodedata.normalize("NFC", s or "")  # noqa: E731

# ---------- the words, per language (conversation.detect_escalation matches them in any state) ----------
WORDS = {
    "en": ["ngo", "government", "govt", "sarkari", "labour office", "labor office", "labour commissioner",
           "labor commissioner", "contact", "escalate", "complain to", "union", "legal aid", "help me", "sarkari madad"],
    "hi": ["sarkari", "sarakar", "sarkar", "sarkaar", "ngo", "union", "madad", "shikayat", "thana", "adhikari",
           "kaamgar aayukt", "kamgar ayukt", "सरकारी", "सरकार", "एनजीओ", "यूनियन", "मदद", "शिकायत", "थाना", "अधिकारी",
           "कामगार आयुक्त"],
    "mr": ["सरकारी", "एनजीओ", "मदत", "तक्रार", "कामगार आयुक्त", "युनियन", "madat", "takrar"],
    "gu": ["સરકારી", "એનજીઓ", "મદદ", "ફરિયાદ", "યુનિયન", "fariyad"],
}
# 1800 as a helpline number, not a wage: "1800-833-9020", "1800 pe call" match; "1800 rupaye mile" does not. (The
# other number in the brief is the old line that tests/test_helpline.py keeps out of every app file, so it is not here.)
HELPLINE_RX = re.compile(r"\b1800(?:[\s-]?\d{3}[\s-]?\d{4}|\s*(?:pe|par|per|number|helpline|call|par call|pe call|ko))\b", re.I)
WORDS_RX = re.compile("|".join(rf"\b{re.escape(w)}\b" if w.isascii() else re.escape(w) for w in
                               sorted({N(w.lower()) for ws in WORDS.values() for w in ws}, key=len, reverse=True)), re.I)
# "madad ke liye dhanyavaad" is thanks, not a request
_THANKS = re.compile(r"thank|thanks|dhanyavaad|dhanyawad|shukriya|धन्यवाद|शुक्रिया|આભાર", re.I)


def counts():
    """Escalation words per language (the 1800 helpline number counted under English and Hindi)."""
    return {k: len(v) + (1 if k in ("en", "hi") else 0) for k, v in WORDS.items()}


# "shikayat" (or "escalate karo") alone is also the complaint draft in the action menu, and "shikayat kaise karun?" is a law question
COMPLAINT_ONLY = {"escalate", "shikayat", "शिकायत", "takrar", "तक्रार", "fariyad", "ફરિયાદ", "complain to"}


def only_complaint(text):
    """True when the only escalation words in the line are the complaint ones."""
    t = N((text or "").lower())
    found = {m.group(0).lower() for m in WORDS_RX.finditer(t)}
    return bool(found) and found <= {N(w) for w in COMPLAINT_ONLY} and not HELPLINE_RX.search(t)


def matches(text):
    t = N((text or "").lower())
    return bool(t) and bool(WORDS_RX.search(t) or HELPLINE_RX.search(t)) and not _THANKS.search(t)


# ---------- the lines ----------
UNDERSTOOD = {"hi": ("Samajh gaya. Aapko NGO ya sarkari madad chahiye. Neeche dekhiye.",
                     "समझ गया। आपको एनजीओ या सरकारी मदद चाहिए। नीचे देखिए।"),
              "en-mix": "Understood. You want NGO or government help. Here it is.",
              "mr": "समजलं. तुम्हाला संस्था किंवा सरकारी मदत हवी आहे. खाली पाहा.",
              "gu": "સમજાયું. તમને સંસ્થા કે સરકારી મદદ જોઈએ છે. નીચે જુઓ.",
              "bn": "বুঝেছি। আপনার সংস্থা বা সরকারি সাহায্য দরকার। নিচে দেখুন।",
              "kn": "ಅರ್ಥವಾಯಿತು. ನಿಮಗೆ ಸಂಸ್ಥೆ ಅಥವಾ ಸರ್ಕಾರಿ ಸಹಾಯ ಬೇಕು. ಕೆಳಗೆ ನೋಡಿ.",
              "pa": "ਸਮਝ ਗਿਆ। ਤੁਹਾਨੂੰ ਸੰਸਥਾ ਜਾਂ ਸਰਕਾਰੀ ਮਦਦ ਚਾਹੀਦੀ ਹੈ। ਹੇਠਾਂ ਵੇਖੋ।",
              "ta": "புரிந்தது. உங்களுக்கு அமைப்பு அல்லது அரசு உதவி வேண்டும். கீழே பாருங்கள்.",
              "te": "అర్థమైంది. మీకు సంస్థ లేదా ప్రభుత్వ సహాయం కావాలి. కింద చూడండి."}
INCOMPLETE = {"hi": ("Hisaab adhura hai, par shikayat ke liye contact upar hain.", "हिसाब अधूरा है, पर शिकायत के लिए संपर्क ऊपर हैं।"),
              "en-mix": "The calculation is not finished, but the contacts for a complaint are above.",
              "mr": "हिशोब अपूर्ण आहे, पण तक्रारीसाठी संपर्क वर आहेत.",
              "gu": "હિસાબ અધૂરો છે, પણ ફરિયાદ માટે સંપર્ક ઉપર છે.",
              "bn": "হিসাব অসম্পূর্ণ, তবে অভিযোগের জন্য যোগাযোগ উপরে আছে।",
              "kn": "ಲೆಕ್ಕ ಪೂರ್ಣವಾಗಿಲ್ಲ, ಆದರೆ ದೂರಿಗಾಗಿ ಸಂಪರ್ಕಗಳು ಮೇಲಿವೆ.",
              "pa": "ਹਿਸਾਬ ਅਧੂਰਾ ਹੈ, ਪਰ ਸ਼ਿਕਾਇਤ ਲਈ ਸੰਪਰਕ ਉੱਪਰ ਹਨ।",
              "ta": "கணக்கு முழுமையாகவில்லை, ஆனால் புகாருக்கான தொடர்புகள் மேலே உள்ளன.",
              "te": "లెక్క పూర్తి కాలేదు, కానీ ఫిర్యాదు కోసం సంప్రదింపులు పైన ఉన్నాయి."}
MENU = {"hi": ("Lagta hai aap kuch aur chahte hain. Batayein — paise ka hisaab, shikayat, ya NGO/sarkari madad?",
               "लगता है आप कुछ और चाहते हैं। बताइए — पैसों का हिसाब, शिकायत, या एनजीओ/सरकारी मदद?"),
        "en-mix": "It seems you want something else. Tell me — the wage calculation, a complaint, or NGO/government help?",
        "mr": "तुम्हाला काहीतरी वेगळं हवं आहे असं दिसतं. सांगा — पैशांचा हिशोब, तक्रार, की संस्थेची मदत?",
        "gu": "લાગે છે તમે કંઈક બીજું ઇચ્છો છો. કહો — પૈસાનો હિસાબ, ફરિયાદ, કે સંસ્થાની મદદ?",
        "bn": "মনে হচ্ছে আপনি অন্য কিছু চান। বলুন — টাকার হিসাব, অভিযোগ, নাকি সংস্থার সাহায্য?",
        "kn": "ನಿಮಗೆ ಬೇರೆ ಏನೋ ಬೇಕು ಎನಿಸುತ್ತದೆ. ಹೇಳಿ — ಹಣದ ಲೆಕ್ಕ, ದೂರು, ಅಥವಾ ಸಂಸ್ಥೆಯ ಸಹಾಯ?",
        "pa": "ਲੱਗਦਾ ਹੈ ਤੁਸੀਂ ਕੁਝ ਹੋਰ ਚਾਹੁੰਦੇ ਹੋ। ਦੱਸੋ — ਪੈਸਿਆਂ ਦਾ ਹਿਸਾਬ, ਸ਼ਿਕਾਇਤ, ਜਾਂ ਸੰਸਥਾ ਦੀ ਮਦਦ?",
        "ta": "நீங்கள் வேறு ஏதோ விரும்புகிறீர்கள் போலிருக்கிறது. சொல்லுங்கள் — பணக் கணக்கு, புகார், அல்லது அமைப்பின் உதவி?",
        "te": "మీకు ఇంకేదో కావాలి అనిపిస్తోంది. చెప్పండి — డబ్బు లెక్క, ఫిర్యాదు, లేదా సంస్థ సహాయం?"}
# the three buttons: (id, label). Tapping one sends its label as the worker's line.
OPTIONS = {"hi": ("Paise ka hisaab", "Shikayat", "NGO/sarkari madad"),
           "en-mix": ("Wage calculation", "Complaint", "NGO/government help"),
           "mr": ("पैशांचा हिशोब", "तक्रार", "संस्थेची मदत"),
           "gu": ("પૈસાનો હિસાબ", "ફરિયાદ", "સંસ્થાની મદદ"),
           "bn": ("টাকার হিসাব", "অভিযোগ", "সংস্থার সাহায্য"),
           "kn": ("ಹಣದ ಲೆಕ್ಕ", "ದೂರು", "ಸಂಸ್ಥೆಯ ಸಹಾಯ"),
           "pa": ("ਪੈਸਿਆਂ ਦਾ ਹਿਸਾਬ", "ਸ਼ਿਕਾਇਤ", "ਸੰਸਥਾ ਦੀ ਮਦਦ"),
           "ta": ("பணக் கணக்கு", "புகார்", "அமைப்பின் உதவி"),
           "te": ("డబ్బు లెక్క", "ఫిర్యాదు", "సంస్థ సహాయం")}
OPTION_IDS = ("hisaab", "shikayat", "ngo")
# the menu answered by voice: NGO and complaint open Stage Two, the calculation goes back to the wage flow
_CHOICE = (("hisaab", re.compile(N(r"hisaa?b poora|पूरा करें|पूरा करें"), re.I)),
           ("ngo", re.compile(N(r"\bngo\b|sarkari|government|sanstha|madad|madat|\bhelp\b|एनजीओ|संस्था|मदद|मदत|સંસ્થા|મદદ|সংস্থা|ಸಂಸ್ಥೆ|ਸੰਸਥਾ|அமைப்பு|సంస్థ"), re.I)),
           ("shikayat", re.compile(N(r"shikayat|complain|takrar|fariyad|शिकायत|तक्रार|ફરિયાદ|অভিযোগ|ದೂರು|ਸ਼ਿਕਾਇਤ|புகார்|ఫిర్యాదు"), re.I)),
           ("hisaab", re.compile(N(r"hisaa?b|hishob|calculation|calculate|\bwages?\b|paise|paisa|हिसाब|हिशोब|पैस|હિસાબ|পয়সা|হিসাব|"
                                   r"ಲೆಕ್ಕ|ਹਿਸਾਬ|கணக்கு|లెక్క"), re.I)))


FINISH = {"hi": "Hisaab poora karein", "en-mix": "Finish the calculation", "mr": "हिशोब पूर्ण करा", "gu": "હિસાબ પૂરો કરો",
          "bn": "হিসাব শেষ করুন", "kn": "ಲೆಕ್ಕ ಮುಗಿಸಿ", "pa": "ਹਿਸਾਬ ਪੂਰਾ ਕਰੋ", "ta": "கணக்கை முடிக்கவும்", "te": "లెక్క పూర్తి చేయండి"}


def finish_button(lang):
    """The one button after Stage Two opens this way: back to the wage flow at the first missing number."""
    return [{"id": "hisaab", "label": FINISH.get(lang) or FINISH["en-mix"]}]


UNPAID = {"hi": ("Samajh gaya. Labour office, India Labourline aur ek sanstha ke number neeche hain, shikayat ka draft bhi. "
                 "Shikayat mein sahi rakam ho, isliye hisaab bhi kar lete hain.",
                 "समझ गया। लेबर ऑफ़िस, इंडिया लेबरलाइन और एक संस्था के नंबर नीचे हैं, शिकायत का ड्राफ़्ट भी। "
                 "शिकायत में सही रक़म हो, इसलिए हिसाब भी कर लेते हैं।"),
          "en-mix": "Understood. The labour office, India Labourline and an NGO are below, with a complaint draft. "
                    "So the complaint has the right amount, let us work it out too.",
          "mr": "समजलं. कामगार कार्यालय, इंडिया लेबरलाइन आणि एक संस्था खाली आहेत, तक्रारीचा मसुदाही. "
                "तक्रारीत योग्य रक्कम असावी म्हणून हिशोबही करूया.",
          "gu": "સમજાયું. શ્રમ કચેરી, ઇન્ડિયા લેબરલાઇન અને એક સંસ્થા નીચે છે, ફરિયાદનો મુસદ્દો પણ. "
                "ફરિયાદમાં સાચી રકમ હોય, એટલે હિસાબ પણ કરી લઈએ.",
          "bn": "বুঝেছি। শ্রম দপ্তর, ইন্ডিয়া লেবারলাইন আর একটি সংস্থা নিচে আছে, অভিযোগের খসড়াও। সঠিক অঙ্কের জন্য হিসাবটাও করি।",
          "kn": "ಅರ್ಥವಾಯಿತು. ಕಾರ್ಮಿಕ ಕಚೇರಿ, ಇಂಡಿಯಾ ಲೇಬರ್‌ಲೈನ್ ಮತ್ತು ಒಂದು ಸಂಸ್ಥೆ ಕೆಳಗಿವೆ, ದೂರಿನ ಕರಡು ಕೂಡ. ಸರಿಯಾದ ಮೊತ್ತಕ್ಕಾಗಿ ಲೆಕ್ಕವನ್ನೂ ಮಾಡೋಣ.",
          "pa": "ਸਮਝ ਗਿਆ। ਕਿਰਤ ਦਫ਼ਤਰ, ਇੰਡੀਆ ਲੇਬਰਲਾਈਨ ਅਤੇ ਇੱਕ ਸੰਸਥਾ ਹੇਠਾਂ ਹਨ, ਸ਼ਿਕਾਇਤ ਦਾ ਖਰੜਾ ਵੀ। ਸਹੀ ਰਕਮ ਲਈ ਹਿਸਾਬ ਵੀ ਕਰ ਲਈਏ।",
          "ta": "புரிந்தது. தொழிலாளர் அலுவலகம், இந்தியா லேபர்லைன், ஒரு அமைப்பு கீழே உள்ளன, புகார் வரைவும். சரியான தொகைக்காக கணக்கும் போடலாம்.",
          "te": "అర్థమైంది. కార్మిక కార్యాలయం, ఇండియా లేబర్‌లైన్, ఒక సంస్థ కింద ఉన్నాయి, ఫిర్యాదు ముసాయిదా కూడా. సరైన మొత్తం కోసం లెక్క కూడా చేద్దాం."}
_WEBSITES = re.compile(r"website|web site|\bsite\b|portal|\blinks?\b|\burl\b|online|वेबसाइट|पोर्टल|लिंक|સાઇટ|વેબસાઇટ|પોર્ટલ", re.I)
WEBSITES = {"hi": "वेबसाइटें: {d} ({du}); {p} ({pu}); इंडिया लेबरलाइन 1800-833-9020 ({hu}).",
            "en-mix": "Websites: {d} ({du}); {p} ({pu}); India Labourline 1800-833-9020 ({hu}).",
            "mr": "वेबसाइट: {d} ({du}); {p} ({pu}); इंडिया लेबरलाइन 1800-833-9020 ({hu}).",
            "gu": "વેબસાઇટ: {d} ({du}); {p} ({pu}); ઇન્ડિયા લેબરલાઇન 1800-833-9020 ({hu})."}


def unpaid(lang):
    return _line(UNPAID, lang)


def asks_websites(text):
    return bool(_WEBSITES.search(N(text or "")))


def websites(pack, lang):
    """The pages for "which government websites help me?": the labour office, the grievance portal and India Labourline,
    each with the URL it was copied from (resources_corpus.json)."""
    d, p, h = pack.get("department") or {}, pack.get("portal") or {}, pack.get("helpline") or {}
    return (WEBSITES.get(lang) or WEBSITES["en-mix"]).format(
        d=d.get("name", ""), du=d.get("source_url", ""), p=p.get("name", ""), pu=p.get("url", ""),
        hu=h.get("source_url", ""))


def _line(table, lang):
    v = table.get(lang) or table["en-mix"]
    return v if isinstance(v, tuple) else (v, v)


def understood(lang):
    return _line(UNDERSTOOD, lang)


def incomplete(lang, deva=False):
    return _line(INCOMPLETE, lang)[1 if deva else 0]


def menu(lang):
    labels = OPTIONS.get(lang) or OPTIONS["en-mix"]
    return _line(MENU, lang), [{"id": i, "label": label} for i, label in zip(OPTION_IDS, labels)]


def menu_choice(text):
    """"ngo", "shikayat", "hisaab" or None for an answer to the three-way menu."""
    t = N((text or "").lower())
    return next((k for k, rx in _CHOICE if rx.search(t)), None)


# ---------- the two-strike rule ----------
REASK_LIMIT = 2          # two re-asks of the same question; the third reply is the menu
# replies that answer something else, or a deliberate step: never counted as a re-ask
_NOT_REASK = ("legal_qa", "offtopic", "route_", "note_saved", "ladder", "escalate", "danger", "side_question",
              "general_query", "python_conflict", "path_menu", "emergency")


def progress(session):
    """What a turn can change. The same value before and after means nothing new was understood."""
    import json
    keys = ("facts", "extras", "context_notes", "emergency", "pending_conflict", "case", "pending_return", "note",
            "pending_derived")   # a number proposed for a yes is progress, not the same question again
    return json.dumps([session.get(k) for k in keys], sort_keys=True, default=str)


def is_reask(session, state_before, snap, reply):
    """This reply asks the worker again, in the same state, with nothing new understood."""
    action = str(reply.get("action") or "")
    if reply.get("state") != state_before or progress(session) != snap or action.startswith(_NOT_REASK):
        return False
    return not (reply.get("actions_checked") or reply.get("edit_open"))   # a choice made, or the edit panel opened


def count(session, state_before, snap, reply):
    """Track re-asks per state; returns how many in a row (0 when the state moved or something new was said)."""
    r = session.get("reask") or {}
    if is_reask(session, state_before, snap, reply):
        n = (r.get("n", 0) + 1) if r.get("state") == state_before else 1
    else:
        n = 0
    session["reask"] = {"state": reply.get("state"), "n": n}
    return n
