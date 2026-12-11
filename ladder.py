"""The escalation ladder after a saved case (Part 4). A choice the worker makes, never an automatic step.

Stage one is today's three actions (WhatsApp message, complaint draft, save). Below them one line asks "what if the
contractor refuses?"; the worker taps "Next step" or says it, and Stage Two opens: the labour office for the worker's
district, India Labourline, one NGO, a formal complaint citing two retrieved sections, and a 7-day follow-up in the
calendar. If that does not work ("still not paid", "court jaana hai") Stage Three opens: a court-ready DRAFT addressed
to the authority for the district, and a 30-day reminder marked "assumed".

Every resource comes from resources_corpus.json through rag.resources() and carries its source_url. Nothing here
invents a number: an entry the source page gave no number for says "number not verified — see URL".
"""
import re
import unicodedata
from datetime import timedelta

import rag
import reminders

STAGE_ONE, STAGE_TWO, STAGE_THREE = "STAGE_ONE_OFFERED", "STAGE_TWO_OFFERED", "STAGE_THREE_OFFERED"
STATES = (STAGE_ONE, STAGE_TWO, STAGE_THREE)
FOLLOW_DAYS, FILING_DAYS = 7, 30
HELPLINE = "1800-833-9020"
DRAFT_HEADER = "DRAFT — not legal advice. A union organiser or legal aid volunteer must review before filing."
LABOUR_DEPT_URL = "https://mahakamgar.maharashtra.gov.in/Site/1690/Contact-Us"
# the field-test areas, and the words a worker uses for them (Roman, Devanagari, and the other scripts' city names)
DISTRICTS = {
    "Mumbai": ("mumbai", "bombay", "dadar", "kurla", "andheri", "bandra", "मुंबई", "मुम्बई", "दादर", "મુંબઈ"),
    "Thane": ("thane", "mulund", "ठाणे", "थाने", "થાણે"),
    "Kalyan": ("kalyan", "dombivli", "dombivali", "कल्याण", "डोंबिवली", "કલ્યાણ"),
    "Bhiwandi": ("bhiwandi", "भिवंडी", "भिवंडी"),
    "Raigad": ("raigad", "karjat", "panvel", "khopoli", "रायगड", "कर्जत", "पनवेल", "રાયગઢ"),
}

