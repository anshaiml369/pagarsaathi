"""General employment questions on the rules path ("What is the minimum wage?", "Can my employer cut my
pay for coming late?"): one short helpful answer in the session language, India Labourline when it helps,
then the offer to work out the sum or draft a message. The worker is never trapped in the wage form.
No numbers are invented: no rupee amount is ever stated here.
"""
import re

INTENT = "general_query"
_QUESTION = re.compile(r"\?|^\s*(?:what|which|how|can|could|is|are|do|does|should|who|where|when|why)\b|"
                       r"\b(?:kya|kaise|kaisa|kitna|kaun|kahan|kyun|kab)\b|क्या|कैसे|कौन|कहाँ|क्यों|"
                       r"काय|कसे|कसा|कोण|कुठे|का\s|શું|કેવી|કોણ|ક્યાં|કેમ", re.I)
TOPICS = (
    ("minimum", r"minimum wage|minimum pay|nyuntam|न्यूनतम|किमान वेतन|किमान मजुरी|લઘુત્તમ"),
    ("deduction", r"\bcut\b|deduct|\bfine\b|\blate\b|katauti|kaat|kaata|कटौती|काट|जुर्माना|देर|कपात|दंड|उशीर|"
                  r"કપાત|દંડ|મોડું"),
    ("overtime", r"overtime|ओवरटाइम|ओव्हरटाइम|ઓવરટાઇમ"),
    ("complaint", r"complain|complaint|shikayat|शिकायत|तक्रार|ફરિયાદ|labour office|labor office"),
)
_SCOPE = re.compile(r"wage|salary|pay|job|work|employer|contractor|labou?r|leave|holiday|pagar|mazdoori|tankhwah|"
                    r"naukri|kaam|malik|thekedar|मज़दूरी|मजदूरी|तनख़्वाह|वेतन|नौकरी|काम|मालिक|ठेकेदार|पगार|"
                    r"मजुरी|नोकरी|पગાર|મજૂરી|નોકરી|કામ|માલિક|ઠેકેદાર|" + "|".join(t[1] for t in TOPICS), re.I)

