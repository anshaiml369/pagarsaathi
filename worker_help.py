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
    # when wages must be paid (Code on Wages s.17): "kitne din mein paisa milna chahiye", "by when must I be paid"
    ("payday", r"kitne din (?:mein|me|ke andar)|(?:kab tak|kab) (?:\w+ ){0,2}(?:milna|dena|milni|deni) (?:chahiye|hota|hoti)|"
               r"by when|time limit|when (?:should|must) (?:i|we|my|the)?\s*(?:\w+ )?(?:get paid|be paid|pay|get)|"
               r"how (?:many days|long|soon)\b.*\b(?:pay|paid|wages?|salary)|"
               r"कितने दिन (?:में|के अंदर)|कब (?:तक )?(?:\S+ ){0,2}(?:मिलना|देना|मिलनी|देनी) (?:चाहिए|होता|होती)|"
               r"किती दिवसांत|कधी(?:पर्यंत)? (?:\S+ )?(?:मिळायला|द्यायला) हव|કેટલા દિવસમાં|ક્યારે (?:સુધીમાં )?(?:\S+ )?(?:મળવો|મળવા|મળવી|આપવો|આપવા|આપવી) જોઈએ"),
    ("minimum", r"minimum wage|minimum pay|nyuntam|न्यूनतम|किमान वेतन|किमान मजुरी|લઘુત્તમ"),
    ("deduction", r"\bkeep (?:my|the|our|back)\b|\bhold(?:ing)? (?:back )?(?:my|the|our)\b|withhold|(?:paise|paisa|pagar|mazdoori) (?:rok|rakh)|"
                  r"\bcut\b|\bkat(?:a|e|i|ega)\b|deduct|\bfine\b|\blate\b|katauti|kaat|kaata|कटौती|काट|जुर्माना|देर|कपात|दंड|उशीर|"
                  r"કપાત|દંડ|મોડું"),
    ("proof", r"\bproof\b|saboot|sabut|सबूत|पुरावा|પુરાવ"),
    ("overtime", r"overtime|ओवरटाइम|ओव्हरटाइम|ઓવરટાઇમ"),
    ("complaint", r"complain|complaint|shikayat|शिकायत|तक्रार|ફરિયાદ|labour office|labor office"),
)
_SCOPE = re.compile(r"wage|salary|pay|job|work|employer|contractor|labou?r|leave|holiday|pagar|mazdoori|tankhwah|"
                    r"naukri|kaam|malik|thekedar|मज़दूरी|मजदूरी|तनख़्वाह|वेतन|नौकरी|काम|मालिक|ठेकेदार|पगार|"
                    r"मजुरी|नोकरी|पગાર|મજૂરી|નોકરી|કામ|માલિક|ઠેકેદાર|" + "|".join(t[1] for t in TOPICS), re.I)

