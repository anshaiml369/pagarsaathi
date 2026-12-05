"""The Wispr Flow board, the microphone fallback and the input-source labels, in the nine languages.
Wispr Flow runs on the device (Mac: double-tap Fn; iPhone: the Wispr Flow keyboard) and types into the board; the app
receives text. The microphone button records audio that Sarvam turns into text. bn, kn, pa, ta, te: written by the
build, no native review."""
SUB = "Mac: double-tap Fn · iPhone: Wispr Flow keyboard mic."
W = {
    "board_label": {"en-mix": "Speak here — Wispr Flow", "hi": "यहाँ बोलिए — Wispr Flow", "mr": "इथे बोला — Wispr Flow",
                    "gu": "અહીં બોલો — Wispr Flow", "bn": "এখানে বলুন — Wispr Flow", "kn": "ಇಲ್ಲಿ ಮಾತನಾಡಿ — Wispr Flow",
                    "pa": "ਇੱਥੇ ਬੋਲੋ — Wispr Flow", "ta": "இங்கே பேசுங்கள் — Wispr Flow", "te": "ఇక్కడ మాట్లాడండి — Wispr Flow"},
    "board_sub": {"en-mix": "Mac: double-tap Fn · iPhone: Wispr Flow keyboard mic. Your speech becomes text here.",
                  "hi": "Mac पर Fn दो बार दबाइए · iPhone पर Wispr Flow कीबोर्ड का माइक। आपकी आवाज़ यहाँ लिखावट बन जाती है।",
                  "mr": "Mac वर Fn दोनदा दाबा · iPhone वर Wispr Flow कीबोर्डचा माइक. तुमचा आवाज इथे मजकूर बनतो.",
                  "gu": "Mac પર Fn બે વાર દબાવો · iPhone પર Wispr Flow કીબોર્ડનું માઇક. તમારો અવાજ અહીં લખાણ બને છે.",
                  "bn": "Mac-এ Fn দুবার টিপুন · iPhone-এ Wispr Flow কিবোর্ডের মাইক। আপনার কথা এখানে লেখা হয়ে যায়।",
                  "kn": "Mac ನಲ್ಲಿ Fn ಎರಡು ಬಾರಿ ಒತ್ತಿ · iPhone ನಲ್ಲಿ Wispr Flow ಕೀಬೋರ್ಡ್ ಮೈಕ್. ನಿಮ್ಮ ಮಾತು ಇಲ್ಲಿ ಅಕ್ಷರವಾಗುತ್ತದೆ.",
                  "pa": "Mac ਤੇ Fn ਦੋ ਵਾਰ ਦਬਾਓ · iPhone ਤੇ Wispr Flow ਕੀਬੋਰਡ ਦਾ ਮਾਈਕ। ਤੁਹਾਡੀ ਆਵਾਜ਼ ਇੱਥੇ ਲਿਖਤ ਬਣ ਜਾਂਦੀ ਹੈ।",
                  "ta": "Mac-இல் Fn இருமுறை அழுத்துங்கள் · iPhone-இல் Wispr Flow கீபோர்டு மைக். உங்கள் பேச்சு இங்கே எழுத்தாகும்.",
                  "te": "Mac లో Fn రెండుసార్లు నొక్కండి · iPhone లో Wispr Flow కీబోర్డ్ మైక్. మీ మాట ఇక్కడ అక్షరాలుగా మారుతుంది."},
    "ptt_alt": {"en-mix": "Or speak on the phone", "hi": "या फ़ोन से बोलें", "mr": "किंवा फोनवर बोला", "gu": "અથવા ફોનથી બોલો",
                "bn": "অথবা ফোনে বলুন", "kn": "ಅಥವಾ ಫೋನ್‌ನಲ್ಲಿ ಮಾತನಾಡಿ", "pa": "ਜਾਂ ਫ਼ੋਨ ਤੇ ਬੋਲੋ", "ta": "அல்லது போனில் பேசுங்கள்",
                "te": "లేదా ఫోన్‌లో మాట్లాడండి"},
    "ptt_alt_caption": {"en-mix": "For a phone without Wispr Flow.", "hi": "जिस फ़ोन में Wispr Flow नहीं है, उसके लिए।",
                        "mr": "ज्या फोनमध्ये Wispr Flow नाही त्यासाठी.", "gu": "જે ફોનમાં Wispr Flow નથી તેના માટે.",
                        "bn": "যে ফোনে Wispr Flow নেই তার জন্য।", "kn": "Wispr Flow ಇಲ್ಲದ ಫೋನ್‌ಗಾಗಿ.",
                        "pa": "ਜਿਸ ਫ਼ੋਨ ਵਿੱਚ Wispr Flow ਨਹੀਂ ਹੈ, ਉਸ ਲਈ।", "ta": "Wispr Flow இல்லாத போனுக்கு.",
                        "te": "Wispr Flow లేని ఫోన్ కోసం."},
    "via_flow": {"en-mix": "via Wispr Flow", "hi": "Wispr Flow से", "mr": "Wispr Flow ने", "gu": "Wispr Flow થી", "bn": "Wispr Flow দিয়ে",
                 "kn": "Wispr Flow ಮೂಲಕ", "pa": "Wispr Flow ਨਾਲ", "ta": "Wispr Flow மூலம்", "te": "Wispr Flow ద్వారా"},
    "via_mic": {"en-mix": "via microphone", "hi": "माइक से", "mr": "माइकने", "gu": "માઇકથી", "bn": "মাইক দিয়ে", "kn": "ಮೈಕ್ ಮೂಲಕ",
                "pa": "ਮਾਈਕ ਨਾਲ", "ta": "மைக் மூலம்", "te": "మైక్ ద్వారా"},
    "summary": {"en-mix": "This case was recorded {x}. The product received text either way.",
                "hi": "यह केस {x} दर्ज हुआ। ऐप को दोनों तरह से लिखा हुआ टेक्स्ट ही मिलता है।",
                "mr": "ही केस {x} नोंदली गेली. ॲपला दोन्ही प्रकारे मजकूरच मिळतो.",
                "gu": "આ કેસ {x} નોંધાયો. એપને બંને રીતે લખાણ જ મળે છે.",
                "bn": "এই কেস {x} রেকর্ড হয়েছে। দুই ভাবেই অ্যাপ লেখাই পায়।",
                "kn": "ಈ ಕೇಸ್ {x} ದಾಖಲಾಗಿದೆ. ಎರಡೂ ರೀತಿಯಲ್ಲಿ ಆ್ಯಪ್‌ಗೆ ಅಕ್ಷರಗಳೇ ಸಿಗುತ್ತವೆ.",
                "pa": "ਇਹ ਕੇਸ {x} ਦਰਜ ਹੋਇਆ। ਐਪ ਨੂੰ ਦੋਵੇਂ ਤਰ੍ਹਾਂ ਲਿਖਤ ਹੀ ਮਿਲਦੀ ਹੈ।",
                "ta": "இந்த கேஸ் {x} பதிவானது. இரண்டு வழியிலும் ஆப்புக்கு எழுத்தே கிடைக்கிறது.",
                "te": "ఈ కేస్ {x} నమోదైంది. రెండు విధాలుగానూ యాప్‌కు అక్షరాలే అందుతాయి."},
    "both": {"en-mix": "via Wispr Flow and microphone", "hi": "Wispr Flow और माइक से", "mr": "Wispr Flow आणि माइकने",
             "gu": "Wispr Flow અને માઇકથી", "bn": "Wispr Flow আর মাইক দিয়ে", "kn": "Wispr Flow ಮತ್ತು ಮೈಕ್ ಮೂಲಕ",
             "pa": "Wispr Flow ਅਤੇ ਮਾਈਕ ਨਾਲ", "ta": "Wispr Flow மற்றும் மைக் மூலம்", "te": "Wispr Flow మరియు మైక్ ద్వారా"},
}
LANGS = tuple(W["via_flow"])


def words(lang):
    lang = lang if lang in LANGS else ("en-mix" if lang == "en" else "hi")
    return {k: v[lang] for k, v in W.items()}


def all_words():
    return {lang: words(lang) for lang in LANGS}


def label(source, lang):
    """The badge for one turn: "via Wispr Flow" / "via microphone" in the case's language; "" for an older turn."""
    w = words(lang)
    return {"wispr_flow": w["via_flow"], "microphone": w["via_mic"]}.get(source or "", "")