# ---------- the new lines, in the nine languages (bn, kn, pa, ta, te: written by the build, no native review) ----------
W = {
    "q": {"hi": "ठेकेदार मना करे तो क्या करें?", "en-mix": "What if the contractor refuses?", "mr": "ठेकेदाराने नकार दिला तर काय करायचं?",
          "gu": "ઠેકેદાર ના પાડે તો શું કરવું?", "bn": "ঠিকাদার না দিলে কী করবেন?", "kn": "ಗುತ್ತಿಗೆದಾರರು ನಿರಾಕರಿಸಿದರೆ ಏನು ಮಾಡಬೇಕು?",
          "pa": "ਠੇਕੇਦਾਰ ਮਨ੍ਹਾ ਕਰੇ ਤਾਂ ਕੀ ਕਰੀਏ?", "ta": "ஒப்பந்தக்காரர் மறுத்தால் என்ன செய்வது?", "te": "కాంట్రాక్టర్ ఒప్పుకోకపోతే ఏం చేయాలి?"},
    "next": {"hi": "आगे बढ़ाइए", "en-mix": "Next step", "mr": "पुढे चला", "gu": "આગળ વધો", "bn": "পরের ধাপ", "kn": "ಮುಂದಿನ ಹಂತ",
             "pa": "ਅਗਲਾ ਕਦਮ", "ta": "அடுத்த படி", "te": "తదుపరి అడుగు"},
    "still": {"hi": "अब भी नहीं हुआ", "en-mix": "Still not paid", "mr": "अजूनही झालं नाही", "gu": "હજી પણ નથી થયું", "bn": "এখনও হয়নি",
              "kn": "ಇನ್ನೂ ಆಗಿಲ್ಲ", "pa": "ਹਾਲੇ ਵੀ ਨਹੀਂ ਹੋਇਆ", "ta": "இன்னும் ஆகவில்லை", "te": "ఇంకా కాలేదు"},
    "s2_title": {"hi": "दूसरा कदम: लेबर ऑफ़िस, हेल्पलाइन, संस्था", "en-mix": "Stage two: labour office, helpline, NGO",
                 "mr": "दुसरी पायरी: कामगार कार्यालय, हेल्पलाइन, संस्था", "gu": "બીજું પગલું: શ્રમ કચેરી, હેલ્પલાઇન, સંસ્થા",
                 "bn": "দ্বিতীয় ধাপ: শ্রম দপ্তর, হেল্পলাইন, সংস্থা", "kn": "ಎರಡನೇ ಹಂತ: ಕಾರ್ಮಿಕ ಕಚೇರಿ, ಸಹಾಯವಾಣಿ, ಸಂಸ್ಥೆ",
                 "pa": "ਦੂਜਾ ਕਦਮ: ਕਿਰਤ ਦਫ਼ਤਰ, ਹੈਲਪਲਾਈਨ, ਸੰਸਥਾ", "ta": "இரண்டாம் படி: தொழிலாளர் அலுவலகம், உதவி எண், அமைப்பு",
                 "te": "రెండో అడుగు: కార్మిక కార్యాలయం, హెల్ప్‌లైన్, సంస్థ"},
    "s2_say": {"hi": "आपके इलाके का लेबर ऑफ़िस, इंडिया लेबरलाइन और एक संस्था नीचे हैं। शिकायत भी तैयार है।",
               "en-mix": "Below are the labour office for your area, India Labourline and one organisation. The complaint is ready too.",
               "mr": "तुमच्या भागाचं कामगार कार्यालय, इंडिया लेबरलाइन आणि एक संस्था खाली आहेत. तक्रारही तयार आहे.",
               "gu": "તમારા વિસ્તારની શ્રમ કચેરી, ઇન્ડિયા લેબરલાઇન અને એક સંસ્થા નીચે છે. ફરિયાદ પણ તૈયાર છે.",
               "bn": "আপনার এলাকার শ্রম দপ্তর, ইন্ডিয়া লেবারলাইন আর একটি সংস্থা নিচে আছে। অভিযোগও তৈরি।",
               "kn": "ನಿಮ್ಮ ಪ್ರದೇಶದ ಕಾರ್ಮಿಕ ಕಚೇರಿ, ಇಂಡಿಯಾ ಲೇಬರ್‌ಲೈನ್ ಮತ್ತು ಒಂದು ಸಂಸ್ಥೆ ಕೆಳಗಿವೆ. ದೂರು ಕೂಡ ಸಿದ್ಧವಾಗಿದೆ.",
               "pa": "ਤੁਹਾਡੇ ਇਲਾਕੇ ਦਾ ਕਿਰਤ ਦਫ਼ਤਰ, ਇੰਡੀਆ ਲੇਬਰਲਾਈਨ ਅਤੇ ਇੱਕ ਸੰਸਥਾ ਹੇਠਾਂ ਹਨ। ਸ਼ਿਕਾਇਤ ਵੀ ਤਿਆਰ ਹੈ।",
               "ta": "உங்கள் பகுதியின் தொழிலாளர் அலுவலகம், இந்தியா லேபர்லைன் மற்றும் ஒரு அமைப்பு கீழே உள்ளன. புகாரும் தயார்.",
               "te": "మీ ప్రాంత కార్మిక కార్యాలయం, ఇండియా లేబర్‌లైన్ మరియు ఒక సంస్థ కింద ఉన్నాయి. ఫిర్యాదు కూడా సిద్ధం."},
    "send_line": {"hi": "यह शिकायत लेबर कमिश्नर के लिए है। इसे आप ख़ुद भेजते हैं; चाहें तो यूनियन का वॉलंटियर भेजने में मदद कर सकता है।",
                  "en-mix": "This complaint is for the labour commissioner. You send it yourself; a union volunteer can help you send it.",
                  "mr": "ही तक्रार कामगार आयुक्तांसाठी आहे. ती तुम्ही स्वतः पाठवता; हवं तर युनियनचा स्वयंसेवक पाठवायला मदत करू शकतो.",
                  "gu": "આ ફરિયાદ શ્રમ કમિશનર માટે છે. તે તમે જાતે મોકલો છો; ઇચ્છો તો યુનિયનનો સ્વયંસેવક મોકલવામાં મદદ કરી શકે.",
                  "bn": "এই অভিযোগ শ্রম কমিশনারের জন্য। এটা আপনি নিজে পাঠান; চাইলে ইউনিয়নের স্বেচ্ছাসেবক পাঠাতে সাহায্য করতে পারেন।",
                  "kn": "ಈ ದೂರು ಕಾರ್ಮಿಕ ಆಯುಕ್ತರಿಗಾಗಿ. ಇದನ್ನು ನೀವೇ ಕಳುಹಿಸುತ್ತೀರಿ; ಬೇಕಾದರೆ ಯೂನಿಯನ್ ಸ್ವಯಂಸೇವಕರು ಕಳುಹಿಸಲು ಸಹಾಯ ಮಾಡಬಹುದು.",
                  "pa": "ਇਹ ਸ਼ਿਕਾਇਤ ਕਿਰਤ ਕਮਿਸ਼ਨਰ ਲਈ ਹੈ। ਇਹ ਤੁਸੀਂ ਆਪ ਭੇਜਦੇ ਹੋ; ਚਾਹੋ ਤਾਂ ਯੂਨੀਅਨ ਦਾ ਵਲੰਟੀਅਰ ਭੇਜਣ ਵਿੱਚ ਮਦਦ ਕਰ ਸਕਦਾ ਹੈ।",
                  "ta": "இந்தப் புகார் தொழிலாளர் ஆணையருக்கானது. இதை நீங்களே அனுப்புகிறீர்கள்; வேண்டுமானால் சங்கத் தன்னார்வலர் அனுப்ப உதவலாம்.",
                  "te": "ఈ ఫిర్యాదు కార్మిక కమిషనర్ కోసం. దీన్ని మీరే పంపుతారు; కావాలంటే యూనియన్ వాలంటీర్ పంపడానికి సహాయం చేయగలరు."},
    "cal7": {"hi": "अगले हफ़्ते फिर पूछूँ?", "en-mix": "Shall I ask you again next week?", "mr": "पुढच्या आठवड्यात पुन्हा विचारू?",
             "gu": "આવતા અઠવાડિયે ફરી પૂછું?", "bn": "পরের সপ্তাহে আবার জিজ্ঞেস করব?", "kn": "ಮುಂದಿನ ವಾರ ಮತ್ತೆ ಕೇಳಲೇ?",
             "pa": "ਅਗਲੇ ਹਫ਼ਤੇ ਫਿਰ ਪੁੱਛਾਂ?", "ta": "அடுத்த வாரம் மீண்டும் கேட்கட்டுமா?", "te": "వచ్చే వారం మళ్ళీ అడగనా?"},
    "yes_cal": {"hi": "हाँ, कैलेंडर में जोड़िए", "en-mix": "Yes, add to calendar", "mr": "हो, कॅलेंडरमध्ये जोडा", "gu": "હા, કૅલેન્ડરમાં ઉમેરો",
                "bn": "হ্যাঁ, ক্যালেন্ডারে যোগ করুন", "kn": "ಹೌದು, ಕ್ಯಾಲೆಂಡರ್‌ಗೆ ಸೇರಿಸಿ", "pa": "ਹਾਂ, ਕੈਲੰਡਰ ਵਿੱਚ ਜੋੜੋ",
                "ta": "ஆம், காலண்டரில் சேர்", "te": "అవును, క్యాలెండర్‌లో చేర్చండి"},
    "s3_title": {"hi": "तीसरा कदम: कोर्ट के लिए मसौदा", "en-mix": "Stage three: court-ready draft", "mr": "तिसरी पायरी: न्यायालयासाठी मसुदा",
                 "gu": "ત્રીજું પગલું: કોર્ટ માટે મુસદ્દો", "bn": "তৃতীয় ধাপ: আদালতের জন্য খসড়া", "kn": "ಮೂರನೇ ಹಂತ: ನ್ಯಾಯಾಲಯಕ್ಕಾಗಿ ಕರಡು",
                 "pa": "ਤੀਜਾ ਕਦਮ: ਅਦਾਲਤ ਲਈ ਖਰੜਾ", "ta": "மூன்றாம் படி: நீதிமன்றத்துக்கான வரைவு", "te": "మూడో అడుగు: కోర్టు కోసం ముసాయిదా"},
    "s3_say": {"hi": "कोर्ट के लिए मसौदा तैयार है। फ़ाइल करने से पहले यूनियन या क़ानूनी मदद वाले से जँचवाइए।",
               "en-mix": "The court draft is ready. Have a union organiser or legal aid volunteer check it before filing.",
               "mr": "न्यायालयासाठी मसुदा तयार आहे. दाखल करण्याआधी युनियन किंवा कायदेशीर मदत करणाऱ्याकडून तपासून घ्या.",
               "gu": "કોર્ટ માટે મુસદ્દો તૈયાર છે. દાખલ કરતાં પહેલાં યુનિયન કે કાનૂની મદદ કરનાર પાસે તપાસાવો.",
               "bn": "আদালতের জন্য খসড়া তৈরি। জমা দেওয়ার আগে ইউনিয়ন বা আইনি সাহায্যকারীকে দিয়ে দেখিয়ে নিন।",
               "kn": "ನ್ಯಾಯಾಲಯಕ್ಕಾಗಿ ಕರಡು ಸಿದ್ಧವಾಗಿದೆ. ಸಲ್ಲಿಸುವ ಮೊದಲು ಯೂನಿಯನ್ ಅಥವಾ ಕಾನೂನು ಸಹಾಯಕರಿಂದ ಪರಿಶೀಲಿಸಿ.",
               "pa": "ਅਦਾਲਤ ਲਈ ਖਰੜਾ ਤਿਆਰ ਹੈ। ਦਾਇਰ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ ਯੂਨੀਅਨ ਜਾਂ ਕਾਨੂੰਨੀ ਮਦਦ ਵਾਲੇ ਤੋਂ ਜਾਂਚ ਕਰਵਾਓ।",
               "ta": "நீதிமன்றத்துக்கான வரைவு தயார். தாக்கல் செய்யும் முன் சங்கம் அல்லது சட்ட உதவியாளரிடம் சரிபார்த்துக்கொள்ளுங்கள்.",
               "te": "కోర్టు కోసం ముసాయిదా సిద్ధం. దాఖలు చేసే ముందు యూనియన్ లేదా న్యాయ సహాయకుడితో తనిఖీ చేయించండి."},
    "draft_header": {"hi": "मसौदा — क़ानूनी सलाह नहीं। फ़ाइल करने से पहले यूनियन या क़ानूनी मदद वाले को ज़रूर दिखाएँ।",
                     "en-mix": DRAFT_HEADER,
                     "mr": "मसुदा — कायदेशीर सल्ला नाही. दाखल करण्याआधी युनियन किंवा कायदेशीर मदत करणाऱ्याला नक्की दाखवा.",
                     "gu": "મુસદ્દો — કાનૂની સલાહ નથી. દાખલ કરતાં પહેલાં યુનિયન કે કાનૂની મદદ કરનારને જરૂર બતાવો.",
                     "bn": "খসড়া — আইনি পরামর্শ নয়। জমা দেওয়ার আগে ইউনিয়ন বা আইনি সাহায্যকারীকে অবশ্যই দেখান।",
                     "kn": "ಕರಡು — ಕಾನೂನು ಸಲಹೆ ಅಲ್ಲ. ಸಲ್ಲಿಸುವ ಮೊದಲು ಯೂನಿಯನ್ ಅಥವಾ ಕಾನೂನು ಸಹಾಯಕರಿಗೆ ಖಂಡಿತ ತೋರಿಸಿ.",
                     "pa": "ਖਰੜਾ — ਕਾਨੂੰਨੀ ਸਲਾਹ ਨਹੀਂ। ਦਾਇਰ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ ਯੂਨੀਅਨ ਜਾਂ ਕਾਨੂੰਨੀ ਮਦਦ ਵਾਲੇ ਨੂੰ ਜ਼ਰੂਰ ਦਿਖਾਓ।",
                     "ta": "வரைவு — சட்ட ஆலோசனை அல்ல. தாக்கல் செய்யும் முன் சங்கம் அல்லது சட்ட உதவியாளரிடம் கட்டாயம் காட்டுங்கள்.",
                     "te": "ముసాయిదా — న్యాయ సలహా కాదు. దాఖలు చేసే ముందు యూనియన్ లేదా న్యాయ సహాయకుడికి తప్పక చూపించండి."},
    "cal30": {"hi": "30 दिन बाद याद दिलाऊँ?", "en-mix": "Shall I remind you in 30 days?", "mr": "30 दिवसांनी आठवण करून देऊ?",
              "gu": "30 દિવસ પછી યાદ અપાવું?", "bn": "30 দিন পরে মনে করিয়ে দেব?", "kn": "30 ದಿನಗಳ ನಂತರ ನೆನಪಿಸಲೇ?",
              "pa": "30 ਦਿਨਾਂ ਬਾਅਦ ਯਾਦ ਕਰਵਾਵਾਂ?", "ta": "30 நாட்களுக்குப் பிறகு நினைவூட்டட்டுமா?", "te": "30 రోజుల తర్వాత గుర్తు చేయనా?"},
    "assumed": {"hi": "मान लिया: 30 दिन (कोई तय आख़िरी तारीख़ नहीं मिली)", "en-mix": "assumed: 30 days (no filing deadline was found)",
                "mr": "गृहीत: 30 दिवस (ठरलेली शेवटची तारीख मिळाली नाही)", "gu": "ધાર્યું: 30 દિવસ (કોઈ નક્કી છેલ્લી તારીખ મળી નથી)",
                "bn": "ধরে নেওয়া: 30 দিন (কোনো নির্দিষ্ট শেষ তারিখ পাওয়া যায়নি)", "kn": "ಊಹಿಸಲಾಗಿದೆ: 30 ದಿನ (ನಿಗದಿತ ಕೊನೆಯ ದಿನಾಂಕ ಸಿಗಲಿಲ್ಲ)",
                "pa": "ਮੰਨ ਲਿਆ: 30 ਦਿਨ (ਕੋਈ ਤੈਅ ਆਖ਼ਰੀ ਤਾਰੀਖ਼ ਨਹੀਂ ਮਿਲੀ)", "ta": "ஊகிக்கப்பட்டது: 30 நாள் (குறிப்பிட்ட கடைசி தேதி கிடைக்கவில்லை)",
                "te": "అనుకున్నది: 30 రోజులు (నిర్ణీత గడువు తేదీ దొరకలేదు)"},
    "authority": {"hi": "{d} के लिए सही प्राधिकरण — देखिए {u}", "en-mix": "appropriate authority for {d} — see {u}",
                  "mr": "{d} साठी योग्य प्राधिकरण — पहा {u}", "gu": "{d} માટે યોગ્ય સત્તાધિકારી — જુઓ {u}",
                  "bn": "{d}-এর জন্য উপযুক্ত কর্তৃপক্ষ — দেখুন {u}", "kn": "{d} ಗೆ ಸೂಕ್ತ ಪ್ರಾಧಿಕಾರ — ನೋಡಿ {u}",
                  "pa": "{d} ਲਈ ਢੁਕਵੀਂ ਅਥਾਰਟੀ — ਦੇਖੋ {u}", "ta": "{d} க்கான உரிய அதிகாரம் — பாருங்கள் {u}", "te": "{d} కోసం తగిన అధికారి — చూడండి {u}"},
    "no_number": {"hi": "नंबर पक्का नहीं — लिंक देखिए", "en-mix": "number not verified — see URL", "mr": "नंबर पडताळलेला नाही — लिंक पहा",
                  "gu": "નંબર ચકાસાયેલો નથી — લિંક જુઓ", "bn": "নম্বর যাচাই হয়নি — লিংক দেখুন", "kn": "ಸಂಖ್ಯೆ ಪರಿಶೀಲಿಸಿಲ್ಲ — ಲಿಂಕ್ ನೋಡಿ",
                  "pa": "ਨੰਬਰ ਪੱਕਾ ਨਹੀਂ — ਲਿੰਕ ਦੇਖੋ", "ta": "எண் சரிபார்க்கப்படவில்லை — இணைப்பைப் பாருங்கள்", "te": "నంబర్ ధృవీకరించలేదు — లింక్ చూడండి"},
    "call": {"hi": "कॉल करें", "en-mix": "Call", "mr": "कॉल करा", "gu": "કૉલ કરો", "bn": "ফোন করুন", "kn": "ಕರೆ ಮಾಡಿ", "pa": "ਕਾਲ ਕਰੋ",
             "ta": "அழை", "te": "కాల్ చేయండి"},
    "open": {"hi": "खोलें", "en-mix": "Open", "mr": "उघडा", "gu": "ખોલો", "bn": "খুলুন", "kn": "ತೆರೆಯಿರಿ", "pa": "ਖੋਲ੍ਹੋ", "ta": "திற", "te": "తెరవండి"},
    "pdf": {"hi": "शिकायत (PDF)", "en-mix": "Complaint (PDF)", "mr": "तक्रार (PDF)", "gu": "ફરિયાદ (PDF)", "bn": "অভিযোগ (PDF)",
            "kn": "ದೂರು (PDF)", "pa": "ਸ਼ਿਕਾਇਤ (PDF)", "ta": "புகார் (PDF)", "te": "ఫిర్యాదు (PDF)"},
    "court_pdf": {"hi": "कोर्ट का मसौदा (PDF)", "en-mix": "Court draft (PDF)", "mr": "न्यायालयाचा मसुदा (PDF)", "gu": "કોર્ટનો મુસદ્દો (PDF)",
                  "bn": "আদালতের খসড়া (PDF)", "kn": "ನ್ಯಾಯಾಲಯದ ಕರಡು (PDF)", "pa": "ਅਦਾਲਤ ਦਾ ਖਰੜਾ (PDF)", "ta": "நீதிமன்ற வரைவு (PDF)",
                  "te": "కోర్టు ముసాయిదా (PDF)"},
    "law": {"hi": "क़ानून", "en-mix": "Law", "mr": "कायदा", "gu": "કાયદો", "bn": "আইন", "kn": "ಕಾನೂನು", "pa": "ਕਾਨੂੰਨ", "ta": "சட்டம்", "te": "చట్టం"},
    "area": {"hi": "आपका इलाका", "en-mix": "Your area", "mr": "तुमचा भाग", "gu": "તમારો વિસ્તાર", "bn": "আপনার এলাকা", "kn": "ನಿಮ್ಮ ಪ್ರದೇಶ",
             "pa": "ਤੁਹਾਡਾ ਇਲਾਕਾ", "ta": "உங்கள் பகுதி", "te": "మీ ప్రాంతం"},
    "need_case": {"hi": "पहले केस सेव कीजिए, फिर अगला कदम खुलेगा।", "en-mix": "Save the case first; then the next step opens.",
                  "mr": "आधी केस सेव्ह करा, मग पुढची पायरी उघडेल.", "gu": "પહેલાં કેસ સેવ કરો, પછી આગળનું પગલું ખૂલશે.",
                  "bn": "আগে কেস সেভ করুন, তারপর পরের ধাপ খুলবে।", "kn": "ಮೊದಲು ಕೇಸ್ ಸೇವ್ ಮಾಡಿ, ನಂತರ ಮುಂದಿನ ಹಂತ ತೆರೆಯುತ್ತದೆ.",
                  "pa": "ਪਹਿਲਾਂ ਕੇਸ ਸੇਵ ਕਰੋ, ਫਿਰ ਅਗਲਾ ਕਦਮ ਖੁੱਲ੍ਹੇਗਾ।", "ta": "முதலில் கேஸை சேவ் செய்யுங்கள், பிறகு அடுத்த படி திறக்கும்.",
                  "te": "ముందు కేస్ సేవ్ చేయండి, తర్వాత తదుపరి అడుగు తెరుచుకుంటుంది."},
}
W.update({
    "self_send": {"hi": "यह शिकायत का ड्राफ़्ट है। आप ख़ुद भेज सकते हैं। लिंक यह है: {u}",
                  "en-mix": "This is a complaint draft. You can send it yourself. Here is the link: {u}",
                  "mr": "हा तक्रारीचा मसुदा आहे. तुम्ही स्वतः पाठवू शकता. लिंक ही आहे: {u}",
                  "gu": "આ ફરિયાદનો મુસદ્દો છે. તમે જાતે મોકલી શકો. લિંક આ છે: {u}",
                  "bn": "এটা অভিযোগের খসড়া। আপনি নিজে পাঠাতে পারেন। লিঙ্ক: {u}",
                  "kn": "ಇದು ದೂರಿನ ಕರಡು. ನೀವೇ ಕಳುಹಿಸಬಹುದು. ಲಿಂಕ್: {u}",
                  "pa": "ਇਹ ਸ਼ਿਕਾਇਤ ਦਾ ਖਰੜਾ ਹੈ। ਤੁਸੀਂ ਖ਼ੁਦ ਭੇਜ ਸਕਦੇ ਹੋ। ਲਿੰਕ: {u}",
                  "ta": "இது புகார் வரைவு. நீங்களே அனுப்பலாம். இணைப்பு: {u}",
                  "te": "ఇది ఫిర్యాదు ముసాయిదా. మీరే పంపవచ్చు. లింక్: {u}"},
    "copy_complaint": {"hi": "शिकायत कॉपी करें", "en-mix": "Copy the complaint text", "mr": "तक्रार कॉपी करा",
                       "gu": "ફરિયાદ કૉપી કરો", "bn": "অভিযোগ কপি করুন", "kn": "ದೂರು ಕಾಪಿ ಮಾಡಿ", "pa": "ਸ਼ਿਕਾਇਤ ਕਾਪੀ ਕਰੋ",
                       "ta": "புகாரை நகலெடு", "te": "ఫిర్యాదు కాపీ చేయండి"},
    "copy_portal": {"hi": "पोर्टल लिंक कॉपी करें", "en-mix": "Copy the portal link", "mr": "पोर्टल लिंक कॉपी करा",
                    "gu": "પોર્ટલ લિંક કૉપી કરો", "bn": "পোর্টাল লিঙ্ক কপি করুন", "kn": "ಪೋರ್ಟಲ್ ಲಿಂಕ್ ಕಾಪಿ ಮಾಡಿ",
                    "pa": "ਪੋਰਟਲ ਲਿੰਕ ਕਾਪੀ ਕਰੋ", "ta": "இணையதள இணைப்பை நகலெடு", "te": "పోర్టల్ లింక్ కాపీ చేయండి"},
    "copied_complaint": {"hi": "कंप्लेंट कॉपी हो गई।", "en-mix": "Complaint copied.", "mr": "तक्रार कॉपी झाली.",
                         "gu": "ફરિયાદ કૉપી થઈ ગઈ.", "bn": "অভিযোগ কপি হয়েছে।", "kn": "ದೂರು ಕಾಪಿ ಆಯಿತು.",
                         "pa": "ਸ਼ਿਕਾਇਤ ਕਾਪੀ ਹੋ ਗਈ।", "ta": "புகார் நகலெடுக்கப்பட்டது.", "te": "ఫిర్యాదు కాపీ అయింది."},
    "copied_portal": {"hi": "पोर्टल लिंक कॉपी हो गया।", "en-mix": "Portal link copied.", "mr": "पोर्टल लिंक कॉपी झाली.",
                      "gu": "પોર્ટલ લિંક કૉપી થઈ ગઈ.", "bn": "পোর্টাল লিঙ্ক কপি হয়েছে।", "kn": "ಪೋರ್ಟಲ್ ಲಿಂಕ್ ಕಾಪಿ ಆಯಿತು.",
                      "pa": "ਪੋਰਟਲ ਲਿੰਕ ਕਾਪੀ ਹੋ ਗਿਆ।", "ta": "இணைப்பு நகலெடுக்கப்பட்டது.", "te": "పోర్టల్ లింక్ కాపీ అయింది."},
})
LANGS = tuple(W["q"])