LINE = "1800-833-9020"
ANSWERS = {
    "en-mix": {
        "payday": f"If yours are late, India Labourline {LINE} (toll-free) can help, and I can work out exactly what you are owed.",
        "minimum": "Minimum wages are fixed by each state and depend on the kind of work and skill level. "
                   f"India Labourline {LINE} (toll-free) can tell you the rate for your state and job.",
        "deduction": "An employer may cut wages only for reasons the law allows, such as an advance you already "
                     f"took. For any other cut, India Labourline {LINE} (toll-free) can help you.",
        "overtime": "Under Indian labour law overtime is usually paid at twice the normal rate. "
                    f"India Labourline {LINE} (toll-free) can confirm what applies to your job.",
        "complaint": f"You can complain at your district labour office or call India Labourline {LINE} "
                     "(toll-free). I can also prepare a complaint draft for you.",
        "proof": "Keep any messages, payment screenshots and the names of people who saw you work. "
                 f"India Labourline {LINE} (toll-free) can help you with the claim.",
        "other": "I help with wages, advances and labour rights. For other questions about your job, "
                 f"India Labourline {LINE} (toll-free) can advise you.",
        "offer": "If you like, tell me what you were owed or what you need, and I will work out the sum or "
                 "draft a message to your manager.",
    },
    "hi-roman": {
        "payday": f"Agar der ho rahi hai to India Labourline {LINE} (toll-free) madad kar sakti hai, aur main hisaab bana sakta hoon ki kitna baaki hai.",
        "minimum": "Nyuntam mazdoori har rajya tay karta hai, kaam aur hunar ke hisaab se. "
                   f"India Labourline {LINE} (toll-free) aapke rajya aur kaam ka rate bata sakti hai.",
        "deduction": "Maalik sirf kanoon mein di gayi wajah se paise kaat sakta hai, jaise pehle liya advance. "
                     f"Kisi aur katauti ke liye India Labourline {LINE} (toll-free) madad kar sakti hai.",
        "overtime": "Kanoon ke hisaab se overtime aam taur par normal rate ka dugna milta hai. "
                    f"India Labourline {LINE} (toll-free) aapke kaam ke liye bata sakti hai.",
        "complaint": f"Aap zila labour office mein shikayat kar sakte hain ya India Labourline {LINE} (toll-free) "
                     "par call kar sakte hain. Main shikayat ka draft bhi bana sakta hoon.",
        "proof": "Message, payment ke screenshot aur saath kaam karne walon ke naam sambhal kar rakhiye. "
                 f"India Labourline {LINE} (toll-free) daave mein madad kar sakti hai.",
        "other": "Main mazdoori, advance aur mazdoor ke haq mein madad karta hoon. Naukri ke dusre sawaalon ke "
                 f"liye India Labourline {LINE} (toll-free) salah de sakti hai.",
        "offer": "Chahein to bataiye kitna milna tha ya kya chahiye, main hisaab ya maalik ko message bana doonga.",
    },
    "hi": {
        "payday": f"अगर देर हो रही है तो इंडिया लेबरलाइन {LINE} (टोल-फ़्री) मदद कर सकती है, और मैं हिसाब बना सकता हूँ कि कितना बाकी है।",
        "minimum": "न्यूनतम मज़दूरी हर राज्य तय करता है, काम और हुनर के हिसाब से। "
                   f"इंडिया लेबरलाइन {LINE} (टोल-फ़्री) आपके राज्य और काम का रेट बता सकती है।",
        "deduction": "मालिक सिर्फ़ क़ानून में दी गई वजह से पैसे काट सकता है, जैसे पहले लिया एडवांस। "
                     f"किसी और कटौती के लिए इंडिया लेबरलाइन {LINE} (टोल-फ़्री) मदद कर सकती है।",
        "overtime": "क़ानून के हिसाब से ओवरटाइम आम तौर पर सामान्य रेट का दुगना मिलता है। "
                    f"इंडिया लेबरलाइन {LINE} (टोल-फ़्री) आपके काम के लिए बता सकती है।",
        "complaint": f"आप ज़िला लेबर ऑफ़िस में शिकायत कर सकते हैं या इंडिया लेबरलाइन {LINE} (टोल-फ़्री) पर "
                     "कॉल कर सकते हैं। मैं शिकायत का मसौदा भी बना सकता हूँ।",
        "proof": "मैसेज, पेमेंट के स्क्रीनशॉट और साथ काम करने वालों के नाम संभाल कर रखिए। "
                 f"इंडिया लेबरलाइन {LINE} (टोल-फ़्री) दावे में मदद कर सकती है।",
        "other": "मैं मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। नौकरी के दूसरे सवालों के लिए "
                 f"इंडिया लेबरलाइन {LINE} (टोल-फ़्री) सलाह दे सकती है।",
        "offer": "चाहें तो बताइए कितना मिलना था या क्या चाहिए, मैं हिसाब या मालिक को मैसेज बना दूँगा।",
    },
    "mr": {
        "payday": f"उशीर होत असेल तर इंडिया लेबरलाइन {LINE} (टोल-फ्री) मदत करू शकते, आणि किती बाकी आहे याचा हिशोब मी करू शकतो.",
        "minimum": "किमान वेतन प्रत्येक राज्य ठरवते, कामाच्या प्रकारानुसार आणि कौशल्यानुसार. "
                   f"इंडिया लेबरलाइन {LINE} (टोल-फ्री) तुमच्या राज्याचा आणि कामाचा दर सांगू शकते.",
        "deduction": "मालक फक्त कायद्याने दिलेल्या कारणासाठी पैसे कापू शकतो, जसे आधी घेतलेला ॲडव्हान्स. "
                     f"इतर कपातीसाठी इंडिया लेबरलाइन {LINE} (टोल-फ्री) मदत करू शकते.",
        "overtime": "कायद्यानुसार ओव्हरटाइम सहसा नेहमीच्या दराच्या दुप्पट मिळतो. "
                    f"इंडिया लेबरलाइन {LINE} (टोल-फ्री) तुमच्या कामासाठी सांगू शकते.",
        "complaint": f"तुम्ही जिल्हा कामगार कार्यालयात तक्रार करू शकता किंवा इंडिया लेबरलाइन {LINE} (टोल-फ्री) "
                     "वर कॉल करू शकता. मी तक्रारीचा मसुदाही बनवू शकतो.",
        "proof": "मेसेज, पेमेंटचे स्क्रीनशॉट आणि सोबत काम करणाऱ्यांची नावे जपून ठेवा. "
                 f"इंडिया लेबरलाइन {LINE} (टोल-फ्री) दाव्यासाठी मदत करू शकते.",
        "other": "मी मजुरी, ॲडव्हान्स आणि कामगारांच्या हक्कांसाठी मदत करतो. नोकरीच्या इतर प्रश्नांसाठी "
                 f"इंडिया लेबरलाइन {LINE} (टोल-फ्री) सल्ला देऊ शकते.",
        "offer": "हवं तर सांगा किती मिळायचे होते किंवा काय हवे आहे, मी हिशोब किंवा मालकाला मेसेज बनवतो.",
    },
    "gu": {
        "payday": f"મોડું થતું હોય તો ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) મદદ કરી શકે છે, અને કેટલું બાકી છે તેનો હિસાબ હું કરી શકું છું.",
        "minimum": "લઘુત્તમ વેતન દરેક રાજ્ય નક્કી કરે છે, કામ અને કુશળતા પ્રમાણે. "
                   f"ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) તમારા રાજ્ય અને કામનો દર કહી શકે છે.",
        "deduction": "માલિક ફક્ત કાયદામાં આપેલા કારણસર પૈસા કાપી શકે છે, જેમ કે પહેલાં લીધેલો એડવાન્સ. "
                     f"બીજી કપાત માટે ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) મદદ કરી શકે છે.",
        "overtime": "કાયદા પ્રમાણે ઓવરટાઇમ સામાન્ય રીતે સામાન્ય દરથી બમણો મળે છે. "
                    f"ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) તમારા કામ માટે કહી શકે છે.",
        "complaint": f"તમે જિલ્લા શ્રમ કચેરીમાં ફરિયાદ કરી શકો છો અથવા ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) પર "
                     "કૉલ કરી શકો છો. હું ફરિયાદનો મુસદ્દો પણ બનાવી શકું છું.",
        "proof": "મેસેજ, પેમેન્ટના સ્ક્રીનશૉટ અને સાથે કામ કરનારાઓનાં નામ સાચવી રાખો. "
                 f"ઇન્ડિયા લેબરલાઇન {LINE} (ટોલ-ફ્રી) દાવામાં મદદ કરી શકે છે.",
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


def _with_law(lang, key):
    """The checked answer, opened by the sentence that names its section (rag.SAYS) when that section was found.
    For deduction and overtime that sentence says the same thing as the first one here, so it replaces it."""
    import rag
    base = ANSWERS.get(lang, ANSWERS["en-mix"])[key]
    law = rag.sentence(key, lang) if key in rag.TOPIC_QUERY else None
    if not law:
        return base
    if key in ("deduction", "overtime"):
        base = re.split(r"(?<=[.।])\s+", base, maxsplit=1)[-1]
    return f"{law} {base}"


def plain_answer(lang, key):
    """(shown, spoken): the checked answer alone, for a question asked in the middle of a hisaab."""
    if lang == "hi":
        return _with_law("hi-roman", key), _with_law("hi", key)
    return (_with_law(lang, key),) * 2


def answer(lang, key):
    """(shown, spoken): the answer, then the offer to calculate or draft a message."""
    if lang == "hi":
        a, b = ANSWERS["hi-roman"], ANSWERS["hi"]
        return f"{_with_law('hi-roman', key)} {a['offer']}", f"{_with_law('hi', key)} {b['offer']}"
    w = ANSWERS.get(lang, ANSWERS["en-mix"])
    text = f"{_with_law(lang, key)} {w['offer']}"
    return text, text


# ---------- side questions that are not about labour (test run 100: D1, D2, D4–D7, E2, E6 were blended) ----------

# "5-6 mahine" is a range, not 5 minus 6: a minus counts only with spaces around it ("10 - 4")
_OP = r"(?:\s*[+*/x×÷]\s*|\s+-\s+)"
_CALC = re.compile(r"(\d+(?:\.\d+)?" + _OP + r"\d+(?:" + _OP + r"\d+)*)")
_WAGE_WORDS = re.compile(r"\b(?:din|days?|roz|rate|advance|mile|mila|received|ghante|hours?|overtime|mahine|mahina|"
                         r"month|hafte|week)\b|दिन|रोज़|रोज|एडवांस|मिले|मिला|महीने|हफ़्ते|दिवस|महिने|आठवड|मिळाले|"
                         r"દિવસ|રોજ|મહિના|અઠવાડિ|મળ્યા", re.I)
# "who built you" and "are you government"; "tum kaun ho" keeps its own reply (rules_context)
_IDENTITY = re.compile(r"who (?:built|made|created) (?:you|this|it|the app|this app)|are you (?:a |from the )?government|"
                       r"government app|is this (?:a )?government|kisne banaya|banaya kisne|sarkari ho|sarkari app|"
                       r"किसने बनाया|सरकारी हो|सरकारी ऐप|"
                       r"सरकारी ऐप|कोणी बनवले|सरकारी आहे|કોણે બનાવ્યું|સરકારી છો", re.I)
_FAMILY_ILL = re.compile(r"(?:beta|beti|bachch?[aeo]|bacch?[aeo]|maa|mother|mom|wife|biwi|patni|pita|papa|father|son|"
                         r"daughter|बेटा|बेटी|बच्चा|बच्चे|माँ|पत्नी|पिता|पापा|मुलगा|मुलगी|आई|દીકરો|દીકરી|બા|પત્ની)\W+(?:\w+\W+){0,4}?"
                         r"(?:bimar|beemar|ill|sick|unwell|bukhar|tabiyat|tabiyet|dawai|dawa|hospital|बीमार|बुखार|तबीयत|दवा|"
                         r"अस्पताल|आजारी|ताप|બીમાર|તાવ|દવા)", re.I)
_OFF_TOPIC = re.compile(r"\bjoke\b|\bfunny\b|hasao|hansao|mazaak|majak|chutkula|weather|mausam|cricket|movie|film|song|"
                        r"gaana|recipe|"
                        r"मौसम|मज़ाक|मजाक|चुटकुला|हवामान|विनोद|હવામાન|જોક|મજાક", re.I)

# an insult aimed at the app ("tum bekaar ho", "you are useless"): a calm line, then the pending question. About the
# contractor ("thekedar pagal hai") or the money it is part of the story, never this.
_INSULT = re.compile(r"\b(?:bekaar|bekar|bakwaas|bakwas|faltu|faaltu|ghatiya|nikamm[ae]|pagal|gadh[ae]|stupid|useless|idiot|"
                     r"dumb|rubbish|garbage|shut up|i hate (?:this|you)|chup (?:kar|raho|ho ja)|kaam ka nahi|kaam ke nahi)\b|"
                     r"बेकार|बकवास|फ़ालतू|फालतू|घटिया|पागल|चुप कर|निकम्म|काम का नहीं|निरुपयोगी|मूर्ख|भंगार|નકામ|મૂર્ખ|બકવાસ", re.I)
_OTHERS = re.compile(r"thekedar|thekedaar|contractor|malik|maalik|boss|manager|supervisor|seth|employer|\b(?:he|she|they|him|woh|usne|"
                     r"unhone)\b|paisa|paise|money|ठेकेदार|मालिक|मैनेजर|सेठ|पैसे|पैसा|मालक|ઠેકેદાર|માલિક|પૈસા", re.I)

SIDE = {
    "en-mix": {"hostile": "I understand you are upset. I am here to help with your wages. Let's get back to your pay.",
               "identity": "I am PagarSaathi, a student project built for the Scaler × Wispr Flow hackathon. I am not a "
                           "government app.",
               "empathy": "I am sorry to hear that. I hope they get well soon.",
               "offtopic": "I only help with wages, advances and workers' rights. Let's get back to your pay."},
    "hi-roman": {"hostile": "Samajh sakta hoon, aap pareshan hain. Main aapke paison ka hisaab nikalne ke liye hoon. Chaliye, "
                            "hisaab par lautte hain.",
                 "identity": "Main PagarSaathi hoon, Scaler × Wispr Flow hackathon ke liye students ka banaya project. "
                             "Main sarkari app nahi hoon.",
                 "empathy": "Sun kar dukh hua. Unka dhyan rakhiye.",
                 "offtopic": "Main sirf mazdoori, advance aur mazdoor ke haq mein madad karta hoon. Chaliye, aapke paison "
                             "par lautte hain."},
    "hi": {"hostile": "समझ सकता हूँ, आप परेशान हैं। मैं आपके पैसों का हिसाब निकालने के लिए हूँ। चलिए, हिसाब पर लौटते हैं।",
           "identity": "मैं पगार साथी हूँ, स्केलर × Wispr Flow हैकाथॉन के लिए छात्रों का बनाया प्रोजेक्ट। मैं सरकारी ऐप नहीं हूँ।",
           "empathy": "सुनकर दुख हुआ। उनका ध्यान रखिए।",
           "offtopic": "मैं सिर्फ़ मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। चलिए, आपके पैसों पर लौटते हैं।"},
    "mr": {"hostile": "मी समजू शकतो, तुम्ही त्रस्त आहात. मी तुमच्या पैशांचा हिशोब काढण्यासाठी आहे. चला, हिशोबाकडे परत येऊ.",
           "identity": "मी पगार साथी, स्केलर × Wispr Flow हॅकाथॉनसाठी विद्यार्थ्यांनी बनवलेला प्रकल्प. मी सरकारी ॲप नाही.",
           "empathy": "ऐकून वाईट वाटले. त्यांची काळजी घ्या.",
           "offtopic": "मी फक्त मजुरी, ॲडव्हान्स आणि कामगारांच्या हक्कांसाठी मदत करतो. चला, तुमच्या पैशांकडे परत येऊ."},
    "gu": {"hostile": "હું સમજી શકું છું, તમે પરેશાન છો. હું તમારા પૈસાનો હિસાબ કાઢવા માટે છું. ચાલો, હિસાબ પર પાછા આવીએ.",
           "identity": "હું પગાર સાથી છું, સ્કેલર × Wispr Flow હેકાથોન માટે વિદ્યાર્થીઓએ બનાવેલો પ્રોજેક્ટ. હું સરકારી એપ નથી.",
           "empathy": "સાંભળીને દુઃખ થયું. તેમની કાળજી લો.",
           "offtopic": "હું ફક્ત મજૂરી, એડવાન્સ અને કામદારના હક્કો માટે મદદ કરું છું. ચાલો, તમારા પૈસા પર પાછા આવીએ."},
}


def side_topic(text):
    """("calc", expression) | ("identity",) | ("empathy",) | ("offtopic",) for a side question, else None."""
    t = (text or "").strip()
    if not t:
        return None
    m = _CALC.search(t)
    if m and len(t) <= 60 and not _WAGE_WORDS.search(t):
        return ("calc", m.group(1))
    if _IDENTITY.search(t):
        return ("identity",)
    if _FAMILY_ILL.search(t) and not re.search(r"\d", t):
        return ("empathy",)
    if _OFF_TOPIC.search(t) and not _WAGE_WORDS.search(t):
        return ("offtopic",)
    if _INSULT.search(t) and len(t) <= 80 and not re.search(r"\d", t) and not _OTHERS.search(t) and not _WAGE_WORDS.search(t):
        return ("hostile",)
    return None


# officials, rights and the law: a labour question, never "who built you" (live sample W005: "Who is the labour
# commissioner?" got the identity line)
_OFFICIAL = re.compile(r"commissioner|labou?r (?:rights?|law|laws|court|officer|inspector|minister|department|ministry)|"
                       r"workers'? rights?|mazdoor(?:on)? (?:ke |ka )?(?:haq|adhikar|kanoon)|shram (?:vibhag|mantri|adhikari)|"
                       r"आयुक्त|कमिश्नर|लेबर ऑफ़िसर|श्रम (?:विभाग|मंत्री|अधिकारी)|मज़दूर(?:ों)? के (?:हक़|हक|अधिकार)|"
                       r"कामगार (?:आयुक्त|हक्क|अधिकारी)|શ્રમ (?:કમિશનર|અધિકારી)|કામદારના (?:હક|હક્ક)|કમિશનર", re.I)


def labour_question(text):
    """The answer key for a labour question that gets a checked answer with India Labourline on every path, else None.
    A line that also tells a wage fact is never one: the fact must be stored."""
    import observe
    key = topic(text)
    if key is None and _OFFICIAL.search(text or "") and not re.search(r"\d", text or ""):
        key = "other"                          # "labour commissioner" without a question word
    if key is None or any(o["type"] not in ("context",) for o in observe.extract(text)):
        return None
    if key in ("minimum", "deduction", "complaint", "proof", "payday"):
        return key
    if key == "overtime":
        return key if re.search(r"doubl|twice|dugn|dogun|दुगु?न|डबल|दुप्पट|બમણ|ડબલ", text.lower()) else None
    return key if _OFFICIAL.search(text) else None


def fixed_answer(text):
    """True for the side questions that always get Python's checked line, on every path: who built you / are you
    government, the minimum wage and labour rights (with India Labourline), an insult, a sick family member, a joke or
    the weather. The live agent improvised these (live sample: it quoted an insult back and told a joke about wages)."""
    import observe
    side = side_topic(text)
    if side and side[0] != "calc":
        return not any(o["type"] not in ("context",) for o in observe.extract(text))
    return labour_question(text) is not None


def side_answer(lang, topic):
    """(shown, spoken) for a side question; the caller adds the question that was pending."""
    if topic[0] == "calc":
        import agent
        try:
            expr = topic[1].replace("x", "*")
            result = agent.calculate(expr)
            line = f"{topic[1].replace('*', '×').replace('x', '×')} = {result}."
        except ValueError:
            return None
        return line, line
    key = topic[0]
    if lang == "hi":
        return SIDE["hi-roman"][key], SIDE["hi"][key]
    text = SIDE.get(lang, SIDE["en-mix"])[key]
    return text, text
