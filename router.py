"""Which handler a worker's first line goes to: the wage flow, a labour-law answer, or an off-topic reply.

classify(text) -> "wage" | "legal" | "offtopic". Conservative: when unsure, "wage". It is used only before any wage
slot is filled (conversation.route_step); once the worker has given a number, the wage flow keeps going and side lines
get the existing one-line acknowledgement.

The legal answers come from legal_corpus_qa.json (25 hand-curated entries, each restating one section of the Code on
Wages 2019 or the OSH Code 2020 from legal_corpus.json), found through rag.retrieve(kinds="legal_qa"). The off-topic
replies are fixed lines, and arithmetic is worked out here with a small parser. Neither calls the LLM.
"""
import ast
import operator
import re
import unicodedata

N = lambda s: unicodedata.normalize("NFC", s or "")  # noqa: E731

# ---------- the classifier ----------

ARITH = re.compile(r"^\s*(?:what\s+is\s+|kitna\s+hota\s+hai\s+|कितना\s+)?\(?\s*-?\d+(?:\.\d+)?\s*(?:[-+*/x×÷]\s*\(?\s*-?\d+(?:\.\d+)?\s*\)?\s*)+[?=]?\s*$", re.I)
# a labour-law question that must not be read as wage facts, even though it names a month or an advance
STRONG_LEGAL = re.compile(N(
    r"medical leave|sick leave|maternity|naukri (?:ja|chali|chhoot|chhut)|job (?:ja|chali|lose)|lose (?:my|the) job|"
    r"nikal (?:denge|dega|sakta|sakte)|nikaal (?:denge|dega|sakta|sakte)|fire (?:me|kar)|fired|termination|terminate|"
    r"minimum wage|nyuntam mazdoori|\brights?\b|\badhikar\b|\bhaq\b|"
    r"\bpf\b|\besi\b|provident fund|journey allowance|\bkiraya\b|\bcommission\b|"
    r"मेडिकल (?:छुट्टी|लीव)|बीमारी की छुट्टी|नौकरी (?:जा|चली)|निकाल (?:देंगे|देगा|सकता)|न्यूनतम मज़दूरी|न्यूनतम मजदूरी|अधिकार|हक़|"
    r"किमान वेतन|नोकरी जा|રજા|લઘુત્તમ|पीएफ|ईएसआई|प्रोविडेंट फंड|कमीशन|दलाली|किराया|\bहक\b"), re.I)
WEAK_LEGAL = re.compile(N(
    r"\bleave\b|chhutti|chutti|\bsick\b|bimar|beemar|hospital|kanoon|kanun|\blaw\b|legal|kya kehta|rule|niyam|"
    r"छुट्टी|बीमार|क़ानून|कानून|नियम|सुट्टी|કાયદો"), re.I)
WAGE = re.compile(N(
    r"thekedar|theke?dar|contractor|malik|maalik|seth|supervisor|munshi|pagar|mazdoori|majdoori|majuri|salary|tankhwah|"
    r"\bwages?\b|\bpay\b|paid|payment|paisa|paise|rupay|rupees?|₹|advance|overtime|katauti|kaat|kata|deduct|baaki|baki|"
    r"\bdin\b|\bdays?\b|\broz\b|hafte|mahine|\bweek|\bmonth|kaam kiya|worked|nahi mila|nahi diya|nahi diye|not paid|unpaid|"
    r"ठेकेदार|मालिक|पगार|मज़दूरी|मजदूरी|तनख़्वाह|पैसा|पैसे|रुपये|एडवांस|ओवरटाइम|कटौती|बाकी|दिन|हफ़्ते|हफ्ते|महीने|काम किया|"
    r"ठेकेदार|मजुरी|पैसे|दिवस|आठवड|महिन|ઠેકેદાર|પગાર|મજૂરી|પૈસા|રૂપિયા|દિવસ|અઠવાડિયા|મહિના"), re.I)