def word(key, lang):
    return W[key].get(lang) or W[key]["en-mix"]


def words(lang):
    """Every ladder label in one language, for the page."""
    return {k: word(k, lang) for k in W}


# ---------- the voice triggers (each language; Roman Hindi as Wispr Flow writes it) ----------
_N = lambda s: unicodedata.normalize("NFC", s)  # noqa: E731
NEXT = re.compile(_N(
    r"\b(?:aa?ge+y?|aage badh\w*|agla (?:kadam|step)|next(?: step)?|what next|contractor (?:is )?(?:not paying|refus\w*|nahi de raha)|"
    r"thekedar (?:nahi|nahin) de raha|(?:wo|woh|vo) (?:nahi|nahin) de raha|mana kar (?:diya|raha))\b|"
    r"आगे|अगला कदम|ठेकेदार (?:नहीं|नही) दे रहा|मना कर (?:दिया|रहा)|पुढे|पुढची पायरी|ठेकेदार देत नाही|नकार दिला|"
    r"આગળ|ઠેકેદાર (?:નથી આપતો|ના પાડે છે)|ના પાડી|"
    r"পরের ধাপ|ঠিকাদার দিচ্ছে না|ಮುಂದಿನ ಹಂತ|ಮುಂದೆ|ಕೊಡುತ್ತಿಲ್ಲ|ਅਗਲਾ ਕਦਮ|ਅੱਗੇ|ਨਹੀਂ ਦੇ ਰਿਹਾ|அடுத்த படி|அடுத்து|தர மறுக்கிறார்|"
    r"తదుపరి|తర్వాత ఏంటి|ఇవ్వడం లేదు"), re.I)
