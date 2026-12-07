"""The danger path (Round 3, spec §3): someone is hurt or in danger right now. The wage flow stops; the reply
names the emergency number and offers to save what was said. No number is calculated. This is separate from
emergency.py, which handles a request for an advance (money), not danger.

112 is India's single emergency number (Ministry of Home Affairs, Emergency Response Support System); 108, the
ambulance number in most states, is being folded into it and still answers.

A past injury inside a wage story ("chot lagi thi, 5 din kaam kiya", "pichhle hafte accident hua tha") is context,
not danger: the wage flow goes on and acknowledges it. "Hospital" alone is never a trigger (test run 100, case C2);
it counts only with an urgency word. "Fire" counts only as a fire ("aag lagi", "there is a fire"), never as being
sacked ("mujhe fire kar diya").
"""
import re
import unicodedata

_NOW = r"(?:abhi|jaldi|turant|now|quick|urgent|emergency|le\s+ja(?:na|o)|le\s+jaana|अभी|जल्दी|तुरंत|लगेच|હમણાં|જલદી)"
_TRIGGERS = re.compile(
    # 108 / 112 only as a number to dial ("108 call karo", "call 112"), never "112 din kaam kiya"
    r"\bambulance\b|\b(?:108|112)\s*(?:pe|par|पर|ko|को)?\s*(?:call|phone|fon|dial|lagao|milao|कॉल|फ़ोन)|"
    r"\b(?:call|dial|phone)\s+(?:108|112)\b|\bbachao\b|"
    # "help me" alone is a cry for help; "help me fight the manager", "websites that help me get my money" are not
    r"\bhelp me\b(?!\s+(?:to\s+)?(?:fight|get|find|with|understand|know|calculate|contact|file|write|draft|recover|claim|"
    r"complain|ask|send|reach|talk|work|figure|check|make|prepare|apply|register|recover))|"
    r"\baag\b(?!\w)|\bthere(?:'s| is) a fire\b|\bon fire\b|\bfire (?:lagi|lag gayi|brigade)\b|"
    r"\baccident\b|\bkhoon\b|\bbleeding\b|\bchot lagi\b|\binjured\b|\bhurt badly\b|"
    r"एम्बुलेंस|एंबुलेंस|बचाओ|आग|दुर्घटना|ख़ून|खून|चोट लगी|रुग्णवाहिका|अपघात|वाचवा|रक्त|"
    r"એમ્બ્યુલન્સ|બચાવો|આગ|અકસ્માત|લોહી|"
    r"\b__never__\b",
    re.I)
# "hospital" with an urgency word is danger only when no money is asked for: "I need ₹5,000 urgently for hospital
# expenses" is an advance request (emergency.py), not someone hurt right now
# someone hurt, in other words (missed on the first run of the fresh phrasings): a fall, unconscious, an electric
# shock, a limb cut, trapped, not breathing, being beaten. "rate gir gaya" and "paise kat gaye" are not these.
_HURT = re.compile(unicodedata.normalize("NFC",
    r"\bunconscious\b|\bpassed out\b|\bcollapsed\b|\bnot (?:moving|breathing|waking up|responding)\b|\b(?:can't|cannot|can not) breathe\b|"
    r"\b(?:fell|fallen|falling)\s+(?:\w+\s+){0,2}?(?:from|off|down from)\s+(?:\w+\s+){0,3}?(?:scaffold\w*|roof|ladder|building|floor|height|wall|tower|terrace|crane|pole|tree)\b|"
    r"\belectrocuted\b|\belectric shock\b|\b(?:badly|seriously|severely)\s+(?:hurt|injured|burnt|burned|wounded)\b|"
    r"\bheart attack\b|\bsnake ?bite\b|\bbitten by a snake\b|\btrapped under\b|\bburied under\b|\bsomeone is dying\b|\bhe is dying\b|\bshe is dying\b|"
    r"\b(?:finger|hand|arm|leg|foot)\s+(?:is |was |has been |got )?(?:cut off|crushed|chopped)\b|\b(?:is|are) (?:beating|hitting|attacking) me\b|"
    r"\bb[ei]+hosh\b|\bhosh nahi\b|\bsaa?ns nahi\b|\bdil ka daura\b|\bhil nahi raha\b|"
    r"\b(?:current|karant|karent|bijli ka jhatka)\s+(?:lag|maar)\w*\b|\bbijli ka jhatka\b|"
    r"\b(?:haath|hath|ungli|ungliyan|pair|paer|paon)\s+(?:poora |bhi |machine mein )?(?:kat|toot|phat|kuchal|dab)\s+ga\w+|\b(?:sar|sir)\s+(?:phat|foot|toot)\s+ga\w+|"
    r"\b(?:chhat|chat|seedhi|sidhi|building|paad|unchai|oonchai|machaan|imarat|khambe|manzil|diwaar|deewar)\s+(?:\w+\s+)?se\s+(?:neeche\s+|niche\s+)?gir\w*|"
    r"\b(?:malbe|mitti|deewar|diwaar|chhat)\s+(?:ke\s+)?(?:neeche|niche|mein)\s+dab\w*|\bsaanp ne kaat\w*|\b(?:mujhe|hum ko|humein)\s+(?:bahut\s+)?(?:maar|peet) rah[ae]\b|"
    r"\b(?:bahut|gehri|gambhir|buri tarah)\s+(?:zyada\s+)?(?:chot|ghayal|zakhmi|jal)\w*|"
    r"बेहोश|होश नहीं|सांस नहीं|साँस नहीं|दिल का दौरा|करंट लग|बिजली का झटका|गंभीर चोट|(?:हाथ|उंगली|उँगली|पैर) कट ग|"
    r"(?:छत|सीढ़ी|बिल्डिंग|ऊंचाई|ऊँचाई|दीवार) से (?:नीचे )?गिर|साँप ने काट|सांप ने काट|दब गया|दब गए|मुझे मार रह|"
    r"बेशुद्ध|शॉक लाग|करंट लाग|श्वास घेत(?:ा येत)? नाही|हृदयविकार|(?:छतावरून|शिडीवरून|इमारतीवरून|उंचावरून|वरून) (?:खाली )?पड|"
    r"(?:हात|बोट|पाय) (?:कापल|तुटल)|गंभीर जखमी|जखमी झाल|साप चाव|मला मारत आह|"
    r"બેભાન|કરંટ લાગ|શોક લાગ|શ્વાસ નથી|શ્વાસ લઈ (?:નથી )?શક|હાર્ટ એટેક|હૃદયરોગ|(?:છત|સીડી|બિલ્ડિંગ|ઊંચાઈ|ઉપર) ?(?:પરથી|પર થી|થી) (?:નીચે )?પડ|"
    r"(?:હાથ|આંગળી|પગ) કપાઈ|ગંભીર ઈજા|ખૂબ વાગ્યું|સાપ કરડ|મને મારી રહ|મને મારે છે"), re.I)