# "can I get an advance in an emergency?" is a law question; "emergency mein advance chahiye" is a request, and goes to
# the emergency-advance flow (emergency.py) as before
EMERGENCY_QUESTION = re.compile(N(r"(?:emergency fund|emergency (?:mein |me )?(?:advance|paisa|paise)|इमरजेंसी)"
                                  r".*(?:mil sakta|mil sakti|milega kya|milta hai kya|can i|kya|\?|मिल सकता|मिलेगा क्या)"), re.I)
_DIGIT = re.compile(r"\d")
# medical leave and the emergency fund are law questions, not an advance request, even with "for 5 days" in them
MEDICAL = re.compile(N(
    r"medical leave|sick leave|medical emergency|emergency fund|chh?utti chahiye|chh?utti (?:leni|lena|chahie)|"
    r"bimari ki chh?utti|beemari ki chh?utti|"
    r"मेडिकल (?:छुट्टी|लीव)|बीमारी की छुट्टी|छुट्टी चाहिए|इमरजेंसी फंड|मेडिकल इमरजेंसी|वैद्यकीय रजा|आजारपणाची रजा|બીમારીની રજા|મેડિકલ રજા"), re.I)
MEDICAL_WEAK = re.compile(N(r"\b(?:bimar|beemar|bimaar|hospital|aspatal|ill)\b|बीमार|अस्पताल|हॉस्पिटल|आजारी|બીમાર|હોસ્પિટલ"), re.I)
_LEAVE = re.compile(N(r"\bleave\b|chh?utti|naukri|\bjob\b|duty|kaam pe|kaam par|छुट्टी|नौकरी|रजा|नोकरी|રજા|નોકરી"), re.I)
# an amount of money, or asking for money: the emergency-advance flow (emergency.py) as before
_MONEY_ASK = re.compile(N(r"advance|udhaar|udhar|loan|paise chahiye|paisa chahiye|rupaye chahiye|₹|rs\.?\s*\d|"
                          r"\d+\s*(?:rupaye|rupees|rupay|rs)\b|एडवांस|उधार|पैसे चाहिए|रुपये"), re.I)


def medical(text):
    """True for medical leave, sick leave or the emergency fund asked about with no money asked for ("I want medical
    leave for 5 days"): a law question. "medical emergency hai, 5000 advance chahiye" stays an advance request."""
    t = N((text or "").lower())
    if not t or _MONEY_ASK.search(t):
        return False
    return bool(MEDICAL.search(t) or (MEDICAL_WEAK.search(t) and _LEAVE.search(t)))


def _signals_from_other_languages(t):
    import lang5
    words = set(t.split())
    return bool(words & (lang5.words("day") | lang5.words("week") | lang5.words("month") | lang5.words("advance") |
                         lang5.words("paid") | lang5.words("rate_day") | lang5.words("overtime") | lang5.words("cut")))


def _rag_signals(text):
    import rag
    return rag.signals(text)


def classify(text):
    """"wage", "legal" or "offtopic". When unsure: "wage"."""
    import worker_help
    t = N((text or "").strip().lower())
    if not t:
        return "wage"                                   # an empty turn has its own reply (conversation.empty_turn)
    if ARITH.match(t) and arithmetic(t) is not None:   # "800-900" is a range the worker gives, not a sum to answer
        return "offtopic"
    if medical(text):
        return "legal"                                  # "medical leave for 5 days": the days are leave, not days worked
    numbers = bool(_DIGIT.search(t))
    if (STRONG_LEGAL.search(t) or EMERGENCY_QUESTION.search(t)) and not numbers:
        return "legal"
    if WAGE.search(t) or _signals_from_other_languages(t) or numbers or _rag_signals(text):
        # a wage-dispute subject (overtime, a cut, unpaid...) keeps the existing checked answer with its section
        return "wage"
    side = worker_help.side_topic(text)
    if side and side[0] in ("empathy", "hostile"):
        return "wage"                                   # "mera beta bimar hai", an insult: the existing one-line reply
    if WEAK_LEGAL.search(t):
        return "legal"
    if worker_help.labour_question(text):
        return "wage"                                   # "who is the labour commissioner?": the existing checked answer
    if side and side[0] in ("identity", "offtopic", "calc"):
        return "offtopic"
    from hinglish_numbers import parse_yes_no
    if parse_yes_no(text) is not None:
        return "wage"                                   # "haan?": a yes, not a question
    if len(t.split()) < 4 and worker_help._QUESTION.search(t) and not _rag_signals(text) and not worker_help.topic(text):
        return "offtopic"                               # a short question with no wage or law word ("joke sunao?")
    return "wage"