STILL = re.compile(_N(
    r"\b(?:ab bhi nahi (?:hua|mila)|abhi bhi nahi (?:hua|mila)|ab bhi nahin|court (?:jaa?na|ja) (?:hai|h)|court me jana|"
    r"still (?:not|no)\b|still not paid|go to court|did ?n.t work|nothing happened)|"
    r"अब भी नहीं (?:हुआ|मिला)|अभी भी नहीं|कोर्ट जाना|अजूनही (?:झालं|झाले|मिळाले) नाही|अजून झाले नाही|कोर्टात जायचं|"
    r"હજી (?:પણ )?(?:નથી થયું|નથી મળ્યા)|કોર્ટ જવું|এখনও হয়নি|এখনও পাইনি|আদালতে যাব|ಇನ್ನೂ ಆಗಿಲ್ಲ|ಇನ್ನೂ ಸಿಕ್ಕಿಲ್ಲ|ನ್ಯಾಯಾಲಯ|"
    r"ਹਾਲੇ ਵੀ ਨਹੀਂ|ਅਦਾਲਤ ਜਾਣਾ|இன்னும் ஆகவில்லை|இன்னும் கிடைக்கவில்லை|நீதிமன்றம்|ఇంకా కాలేదు|ఇంకా రాలేదు|కోర్టుకు"), re.I)


