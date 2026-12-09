"""The short status lines shown under the agent's question and spoken aloud (the worker may not read): one per kind,
in the session language. The words on screen are the words spoken.

    thinking  - a reply is on its way          ("Ek minute, main dekh raha hoon.")
    no_input  - nothing came in                ("Aapki awaaz nahi aayi. Phir se boliye.")
    wrong     - an option that does not fit    ("Yeh vikalp sahi nahi hai. Phir chuniye.")
    again     - heard, but not understood      ("Sun nahi paya, phir se boliye.")
    server    - the server could not be reached

The beta five (bn, kn, pa, ta, te) are written by the build and have no native review yet.
"""

KINDS = ("thinking", "no_input", "wrong", "again", "server")

LINES = {
    "hi": {"thinking": "एक मिनट, मैं देख रहा हूँ।", "no_input": "आपकी आवाज़ नहीं आई। फिर से बोलिए।",
           "wrong": "यह विकल्प सही नहीं है। फिर चुनिए।", "again": "सुन नहीं पाया, फिर से बोलिए।",
           "server": "सर्वर से कनेक्शन नहीं हुआ। फिर से बोलिए।"},
    "en-mix": {"thinking": "One minute, I am checking.", "no_input": "I did not hear your voice. Please say it again.",
               "wrong": "That option is not right. Please choose again.", "again": "I could not hear that, please say it again.",
               "server": "Could not connect to the server. Please say it again."},
    "mr": {"thinking": "एक मिनिट, मी बघतोय.", "no_input": "तुमचा आवाज आला नाही. पुन्हा बोला.",
           "wrong": "हा पर्याय बरोबर नाही. पुन्हा निवडा.", "again": "ऐकू आलं नाही, पुन्हा बोला.",
           "server": "सर्व्हरशी कनेक्शन झालं नाही. पुन्हा बोला."},
    "gu": {"thinking": "એક મિનિટ, હું જોઉં છું.", "no_input": "તમારો અવાજ આવ્યો નહીં. ફરી બોલો.",
           "wrong": "આ વિકલ્પ સાચો નથી. ફરી પસંદ કરો.", "again": "સંભળાયું નહીં, ફરી બોલો.",
           "server": "સર્વર સાથે કનેક્શન થયું નહીં. ફરી બોલો."},
    "bn": {"thinking": "এক মিনিট, আমি দেখছি।", "no_input": "আপনার আওয়াজ আসেনি। আবার বলুন।",
           "wrong": "এই বিকল্পটি ঠিক নয়। আবার বাছুন।", "again": "শুনতে পাইনি, আবার বলুন।",
           "server": "সার্ভারের সঙ্গে যোগাযোগ হয়নি। আবার বলুন।"},
    "kn": {"thinking": "ಒಂದು ನಿಮಿಷ, ನಾನು ನೋಡುತ್ತಿದ್ದೇನೆ.", "no_input": "ನಿಮ್ಮ ಧ್ವನಿ ಬರಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ.",
           "wrong": "ಈ ಆಯ್ಕೆ ಸರಿಯಿಲ್ಲ. ಮತ್ತೆ ಆರಿಸಿ.", "again": "ಕೇಳಿಸಲಿಲ್ಲ, ಮತ್ತೆ ಹೇಳಿ.",
           "server": "ಸರ್ವರ್ ಸಂಪರ್ಕ ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ."},
    "pa": {"thinking": "ਇੱਕ ਮਿੰਟ, ਮੈਂ ਵੇਖ ਰਿਹਾ ਹਾਂ।", "no_input": "ਤੁਹਾਡੀ ਆਵਾਜ਼ ਨਹੀਂ ਆਈ। ਫਿਰ ਬੋਲੋ।",
           "wrong": "ਇਹ ਵਿਕਲਪ ਸਹੀ ਨਹੀਂ ਹੈ। ਫਿਰ ਚੁਣੋ।", "again": "ਸੁਣਿਆ ਨਹੀਂ, ਫਿਰ ਬੋਲੋ।",
           "server": "ਸਰਵਰ ਨਾਲ ਕਨੈਕਸ਼ਨ ਨਹੀਂ ਹੋਇਆ। ਫਿਰ ਬੋਲੋ।"},
    "ta": {"thinking": "ஒரு நிமிடம், பார்க்கிறேன்.", "no_input": "உங்கள் குரல் வரவில்லை. மீண்டும் சொல்லுங்கள்.",
           "wrong": "இந்த தேர்வு சரியில்லை. மீண்டும் தேர்வு செய்யுங்கள்.", "again": "கேட்கவில்லை, மீண்டும் சொல்லுங்கள்.",
           "server": "சர்வர் இணைப்பு கிடைக்கவில்லை. மீண்டும் சொல்லுங்கள்."},
    "te": {"thinking": "ఒక్క నిమిషం, చూస్తున్నాను.", "no_input": "మీ గొంతు వినిపించలేదు. మళ్ళీ చెప్పండి.",
           "wrong": "ఈ ఎంపిక సరైనది కాదు. మళ్ళీ ఎంచుకోండి.", "again": "వినిపించలేదు, మళ్ళీ చెప్పండి.",
           "server": "సర్వర్‌తో కనెక్షన్ కాలేదు. మళ్ళీ చెప్పండి."},
}


def lines(lang):
    return LINES.get(lang) or LINES["hi"]