# ---------- fixed lines, nine languages (bn, kn, pa, ta, te: written by the build, no native review) ----------

LINES = {
    "hisaab": {"hi": ("Paise ka hisaab karein?", "पैसों का हिसाब करें?"), "en-mix": "Shall we work out your money?",
               "mr": "पैशांचा हिशोब करूया का?", "gu": "પૈસાનો હિસાબ કરીએ?", "bn": "টাকার হিসাব করি?", "kn": "ಹಣದ ಲೆಕ್ಕ ಮಾಡೋಣವೇ?",
               "pa": "ਪੈਸਿਆਂ ਦਾ ਹਿਸਾਬ ਕਰੀਏ?", "ta": "பணக் கணக்கு போடலாமா?", "te": "డబ్బు లెక్క చేద్దామా?"},
    "return": {"hi": ("Paise ki baat karein?", "पैसों की बात करें?"), "en-mix": "Shall we talk about your money?",
               "mr": "पैशांबद्दल बोलूया का?", "gu": "પૈસાની વાત કરીએ?", "bn": "টাকার কথা বলি?", "kn": "ಹಣದ ಬಗ್ಗೆ ಮಾತನಾಡೋಣವೇ?",
               "pa": "ਪੈਸਿਆਂ ਦੀ ਗੱਲ ਕਰੀਏ?", "ta": "பணம் பற்றிப் பேசலாமா?", "te": "డబ్బు గురించి మాట్లాడదామా?"},
    "not_wage": {"hi": ("Yeh aapke wage case ke baare mein nahi hai. Paise ki baat karein?",
                        "यह आपके मज़दूरी के केस के बारे में नहीं है। पैसों की बात करें?"),
                 "en-mix": "This is not about your wage case. Shall we talk about the money?",
                 "mr": "हे तुमच्या मजुरीच्या केसबद्दल नाही. पैशांबद्दल बोलूया का?",
                 "gu": "આ તમારા મજૂરીના કેસ વિશે નથી. પૈસાની વાત કરીએ?",
                 "bn": "এটা আপনার মজুরির কেস নিয়ে নয়। টাকার কথা বলি?",
                 "kn": "ಇದು ನಿಮ್ಮ ಕೂಲಿ ಕೇಸ್ ಬಗ್ಗೆ ಅಲ್ಲ. ಹಣದ ಬಗ್ಗೆ ಮಾತನಾಡೋಣವೇ?",
                 "pa": "ਇਹ ਤੁਹਾਡੇ ਦਿਹਾੜੀ ਦੇ ਕੇਸ ਬਾਰੇ ਨਹੀਂ ਹੈ। ਪੈਸਿਆਂ ਦੀ ਗੱਲ ਕਰੀਏ?",
                 "ta": "இது உங்கள் கூலி கேஸ் பற்றியது அல்ல. பணம் பற்றிப் பேசலாமா?",
                 "te": "ఇది మీ కూలీ కేస్ గురించి కాదు. డబ్బు గురించి మాట్లాడదామా?"},
    "identity": {"hi": ("Main PagarSaathi hoon, ek student project. Sarkari app nahi.",
                        "मैं PagarSaathi हूँ, एक स्टूडेंट प्रोजेक्ट। सरकारी ऐप नहीं।"),
                 "en-mix": "I am PagarSaathi, a student project. Not a government app.",
                 "mr": "मी PagarSaathi, एक विद्यार्थी प्रकल्प. सरकारी ॲप नाही.", "gu": "હું PagarSaathi છું, એક વિદ્યાર્થી પ્રોજેક્ટ. સરકારી એપ નથી.",
                 "bn": "আমি PagarSaathi, একটি ছাত্রদের প্রকল্প। সরকারি অ্যাপ নই।", "kn": "ನಾನು PagarSaathi, ಒಂದು ವಿದ್ಯಾರ್ಥಿ ಯೋಜನೆ. ಸರ್ಕಾರಿ ಆ್ಯಪ್ ಅಲ್ಲ.",
                 "pa": "ਮੈਂ PagarSaathi ਹਾਂ, ਇੱਕ ਵਿਦਿਆਰਥੀ ਪ੍ਰੋਜੈਕਟ। ਸਰਕਾਰੀ ਐਪ ਨਹੀਂ।", "ta": "நான் PagarSaathi, ஒரு மாணவர் திட்டம். அரசு ஆப் அல்ல.",
                 "te": "నేను PagarSaathi, ఒక విద్యార్థి ప్రాజెక్ట్. ప్రభుత్వ యాప్ కాదు."},
    # what we do, after a refusal (worker_help.SIDE's wording, without its "let's get back", which the return line asks)
    "scope": {"hi": ("Main sirf mazdoori, advance aur mazdoor ke haq mein madad karta hoon.",
                     "मैं सिर्फ़ मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ।"),
              "en-mix": "I only help with wages, advances and workers' rights.",
              "mr": "मी फक्त मजुरी, ॲडव्हान्स आणि कामगारांच्या हक्कांसाठी मदत करतो.",
              "gu": "હું ફક્ત મજૂરી, એડવાન્સ અને કામદારના હક્કો માટે મદદ કરું છું.",
              "bn": "আমি শুধু মজুরি, অগ্রিম আর শ্রমিকের অধিকার নিয়ে সাহায্য করি।",
              "kn": "ನಾನು ಕೂಲಿ, ಮುಂಗಡ ಮತ್ತು ಕಾರ್ಮಿಕರ ಹಕ್ಕುಗಳ ಬಗ್ಗೆ ಮಾತ್ರ ಸಹಾಯ ಮಾಡುತ್ತೇನೆ.",
              "pa": "ਮੈਂ ਸਿਰਫ਼ ਦਿਹਾੜੀ, ਐਡਵਾਂਸ ਅਤੇ ਮਜ਼ਦੂਰਾਂ ਦੇ ਹੱਕਾਂ ਵਿੱਚ ਮਦਦ ਕਰਦਾ ਹਾਂ।",
              "ta": "நான் கூலி, முன்பணம், தொழிலாளர் உரிமைகள் பற்றி மட்டுமே உதவுகிறேன்.",
              "te": "నేను కూలీ, అడ్వాన్స్, కార్మికుల హక్కుల విషయంలో మాత్రమే సహాయం చేస్తాను."},
    "refuse": {"hi": ("Is sawaal ka jawab main nahi de sakta.", "इस सवाल का जवाब मैं नहीं दे सकता।"),
               "en-mix": "I can't answer that question.", "mr": "या प्रश्नाचं उत्तर मी देऊ शकत नाही.",
               "gu": "આ સવાલનો જવાબ હું આપી શકતો નથી.", "bn": "এই প্রশ্নের উত্তর আমি দিতে পারি না।",
               "kn": "ಈ ಪ್ರಶ್ನೆಗೆ ನಾನು ಉತ್ತರ ಕೊಡಲಾರೆ.", "pa": "ਇਸ ਸਵਾਲ ਦਾ ਜਵਾਬ ਮੈਂ ਨਹੀਂ ਦੇ ਸਕਦਾ।",
               "ta": "இந்தக் கேள்விக்கு என்னால் பதில் சொல்ல முடியாது.", "te": "ఈ ప్రశ్నకు నేను జవాబు ఇవ్వలేను."},
    "no_thanks": {"hi": ("Theek hai, dhanyavaad. Jab chahein, wapas aakar hisaab kar sakte hain.",
                         "ठीक है, धन्यवाद। जब चाहें, वापस आकर हिसाब कर सकते हैं।"),
                  "en-mix": "All right, thank you. Come back any time to work out what you are owed.",
                  "mr": "ठीक आहे, धन्यवाद. कधीही परत येऊन हिशोब करू शकता.", "gu": "ઠીક છે, આભાર. ગમે ત્યારે પાછા આવીને હિસાબ કરી શકો છો.",
                  "bn": "ঠিক আছে, ধন্যবাদ। যখন খুশি ফিরে এসে হিসাব করতে পারেন।", "kn": "ಸರಿ, ಧನ್ಯವಾದ. ಯಾವಾಗ ಬೇಕಾದರೂ ಬಂದು ಲೆಕ್ಕ ಮಾಡಬಹುದು.",
                  "pa": "ਠੀਕ ਹੈ, ਧੰਨਵਾਦ। ਜਦੋਂ ਚਾਹੋ, ਵਾਪਸ ਆ ਕੇ ਹਿਸਾਬ ਕਰ ਸਕਦੇ ਹੋ।", "ta": "சரி, நன்றி. எப்போது வேண்டுமானாலும் வந்து கணக்கு போடலாம்.",
                  "te": "సరే, ధన్యవాదాలు. ఎప్పుడైనా తిరిగి వచ్చి లెక్క వేసుకోవచ్చు."},
    # a law question in a language the answers are not written in yet: the section and the helpline, never English
    "law_elsewhere": {"mr": "हा कामगार कायद्याचा प्रश्न आहे: {c}. इंडिया लेबरलाइन 1800-833-9020 (टोल-फ्री) तुमच्या भाषेत समजावून सांगेल.",
                      "gu": "આ શ્રમ કાયદાનો સવાલ છે: {c}. ઇન્ડિયા લેબરલાઇન 1800-833-9020 (ટોલ-ફ્રી) તમારી ભાષામાં સમજાવશે.",
                      "bn": "এটা শ্রম আইনের প্রশ্ন: {c}। ইন্ডিয়া লেবারলাইন 1800-833-9020 (টোল-ফ্রি) আপনার ভাষায় বুঝিয়ে দেবে।",
                      "kn": "ಇದು ಕಾರ್ಮಿಕ ಕಾನೂನಿನ ಪ್ರಶ್ನೆ: {c}. ಇಂಡಿಯಾ ಲೇಬರ್‌ಲೈನ್ 1800-833-9020 (ಟೋಲ್-ಫ್ರೀ) ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ವಿವರಿಸುತ್ತದೆ.",
                      "pa": "ਇਹ ਕਿਰਤ ਕਾਨੂੰਨ ਦਾ ਸਵਾਲ ਹੈ: {c}। ਇੰਡੀਆ ਲੇਬਰਲਾਈਨ 1800-833-9020 (ਟੋਲ-ਫ੍ਰੀ) ਤੁਹਾਡੀ ਭਾਸ਼ਾ ਵਿੱਚ ਸਮਝਾਏਗੀ।",
                      "ta": "இது தொழிலாளர் சட்டக் கேள்வி: {c}. இந்தியா லேபர்லைன் 1800-833-9020 (கட்டணமில்லா) உங்கள் மொழியில் விளக்கும்.",
                      "te": "ఇది కార్మిక చట్టం ప్రశ్న: {c}. ఇండియా లేబర్‌లైన్ 1800-833-9020 (టోల్-ఫ్రీ) మీ భాషలో వివరిస్తుంది."},
    "no_law": {"hi": ("Is sawaal ke liye mere paas jaancha hua kanoon nahi hai. India Labourline 1800-833-9020 (toll-free) madad kar sakti hai.",
                      "इस सवाल के लिए मेरे पास जाँचा हुआ क़ानून नहीं है। इंडिया लेबरलाइन 1800-833-9020 (टोल-फ़्री) मदद कर सकती है।"),
               "en-mix": "I don't have checked law for this question. India Labourline 1800-833-9020 (toll-free) can help.",
               "mr": "या प्रश्नासाठी माझ्याकडे तपासलेला कायदा नाही. इंडिया लेबरलाइन 1800-833-9020 (टोल-फ्री) मदत करू शकते.",
               "gu": "આ સવાલ માટે મારી પાસે ચકાસેલો કાયદો નથી. ઇન્ડિયા લેબરલાઇન 1800-833-9020 (ટોલ-ફ્રી) મદદ કરી શકે છે.",
               "bn": "এই প্রশ্নের জন্য আমার কাছে যাচাই করা আইন নেই। ইন্ডিয়া লেবারলাইন 1800-833-9020 (টোল-ফ্রি) সাহায্য করতে পারে।",
               "kn": "ಈ ಪ್ರಶ್ನೆಗೆ ನನ್ನ ಬಳಿ ಪರಿಶೀಲಿಸಿದ ಕಾನೂನು ಇಲ್ಲ. ಇಂಡಿಯಾ ಲೇಬರ್‌ಲೈನ್ 1800-833-9020 (ಟೋಲ್-ಫ್ರೀ) ಸಹಾಯ ಮಾಡಬಹುದು.",
               "pa": "ਇਸ ਸਵਾਲ ਲਈ ਮੇਰੇ ਕੋਲ ਜਾਂਚਿਆ ਕਾਨੂੰਨ ਨਹੀਂ ਹੈ। ਇੰਡੀਆ ਲੇਬਰਲਾਈਨ 1800-833-9020 (ਟੋਲ-ਫ੍ਰੀ) ਮਦਦ ਕਰ ਸਕਦੀ ਹੈ।",
               "ta": "இந்தக் கேள்விக்கு என்னிடம் சரிபார்த்த சட்டம் இல்லை. இந்தியா லேபர்லைன் 1800-833-9020 (கட்டணமில்லா) உதவும்.",
               "te": "ఈ ప్రశ్నకు నా దగ్గర ధృవీకరించిన చట్టం లేదు. ఇండియా లేబర్‌లైన్ 1800-833-9020 (టోల్-ఫ్రీ) సహాయం చేస్తుంది."},
}
# the act's name in the reply, so rag.check can match it to the retrieved section
ACT_NAMES = {
    "Code on Wages 2019": {"en-mix": "Code on Wages 2019, Section {s}", "hi": "मज़दूरी संहिता 2019, धारा {s}",
                           "mr": "वेतन संहिता 2019, कलम {s}", "gu": "વેતન સંહિતા 2019, કલમ {s}"},
    "Occupational Safety, Health and Working Conditions Code 2020": {
        "en-mix": "OSH Code 2020, Section {s}", "hi": "व्यावसायिक सुरक्षा संहिता 2020, धारा {s}",
        "mr": "व्यावसायिक सुरक्षा संहिता 2020, कलम {s}", "gu": "વ્યાવસાયિક સુરક્ષા સંહિતા 2020, કલમ {s}"},
}
RULES = ("arithmetic", "identity", "refuse", "short question")    # the off-topic cases, for /health