def trigger(text, stage):
    """2 or 3 when the worker asks for the next stage (by voice or typing), else None. Stage three only after two."""
    t = _N((text or "").lower())
    if stage >= 2 and STILL.search(t):
        return 3
    if stage < 2 and NEXT.search(t):
        return 2
    return None


# ---------- what each stage holds ----------

def district_of(session=None, text=None):
    """The worker's district from anything they said ("Karjat", "Dadar"), or None."""
    said = " ".join([text or ""] + [str(t.get("text") or t.get("worker") or "") for t in (session or {}).get("turns") or []])
    low = _N(said.lower())
    return next((d for d, names in DISTRICTS.items() if any(_N(n) in low for n in names)), None)


def _contact(r, lang):
    phone = r.get("phone") or ""
    verified = bool(re.search(r"\d{3}", phone)) and "not verified" not in phone
    tel = re.sub(r"[^\d+]", "", phone.split("(")[0]) if verified else None
    deva = lang in ("hi", "mr")         # the Maharashtra offices' own (Marathi) names and addresses, from the same page
    name = r.get("name_deva") if deva and r.get("name_deva") else r["name"]
    address = r.get("address_deva") if deva and r.get("address_deva") else r.get("address")
    return {"name": name, "name_en": r["name"], "address": address, "phone": phone if verified else word("no_number", lang),
            "tel": f"tel:{tel}" if tel else None, "source_url": r["source_url"], "kind": r.get("kind"),
            "last_checked": r.get("last_checked")}