_HOSPITAL_NOW = re.compile(r"\bhospital\b.{0,25}" + _NOW + "|" + _NOW + r".{0,25}\bhospital\b", re.I)
_MONEY = re.compile(r"₹|\d{3,}|rupa?ye|rupees|paise|paisa|money|kharch|expense|advance|loan|udhaar|रुपये|पैसे|खर्च", re.I)
# a past injury or accident told as part of the wage story: context, not danger
_PAST_STORY = re.compile(r"\b(?:tha|thi|was|had|the(?=\s*(?:[,.;]|$|aur\b|par\b|lekin\b|phir\b))|hua tha|lagi thi|pichhle|last week|last month)\b|था|थी|थे|पिछले", re.I)
_WAGE = re.compile(r"\d+\s*(?:din|days?|roz|दिन|रोज़)|\broz\b|per day|kaam kiya|worked|mila|mile|received|advance", re.I)


def past_story(text):
    """A past injury told with the work or the pay: context for the wage case, not danger now."""
    return bool(_PAST_STORY.search(text or "") and _WAGE.search(text or ""))


# "emergency!" on its own: no story and no money asked for ("emergency advance chahiye" is emergency.py's)
_BARE = re.compile(unicodedata.normalize("NFC", r"^\W*(?:(?:it'?s|this is|yeh|ye|यह|ये|ही|આ)\s+)?(?:an?\s+|bahut\s+)?(?:medical\s+)?"
                   r"(?:emergency|imergency|emergancy|इमरजेंसी|इमर्जेंसी|आपातकाल|आणीबाणी|इमर्जन्सी|ઇમરજન્સી|કટોકટી)"
                   r"(?:\s+(?:hai|h|he|please|plz|help|ho gayi|ho gaya|है|हो गई|आहे|છે))*\W*$"), re.I)


def detect(text):
    """True when the line says someone is hurt or in danger now."""
    t = unicodedata.normalize("NFC", text or "")
    if _BARE.match(t):
        return True
    if not _TRIGGERS.search(t) and not _HURT.search(t):
        return bool(_HOSPITAL_NOW.search(t)) and not _MONEY.search(t) and not (_PAST_STORY.search(t) and _WAGE.search(t))
    if _PAST_STORY.search(t) and _WAGE.search(t):
        return False                       # "chot lagi thi, 5 din kaam kiya": the wage story goes on
    return True


LINES = {
    "en-mix": "This sounds like an emergency. Call 112 now; 108 also reaches an ambulance in most states. "
              "When you are safe, I can save what you told me as a case.",
    "hi-roman": "Yeh emergency lagti hai. Abhi 112 par call kijiye; zyaadatar rajyon mein 108 par ambulance bhi milti hai. "
                "Aap surakshit hon to jo bataya hai use case mein save kar sakta hoon.",
    "hi": "यह इमरजेंसी लगती है। अभी 112 पर कॉल कीजिए; ज़्यादातर राज्यों में 108 पर एम्बुलेंस भी मिलती है। "
          "आप सुरक्षित हों तो जो बताया है उसे केस में सेव कर सकता हूँ।",
    "mr": "ही आणीबाणी वाटते. लगेच 112 वर कॉल करा; बहुतेक राज्यांत 108 वर रुग्णवाहिकाही मिळते. "
          "तुम्ही सुरक्षित असाल तेव्हा सांगितलेलं केसमध्ये सेव्ह करू शकतो.",
    "gu": "આ ઇમરજન્સી લાગે છે. હમણાં 112 પર કૉલ કરો; મોટા ભાગનાં રાજ્યોમાં 108 પર એમ્બ્યુલન્સ પણ મળે છે. "
          "તમે સુરક્ષિત હો ત્યારે તમે કહ્યું તે કેસમાં સેવ કરી શકું છું.",
}


import lang5  # noqa: E402

LINES.update({c: lang5.T[c]["danger"] for c in lang5.CODES})


def line(lang):
    """(shown, spoken) in the session language; Hindi as (Roman, Devanagari)."""
    if lang == "hi":
        return LINES["hi-roman"], LINES["hi"]
    text = LINES.get(lang, LINES["en-mix"])
    return text, text