def entries():
    """How many curated law questions are indexed (legal_corpus_qa.json)."""
    import json
    import rag
    try:
        with open(rag.LEGAL_QA, encoding="utf-8") as f:
            return len(json.load(f)["entries"])
    except (OSError, ValueError, KeyError):
        return 0


def line(key, lang, **fmt):
    """(shown, spoken) in the session language; Hindi as (Roman, Devanagari)."""
    v = LINES[key].get(lang) or LINES[key]["en-mix"]
    if isinstance(v, tuple):
        return v[0].format(**fmt), v[1].format(**fmt)
    return (v.format(**fmt),) * 2


def _join(a, b):
    return f"{a[0]} {b[0]}", f"{a[1]} {b[1]}"


# ---------- off-topic ----------

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("not arithmetic")


def arithmetic(text):
    """"2+2" -> ("2 + 2", 4). Only numbers and + - * / (x, ×, ÷ read as * and /). No eval(); None if it is not that."""
    m = re.search(r"-?\d[\d\s.+\-*/x×÷()]*\d|\d", text or "")
    if not m:
        return None
    expr = m.group(0).replace("×", "*").replace("x", "*").replace("÷", "/")
    rng = re.fullmatch(r"\s*(\d+)-(\d+)\s*", expr)     # no spaces: "800-900" is said as a range; "7 - 9" is a sum
    if rng and 0 < int(rng.group(1)) < int(rng.group(2)):
        return None      # "800-900", "5-6": a range the worker is giving (a wage, months), never a subtraction (fuzz)
    try:
        value = _eval(ast.parse(expr, mode="eval").body)
    except (SyntaxError, ValueError, ZeroDivisionError, RecursionError):
        return None
    if abs(value) > 1e12:
        return None
    value = int(value) if float(value).is_integer() else round(value, 4)
    shown = re.sub(r"\s*([+\-*/])\s*", r" \1 ", expr).strip()
    return shown, value