def portal(lang):
    """The Maharashtra government grievance portal, from resources_corpus.json (SAMADHAN is not in the corpus)."""
    r = rag.resource("mh-grievance")
    if not r:
        return None
    deva = lang in ("hi", "mr")
    return {"name": r.get("name_deva") if deva and r.get("name_deva") else r["name"], "url": r["source_url"],
            "source_url": r["source_url"]}


def stage_two(row, lang, district=None):
    """The Stage Two pack for a saved case row. With no district known, the Commissioner of Labour's Mumbai
    headquarters (the state office) comes first."""
    found = rag.resources("thekedar paisa nahi de raha unpaid wages complaint", district or "Mumbai")
    dept = found["department"][0] if found["department"] else None
    ngo = found["ngo"][0] if found["ngo"] else None
    line = next((h for h in found["helpline"] if h["id"] == "india-labourline"), None)
    law = [{"act": c["act"], "section": c["section"], "title": c["title"], "source_url": c["source_url"]} for c in found["law"][:2]]
    return {"stage": 2, "district": district, "law": law, "department": _contact(dept, lang) if dept else None,
            "helpline": _contact(line, lang) if line else {"name": "India Labourline", "phone": HELPLINE, "tel": "tel:18008339020",
                                                           "source_url": "https://aajeevika.org/what-we-do-program/"},
            "ngo": _contact(ngo, lang) if ngo else None, "complaint": complaint_two(row, law, dept), "portal": portal(lang),
            "calendar": {"days": FOLLOW_DAYS, "ask": word("cal7", lang)}, "words": words(lang), **_date_words(row, lang)}