LINE = "1800 1800 999"
ANSWERS = {
    "en-mix": {
        "minimum": "Minimum wages are fixed by each state and depend on the kind of work and skill level. "
                   f"India Labourline {LINE} (toll-free) can tell you the rate for your state and job.",
        "deduction": "An employer may cut wages only for reasons the law allows, such as an advance you already "
                     f"took. For any other cut, India Labourline {LINE} (toll-free) can help you.",
        "overtime": "Under Indian labour law overtime is usually paid at twice the normal rate. "
                    f"India Labourline {LINE} (toll-free) can confirm what applies to your job.",
        "complaint": f"You can complain at your district labour office or call India Labourline {LINE} "
                     "(toll-free). I can also prepare a complaint draft for you.",
        "other": "I help with wages, advances and labour rights. For other questions about your job, "
                 f"India Labourline {LINE} (toll-free) can advise you.",
        "offer": "If you like, tell me what you were owed or what you need, and I will work out the sum or "
                 "draft a message to your manager.",
    },
    "hi-roman": {
        "minimum": "Nyuntam mazdoori har rajya tay karta hai, kaam aur hunar ke hisaab se. "
                   f"India Labourline {LINE} (toll-free) aapke rajya aur kaam ka rate bata sakti hai.",
        "deduction": "Maalik sirf kanoon mein di gayi wajah se paise kaat sakta hai, jaise pehle liya advance. "
                     f"Kisi aur katauti ke liye India Labourline {LINE} (toll-free) madad kar sakti hai.",
        "overtime": "Kanoon ke hisaab se overtime aam taur par normal rate ka dugna milta hai. "
                    f"India Labourline {LINE} (toll-free) aapke kaam ke liye bata sakti hai.",
        "complaint": f"Aap zila labour office mein shikayat kar sakte hain ya India Labourline {LINE} (toll-free) "
                     "par call kar sakte hain. Main shikayat ka draft bhi bana sakta hoon.",
        "other": "Main mazdoori, advance aur mazdoor ke haq mein madad karta hoon. Naukri ke dusre sawaalon ke "
                 f"liye India Labourline {LINE} (toll-free) salah de sakti hai.",
        "offer": "Chahein to bataiye kitna milna tha ya kya chahiye, main hisaab ya maalik ko message bana doonga.",
    },
    "hi": {
        "minimum": "न्यूनतम मज़दूरी हर राज्य तय करता है, काम और हुनर के हिसाब से। "
                   f"इंडिया लेबरलाइन {LINE} (टोल-फ़्री) आपके राज्य और काम का रेट बता सकती है।",
        "deduction": "मालिक सिर्फ़ क़ानून में दी गई वजह से पैसे काट सकता है, जैसे पहले लिया एडवांस। "
                     f"किसी और कटौती के लिए इंडिया लेबरलाइन {LINE} (टोल-फ़्री) मदद कर सकती है।",
        "overtime": "क़ानून के हिसाब से ओवरटाइम आम तौर पर सामान्य रेट का दुगना मिलता है। "
                    f"इंडिया लेबरलाइन {LINE} (टोल-फ़्री) आपके काम के लिए बता सकती है।",
        "complaint": f"आप ज़िला लेबर ऑफ़िस में शिकायत कर सकते हैं या इंडिया लेबरलाइन {LINE} (टोल-फ़्री) पर "
                     "कॉल कर सकते हैं। मैं शिकायत का मसौदा भी बना सकता हूँ।",
        "other": "मैं मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। नौकरी के दूसरे सवालों के लिए "
                 f"इंडिया लेबरलाइन {LINE} (टोल-फ़्री) सलाह दे सकती है।",
        "offer": "चाहें तो बताइए कितना मिलना था या क्या चाहिए, मैं हिसाब या मालिक को मैसेज बना दूँगा।",
    },
    "mr": {
        "minimum": "किमान वेतन प्रत्येक राज्य ठरवते, कामाच्या प्रकारानुसार आणि कौशल्यानुसार. "
                   f"इंडिया लेबरलाइन {LINE} (टोल-फ्री) तुमच्या राज्याचा आणि कामाचा दर सांगू शकते.",
        "deduction": "मालक फक्त कायद्याने दिलेल्या कारणासाठी पैसे कापू शकतो, जसे आधी घेतलेला ॲडव्हान्स. "
                     f"इतर कपातीसाठी इंडिया लेबरलाइन {LINE} (टोल-फ्री) मदत करू शकते.",
        "overtime": "कायद्यानुसार ओव्हरटाइम सहसा नेहमीच्या दराच्या दुप्पट मिळतो. "
                    f"इंडिया लेबरलाइन {LINE} (टोल-फ्री) तुमच्या कामासाठी सांगू शकते.",
        "complaint": f"तुम्ही जिल्हा कामगार कार्यालयात तक्रार करू शकता किंवा इंडिया लेबरलाइन {LINE} (टोल-फ्री) "
                     "वर कॉल करू शकता. मी तक्रारीचा मसुदाही बनवू शकतो.",
        "other": "मी मजुरी, ॲडव्हान्स आणि कामगारांच्या हक्कांसाठी मदत करतो. नोकरीच्या इतर प्रश्नांसाठी "
                 f"इंडिया लेबरलाइन {LINE} (टोल-फ्री) सल्ला देऊ शकते.",
        "offer": "हवं तर सांगा किती मिळायचे होते किंवा काय हवे आहे, मी हिशोब किंवा मालकाला मेसेज बनवतो.",
    },
    "gu": {
        "minimum": "લઘુત્તમ વેતન દરેક રાજ્ય નક્કી કરે છે, કામ અને કુશળતા પ્રમાણે. "
                   f"ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) તમારા રાજ્ય અને કામનો દર કહી શકે છે.",
        "deduction": "માલિક ફક્ત કાયદામાં આપેલા કારણસર પૈસા કાપી શકે છે, જેમ કે પહેલાં લીધેલો એડવાન્સ. "
                     f"બીજી કપાત માટે ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) મદદ કરી શકે છે.",
        "overtime": "કાયદા પ્રમાણે ઓવરટાઇમ સામાન્ય રીતે સામાન્ય દરથી બમણો મળે છે. "
                    f"ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) તમારા કામ માટે કહી શકે છે.",
        "complaint": f"તમે જિલ્લા શ્રમ કચેરીમાં ફરિયાદ કરી શકો છો અથવા ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) પર "
                     "કૉલ કરી શકો છો. હું ફરિયાદનો મુસદ્દો પણ બનાવી શકું છું.",
        "other": "હું મજૂરી, એડવાન્સ અને કામદારના હક્કો માટે મદદ કરું છું. નોકરીના બીજા પ્રશ્નો માટે "
                 f"ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) સલાહ આપી શકે છે.",
        "offer": "ઈચ્છો તો કહો કેટલા મળવાના હતા અથવા શું જોઈએ છે, હું હિસાબ અથવા માલિકને મેસેજ બનાવી આપીશ.",
    },
}


def topic(text):
    """The topic of a general employment question, or None when the line is not one."""
    t = (text or "").strip()
    if not t or re.search(r"\d", t) or not _QUESTION.search(t) or not _SCOPE.search(t):
        return None
    low = t.lower()
    return next((k for k, rx in TOPICS if re.search(rx, low)), "other")


def answer(lang, key):
    """(shown, spoken): the answer, then the offer to calculate or draft a message."""
    if lang == "hi":
        a, b = ANSWERS["hi-roman"], ANSWERS["hi"]
        return f"{a[key]} {a['offer']}", f"{b[key]} {b['offer']}"
    w = ANSWERS.get(lang, ANSWERS["en-mix"])
    text = f"{w[key]} {w['offer']}"
    return text, text