def offtopic(text, lang):
    """(shown, spoken) for an off-topic first line: the sum, who we are, or a polite no; then back to the money."""
    import worker_help
    calc = arithmetic(text) if ARITH.match(N((text or "").lower())) else None
    if calc:
        head = (f"{calc[0]} = {calc[1]}.",) * 2
    elif (worker_help.side_topic(text) or ("",))[0] == "identity":
        head = line("identity", lang)
    else:
        return _join(_join(line("refuse", lang), line("scope", lang)), line("return", lang)), "refuse"
    return _join(head, line("return", lang)), ("arithmetic" if calc else "identity")


# ---------- legal ----------

# Hinglish words that carry no subject; left in, "kya ... hai" alone pulls an unrelated entry
_FILLER = set("kya hai hain ka ki ke ko mein me par to bhi aur ya main mera meri mere hum tum aap kaise kitna kitni "
              "kehta kahta kahte bolta batao bataiye milta milti milega sakta sakti sakte".split())


# Hindi-script words -> the Roman keywords in legal_corpus_qa.json. The curated questions are searched by their Roman
# (Hinglish) keywords, and the index's tokenizer splits Devanagari at the vowel signs, so a question Wispr Flow typed
# in Devanagari is searched with these words instead. Keys are written without the nukta (it is removed before lookup).
DEV_WORDS = {
    "मेडिकल": "medical", "लीव": "leave", "छुट्टी": "chhutti", "छुट्टियां": "chhutti", "छुट्टियाँ": "chhutti",
    "बीमार": "bimar", "बीमारी": "bimari", "सिक": "sick", "नौकरी": "naukri", "नोकरी": "naukri", "जॉब": "job",
    "निकाल": "nikal", "निकाल": "nikal", "निकालेंगे": "nikal denge", "निकाल": "nikal", "निकालना": "nikalna",
    "निकाला": "nikal diya", "जा": "ja", "जाएगी": "jayegi", "जायेगी": "jayegi", "चली": "chali", "महीने": "mahine", "महीना": "mahine",
    "इमरजेंसी": "emergency", "एमरजेंसी": "emergency", "फंड": "fund", "एडवांस": "advance", "अडवांस": "advance",
    "उधार": "udhaar", "लोन": "loan", "कर्ज": "karz", "कर्जा": "karz", "जरूरत": "zaroorat",
    "न्यूनतम": "nyuntam", "मजदूरी": "mazdoori", "मिनिमम": "minimum", "वेज": "wage", "महाराष्ट्र": "maharashtra",
    "मुंबई": "mumbai", "रेट": "rate", "सरकार": "sarkar", "औरत": "aurat", "औरतों": "aurat", "महिला": "mahila",
    "महिलाओं": "mahila", "बराबर": "barabar", "ओवरटाइम": "overtime", "दुगना": "dugna", "दोगुना": "dugna", "डबल": "double",
    "घंटे": "ghante", "घंटा": "ghante", "जबरदस्ती": "zabardasti", "मजबूर": "majboor", "हफ्ते": "hafte", "रविवार": "ravivar",
    "संडे": "sunday", "कटौती": "katauti", "काट": "kaat", "काटा": "kaate", "काटे": "kaate", "कटा": "kat", "जुर्माना": "jurmana",
    "फाइन": "fine", "दंड": "dand", "गैरहाजिर": "ghair haazir", "गैरहाजिरी": "ghair haazir", "एब्सेंट": "absent",
    "नकद": "nakad", "कैश": "cash", "बैंक": "bank", "यूपीआई": "upi", "कब": "kab", "टाइम": "time", "शिकायत": "shikayat",
    "कहां": "kahan", "कहाँ": "kahan", "दावा": "daava", "क्लेम": "claim", "साल": "saal", "पुराना": "purana",
    "सबूत": "saboot", "प्रूफ": "proof", "साबित": "sabit", "ठेकेदार": "thekedar", "कॉन्ट्रैक्टर": "contractor",
    "कंपनी": "company", "भाग": "bhaag", "कमीशन": "commission", "दलाली": "dalali", "फीस": "fees", "पीएफ": "pf",
    "ईएसआई": "esi", "प्रोविडेंट": "provident", "बीमा": "bima", "प्रवासी": "migrant", "दूसरे": "dusre", "राज्य": "rajya",
    "किराया": "kiraya", "गांव": "gaon", "गाँव": "gaon", "टिकट": "ticket", "ट्रेन": "train", "घर": "ghar",
    "अधिकार": "adhikar", "हक": "haq", "कानून": "kanoon", "नियम": "niyam", "इस्तीफा": "resign", "छोड़": "chhod",
    "छोड": "chhod", "छोड़ी": "chhodi", "छोडी": "chhodi", "आखिरी": "aakhri", "आराम": "rest", "पेमेंट": "payment",
}
_NUKTA = "\u093c"
DEV_WORDS = {N(k).replace(_NUKTA, ""): v for k, v in DEV_WORDS.items()}