def _date_words(row, lang):
    """The §45 filing deadline and the §17 due date, in the worker's language, for the Stage Two / Three card
    (a key only when its dates exist; nothing is assumed)."""
    import audit
    import bill_dates
    case = audit.case_from_row(row)
    out = {"deadline": bill_dates.deadline_line(case, lang), "due": bill_dates.due_line(case, lang)}
    return {k: v for k, v in out.items() if v}


def stage_two_open(session, lang, district=None):
    """Stage Two before a case is saved (escalate.py): the same contacts, and a complaint draft from whatever was
    worked out or said so far. No reference ID, so no file links; the draft is shown as text to copy."""
    case = session.get("case") or {}
    facts = {**(session.get("facts") or {}), **{k: case[k] for k in ("days", "rate", "advance", "payments") if k in case}}
    row = {"days": facts.get("days"), "rate": facts.get("rate"), "advance": facts.get("advance"),
           "payments": facts.get("payments"), "expected": case.get("expected") or case.get("total_earned"),
           "outstanding": case.get("outstanding"), "reference_id": "not saved yet", "case_hash": "not sealed yet",
           **{k: case.get(k) for k in ("received", "wage_unit", "dispute_scope", "work_start", "work_end", "work_month",
                                       "period_breakdown", "work_weekdays", "full_month") if k in case}}
    pack = stage_two(row, lang, district)
    done = row["outstanding"] is not None
    if not done:
        known = [f"{label}: {_money(facts[k]) if k != 'days' else facts[k]}" for k, label in
                 (("days", "Days worked"), ("rate", "Daily rate"), ("advance", "Advance"), ("payments", "Paid so far"))
                 if facts.get(k) is not None]
        said = "; ".join(known) or "no numbers given yet"
        pack["complaint"] = re.sub(r"Days worked: .*Outstanding: [^\n]*", lambda m: "What the worker has said so far: " + said +
                                   ". The amount owed is not worked out yet.", pack["complaint"])
        pack["complaint"] = pack["complaint"].replace("Subject: Unpaid wages of ₹0", "Subject: Unpaid wages")
    pack.update(unsaved=True, incomplete=not done, reference_id=None, pdf=None, txt=None, ics=None)
    return pack


def stage_three(row, lang, district=None):
    found = rag.resources("thekedar paisa nahi de raha unpaid wages complaint", district)     # the same two sections
    law = [{"act": c["act"], "section": c["section"], "title": c["title"], "source_url": c["source_url"]} for c in found["law"][:2]]
    # no labour court or claims authority per district could be verified (resources_corpus.json): say so, with the link
    authority = word("authority", "en-mix").format(d=district or "your district", u=LABOUR_DEPT_URL)
    deva = {"Mumbai": "मुंबई", "Thane": "ठाणे", "Kalyan": "कल्याण", "Bhiwandi": "भिवंडी", "Raigad": "रायगड"}
    where = (deva.get(district) if lang in ("hi", "mr") else district) if district else \
        {"hi": "आपका ज़िला", "mr": "तुमचा जिल्हा", "gu": "તમારો જિલ્લો"}.get(lang, "your district")
    shown = word("authority", lang).format(d=where, u=LABOUR_DEPT_URL)
    return {"stage": 3, "district": district, "law": law, "authority": authority, "authority_shown": shown, "header": DRAFT_HEADER,
            "complaint": court_draft(row, law, authority),
            "calendar": {"days": FILING_DAYS, "ask": word("cal30", lang), "assumed": word("assumed", lang)}, "words": words(lang),
            **_date_words(row, lang)}


def _money(n):
    from wage_math import format_inr
    return format_inr(n or 0)


def _dates(case):
    """The English date lines for the office: the work period, a line per month, the payments and the sum, "This
    amount is for work from … to …", the §17 due date and the §45 filing deadline (each only when its dates exist)."""
    import bill_dates
    out = bill_dates.bill_lines(case, key="en")
    out += [x for x in (bill_dates.complaint_sentence(case, key="en"), bill_dates.due_line(case, key="en"),
                        bill_dates.deadline_line(case, key="en")) if x]
    return out


def _facts(row):
    """The confirmed account in English. A monthly or whole-week wage is said as that wage (never "Days worked: 1.
    Daily rate: ₹20,000"); a monthly wage over part of a month says the agreed days and the days worked."""
    import audit
    import drafts
    case = audit.case_from_row(row)
    if drafts._monthly(case):
        basis = drafts.case_lines(case, "en-mix")[0]
        wage = basis.replace(" · ", ". ") + "."
        part = drafts._part_month(case)
        if part:
            wage += f" Days worked: {part[2]} of {part[1]} agreed: {_money(part[0])} ÷ {part[1]} × {part[2]} = {_money(part[3])}."
    else:
        wage = f"Days worked: {case.get('days')}. Daily rate: {_money(case.get('rate'))}."
    return case, (f"{wage} Total earned: {_money(case.get('expected'))}. "
                  f"Advance: {_money(case.get('advance'))}. Paid so far: {_money(case.get('payments'))}. Outstanding: {_money(case.get('outstanding'))}.")


def complaint_two(row, law, dept):
    """The formal complaint to the labour commissioner (English, for the office), citing the two retrieved sections."""
    case, facts = _facts(row)
    to = dept["name"] + (f", {dept['address']}" if dept and dept.get("address") else "") if dept else "The Commissioner of Labour, Maharashtra"
    lines = [f"To: {to}", f"Subject: Unpaid wages of {_money(case.get('outstanding'))}", "",
             "I worked for the employer / contractor named below and have not been paid in full. The account below was confirmed by me "
             "and sealed in a tamper-evident record.", facts, *_dates(case), "", "Law referred to:"]
    lines += [f"- {c['act']}, Section {c['section']}: {c['title']} ({c['source_url']})" for c in law]
    lines += ["", f"Case ID: {row.get('reference_id')}", f"Case hash (SHA-256): {row.get('case_hash')}",
              "I request that my unpaid wages be recovered.", "", "Name, address and signature of the worker: ____________________",
              "Name and address of the employer or contractor: ____________________",
              f"Prepared with PagarSaathi. India Labourline (toll-free): {HELPLINE}."]
    return "\n".join(lines)


def court_draft(row, law, authority):
    """The Stage Three template: the confirmed calculation, the hash, two sections and the transcript, under the DRAFT header."""
    import json
    case, facts = _facts(row)
    record = json.loads(row["case_json"]) if row.get("case_json") else {}
    lines = [DRAFT_HEADER, "", f"Before: {authority}", "Application for recovery of unpaid wages (draft)", "",
             "Calculation confirmed by the worker:", facts, *_dates(case), "", "Law referred to:"]
    lines += [f"- {c['act']}, Section {c['section']}: {c['title']} ({c['source_url']})" for c in law]
    lines += ["", f"Case ID: {row.get('reference_id')}", f"Case hash (SHA-256): {row.get('case_hash')}",
              "The hash shows whether this record was changed after it was sealed; it is not proof of the facts by itself.", "",
              "Transcript of the conversation:"]
    for t in record.get("transcript", []):
        at = (t.get("at") or "")[:19].replace("T", " ")
        if t.get("worker"):
            lines.append(f"[{at}] Worker: {t['worker']}")
        if t.get("agent"):
            lines.append(f"[{at}] PagarSaathi: {t['agent']}")
    lines += ["", "Name, address and signature of the applicant: ____________________",
              "Name and address of the employer or contractor: ____________________", "", DRAFT_HEADER]
    return "\n".join(lines)


def calendar_file(row, stage):
    """The .ics for Stage Two (7 days, follow-up) or Stage Three (30 days, assumed filing reminder)."""
    days = FOLLOW_DAYS if stage == 2 else FILING_DAYS
    day = reminders.today() + timedelta(days=days)
    what = ("Follow up on the complaint to the labour office" if stage == 2 else
            "Filing reminder (assumed: 30 days; no deadline was found in the sources)")
    note = f"{what}. PagarSaathi case {row.get('reference_id')}. Outstanding {_money(row.get('outstanding'))}. India Labourline (toll-free): {HELPLINE}"
    return day, reminders.ics(row.get("reference_id") or "case", day, note)


# a number never touches the danda or full stop that ends its sentence ("बाकी ₹8,000 ।"): textsep.py
import textsep as _textsep  # noqa: E402
_textsep.wrap(__import__(__name__), ("stage_two", "stage_three", "stage_two_open", "complaint_two", "court_draft"))