def _roman(word):
    """A Hindi-script word as the Roman keyword the curated questions use; other words unchanged."""
    return DEV_WORDS.get(word.replace(_NUKTA, ""), word)


def legal(text, lang, close="not_wage"):
    """((shown, spoken), [hits]) for a labour-law question: the best curated answer with its section, then the offer to
    return to the money. Hits are the retrieved entries (act, section, title, source_url) for the citation check."""
    import rag
    words = [_roman(w) for w in (x.strip("?!.,।;:'\"") for x in N(text).lower().split()) if w and w not in _FILLER]
    hits = rag._safe(lambda: rag.retrieve(" ".join(words), k=2, kinds=("legal_qa",)), default=[]) or []
    if not hits:
        return _join(line("no_law", lang), line(close, lang)), []
    top = hits[0]
    names = ACT_NAMES.get(top["act"], {})
    if lang == "hi":
        body = (f"{top['answer_hi_roman']} ({names['en-mix'].format(s=top['section'])})",
                f"{top['answer_hi']} ({names['hi'].format(s=top['section'])})")
    elif lang in ("en-mix", "en"):
        body = (f"{top['answer']} ({names['en-mix'].format(s=top['section'])})",) * 2
    else:
        cite = (names.get(lang) or names["en-mix"]).format(s=top["section"])
        body = line("law_elsewhere", lang, c=cite)
    return _join(body, line(close, lang)), hits
