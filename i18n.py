"""Agent lines in the worker's language.

Hindi (Roman shown + Devanagari spoken) is the source. Marathi, Gujarati and English have full translations
of every fixed line, the read-back, the result and the derived-number confirmation. Bengali, Tamil, Telugu and Bhojpuri are beta: the LLM policy
replies in that language, but Python's fixed lines (read-back, result, choices) stay Hindi and are
spoken with the Hindi voice, so the amounts are never in a voice that misreads them.

localise(session, line, lang) -> (line, lang_of_line). lang_of_line picks the voice.
"""
_TABLES = {}
SCRIPT = {"mr": ("\u0900", "\u097F"), "gu": ("\u0A80", "\u0AFF")}
LOCAL = ("mr", "gu", "en-mix", "bn", "kn", "pa", "ta", "te")   # languages with every fixed line translated (lang5/: no native review yet)
_MADE = set()                           # English lines built here (read-back, result, derived): already local


def _mixed(text, lang):
    """A Marathi or Gujarati line that still starts in Hinglish ("Theek hai, din 6. कन्फर्म करतो…"): the Hinglish
    pieces must be translated too (the lock allows no mixed line)."""
    if lang not in ("mr", "gu") + NEW:
        return False
    import lock
    return lock.violates(text, lang)


def _context_lines(c, lang):
    """The acknowledgement and context lines (conversation.ACKS, CONTEXT_RULES) in English, Marathi and Gujarati.
    Without these an English session showed Hinglish ("Hospital mein the, samajh sakta hoon.")."""
    A, R = c.ACKS, {r["note"] if r.get("note") else str(sorted(r["keys"]))[:20]: r for r in c.CONTEXT_RULES}
    rules = list(c.CONTEXT_RULES)
    T = {
        A["health"]: ("I am sorry to hear that, I understand. ", "हे ऐकून वाईट वाटले, मी समजू शकतो. ",
                      "આ સાંભળીને દુઃખ થયું, હું સમજી શકું છું. "),
        A["health_hospital"]: ("You were in hospital, I understand. ", "तुम्ही हॉस्पिटलमध्ये होता, मी समजू शकतो. ",
                               "તમે હોસ્પિટલમાં હતા, હું સમજી શકું છું. "),
        A["threat"]: ("Don't be afraid, we are only working out the sum. ", "घाबरू नका, आपण फक्त हिशोब काढत आहोत. ",
                      "ડરશો નહીં, આપણે ફક્ત હિસાબ કાઢી રહ્યા છીએ. "),
        A["question_identity"]: ("I am PagarSaathi, here to work out your pay. ", "मी पगार साथी, तुमच्या पगाराचा हिशोब करण्यासाठी. ",
                                 "હું પગાર સાથી, તમારા પગારનો હિસાબ કરવા માટે. "),
        A["question_cost"]: ("It is completely free; it costs nothing. ", "हे पूर्णपणे मोफत आहे, काही पैसे लागत नाहीत. ",
                             "આ બિલકુલ મફત છે, કોઈ પૈસા નથી લાગતા. "),
        A["question_privacy"]: ("Your account stays only in your case; say 'delete my case' to erase it. ",
                                "तुमचा हिशोब फक्त तुमच्या केसमध्ये राहतो; 'माझी केस डिलीट करा' म्हणून मिटवू शकता. ",
                                "તમારો હિસાબ ફક્ત તમારા કેસમાં રહે છે; 'મારો કેસ ડિલીટ કરો' કહીને ભૂંસી શકો છો. "),
        A["emotion"]: ("Don't worry, let us go one step at a time. ", "काळजी करू नका, एक एक करून पाहू. ",
                       "ચિંતા ન કરો, એક એક કરીને જોઈએ. "),
        A["legal_court"]: ("First we make an exact account; the complaint draft is built from it. ",
                           "आधी पक्का हिशोब करू; त्यावरूनच तक्रारीचा मसुदा बनेल. ",
                           "પહેલાં પાકો હિસાબ બનાવીએ; તેના પરથી જ ફરિયાદનો મુસદ્દો બનશે. "),
        A["legal_proof"]: ("The account is saved with a Case ID; that is your record. ",
                           "हिशोब केस आयडीसह सेव्ह होईल, तोच तुमचा रेकॉर्ड आहे. ",
                           "હિસાબ કેસ આઈડી સાથે સેવ થશે, એ જ તમારો રેકોર્ડ છે. "),
        A["legal_refusal"]: ("If the contractor refuses, you can make a complaint draft from the card. ",
                             "ठेकेदाराने नकार दिला तर कार्डवरून तक्रारीचा मसुदा बनवू शकता. ",
                             "ઠેકેદાર ના પાડે તો કાર્ડ પરથી ફરિયાદનો મુસદ્દો બનાવી શકો છો. "),
        A["legal_when"]: ("When you get paid is up to the contractor; we prepare the account and the message. ",
                          "पैसे कधी मिळतील हे ठेकेदारावर आहे; आपण हिशोब आणि मेसेज तयार करतो. ",
                          "પૈસા ક્યારે મળશે એ ઠેકેદાર પર છે; આપણે હિસાબ અને મેસેજ તૈયાર કરીએ છીએ. "),
        A["wage_raise"]: ("Before a raise, let us settle what is still owed. ", "पगारवाढीआधी, जे बाकी आहे त्याचा हिशोब पक्का करू. ",
                          "પગાર વધારા પહેલાં, જે બાકી છે તેનો હિસાબ પાકો કરીએ. "),
        A["fear"]: ("There is nothing to fear; we are only working out the sum. ",
                    "घाबरण्याचं काही कारण नाही, आपण फक्त हिशोब काढत आहोत. ",
                    "ડરવાની કોઈ વાત નથી, આપણે ફક્ત હિસાબ કાઢી રહ્યા છીએ. "),
        A["question_govt"]: ("This is not a government app; I am PagarSaathi, here to work out your pay. ",
                             "हे सरकारी ॲप नाही; मी पगार साथी, तुमच्या पगाराचा हिशोब करण्यासाठी. ",
                             "આ સરકારી એપ નથી; હું પગાર સાથી, તમારા પગારનો હિસાબ કરવા માટે. "),
        A["absconded"]: ("Even if the contractor has gone, an exact account and a complaint draft will help. ",
                         "ठेकेदार गायब झाला तरी पक्का हिशोब आणि तक्रारीचा मसुदा उपयोगी पडेल. ",
                         "ઠેકેદાર ગાયબ થાય તો પણ પાકો હિસાબ અને ફરિયાદનો મુસદ્દો કામ આવશે. "),
        A["private_loan"]: ("That is a separate loan; it will not count against your wages. ",
                            "ते वेगळे उधार आहे, ते मजुरीत धरणार नाही. ", "એ અલગ ઉધાર છે, તેને મજૂરીમાં નહીં ગણીએ. "),
        A["market_rate"]: ("Not the market rate: we count what was agreed with you. ",
                           "बाजारभाव नाही, तुमच्याशी जे ठरले तेच धरू. ", "બજાર ભાવ નહીં, તમારી સાથે જે નક્કી થયું તે જ ગણીશું. "),
        rules[0]["ack"]: ("I am sorry to hear that. We count only the days you worked. ",
                          "हे ऐकून वाईट वाटले. फक्त काम केलेले दिवसच धरू. ", "આ સાંભળીને દુઃખ થયું. ફક્ત કામ કરેલા દિવસો જ ગણીશું. "),
        rules[0]["days"]: ("I am sorry to hear that; take care. Leaving out the hospital or sick days, how many days did you work?",
                           "हे ऐकून वाईट वाटले, काळजी घ्या. हॉस्पिटल किंवा आजारपणाचे दिवस सोडून, किती दिवस काम केलं?",
                           "આ સાંભળીને દુઃખ થયું, કાળજી લો. હોસ્પિટલ કે બીમારીના દિવસો છોડીને, કેટલા દિવસ કામ કર્યું?"),
        rules[1]["ack"]: ("Understood. A loan cut from your wages counts as an advance. ",
                          "समजलं. मजुरीतून कापलेलं उधार ॲडव्हान्समध्ये धरू. ", "સમજાયું. મજૂરીમાંથી કપાયેલું ઉધાર એડવાન્સમાં ગણીશું. "),
        rules[2]["ack"]: ("You have been with them for years, I understand. We count only the time you were not paid. ",
                          "इतकी वर्षं सोबत आहात, मी समजू शकतो. ज्या काळाचे पैसे बाकी आहेत, तेवढेच धरू. ",
                          "આટલાં વર્ષથી સાથે છો, હું સમજી શકું છું. જે સમયના પૈસા બાકી છે, એટલા જ ગણીશું. "),
        rules[2]["days"]: ("A long time together. For the time you were not paid, like last week or month, how many days did you work?",
                           "खूप जुनी साथ आहे. ज्या काळाचे पैसे बाकी आहेत, जसे मागचा आठवडा किंवा महिना, त्यात किती दिवस काम केलं?",
                           "લાંબો સાથ છે. જે સમયના પૈસા બાકી છે, જેમ કે ગયું અઠવાડિયું કે મહિનો, તેમાં કેટલા દિવસ કામ કર્યું?"),
        rules[3]["days"]: ("All right. How many days did you actually work that month? Leave out the days off.",
                           "ठीक आहे. त्या महिन्यात खरंच किती दिवस काम केलं? सुट्टीचे दिवस सोडून सांगा.",
                           "ઠીક છે. એ મહિનામાં ખરેખર કેટલા દિવસ કામ કર્યું? રજાના દિવસો છોડીને કહો."),
        rules[4]["days"]: ("How many days a week did you work, six or seven? Or just say how many days you went.",
                           "आठवड्यात किती दिवस काम केलं, सहा की सात? किंवा जितके दिवस गेलात तितके सांगा.",
                           "અઠવાડિયે કેટલા દિવસ કામ કર્યું, છ કે સાત? અથવા જેટલા દિવસ ગયા એટલા કહો."),
    }
    i = {"en-mix": 0, "mr": 1, "gu": 2}[lang]
    return {k: v[i] for k, v in T.items()}


def _in_script(text, lang):
    if lang == "en-mix":                # Latin, like Hinglish: only lines this module built count
        return text in _MADE
    lo, hi = SCRIPT[lang]
    return any(lo <= ch <= hi for ch in text)


def _made(text):
    _MADE.add(text)
    return (text, text)


def _table(lang="mr"):
    """Hindi shown text -> (shown, spoken) in `lang`. Built lazily (conversation imports us)."""
    if lang in _TABLES:
        return _TABLES[lang]
    import conversation as c
    if lang in NEW:
        m = lang5.table(c, lang)
        m.update(lang5.context(c, lang))
    else:
        m = {"mr": _MR_LINES, "gu": _GU_LINES, "en-mix": _EN_LINES}[lang](c)
        m.update(_context_lines(c, lang))
    _TABLES[lang] = {hi[0]: (t, t) for hi, t in m.items()}
    return _TABLES[lang]


def _MR_LINES(c):
    return {
        c.GREETING: "नमस्कार, मी पगार साथी. सांगा, पैशांबद्दल काय अडचण आहे?",
        c.STATES[c.ASK_DAYS]["question_hi"]: "तुम्ही किती दिवस काम केलं?",
        c.STATES[c.ASK_DAYS]["simpler"]: "किती दिवस काम केलं? फक्त आकडा सांगा, जसं सहा दिवस.",
        c.STATES[c.ASK_DAYS]["example"]: "आठवड्याचा विचार करा: ज्या आठवड्याचे पैसे बाकी आहेत, त्यात किती दिवस कामाला गेलात?",
        c.STATES[c.ASK_RATE]["question_hi"]: "मजुरी कशी ठरली होती — महिन्याची, आठवड्याची, की रोजची?",
        c.STATES[c.ASK_RATE]["simpler"]: "पैसे महिन्याचे ठरले होते, आठवड्याचे, की रोजचे? आणि किती? जसं महिन्याचे दहा हजार.",
        c.STATES[c.ASK_RATE]["example"]: "ठेकेदाराने पैसे कसे सांगितले होते: महिन्याचे, आठवड्याचे, की रोजचे? रुपयेही सांगा.",
        c.STATES[c.ASK_ADVANCE]["question_hi"]: "आधी काही ॲडव्हान्स मिळाला होता का?",
        c.STATES[c.ASK_ADVANCE]["simpler"]: "कामाच्या आधी किती पैसे मिळाले होते? नसतील तर नाही म्हणा.",
        c.STATES[c.ASK_ADVANCE]["example"]: "काम सुरू होण्याआधी किंवा मध्ये, मजुरीतून कापले जाणारे किती पैसे घेतले होते?",
        c.STATES[c.ASK_PAYMENTS]["question_hi"]: "आतापर्यंत किती पैसे मिळाले?",
        c.STATES[c.ASK_PAYMENTS]["simpler"]: "ॲडव्हान्स सोडून आतापर्यंत किती रुपये मिळाले? काही नाही मिळालं तर नाही म्हणा.",
        c.STATES[c.ASK_PAYMENTS]["example"]: "या कामासाठी हातात किती रुपये आले आहेत? काही नाही आलं तर काही नाही म्हणा.",
        c.STATES[c.CONFIRM]["simpler"]: "हे सगळं बरोबर आहे का? हो किंवा नाही म्हणा.",
        c.STATES[c.ASK_SEND]["simpler"]: "कोणती कामं करू? जसं: तिन्ही करा, मेसेज आणि सेव्ह, किंवा फक्त सेव्ह.",
        c.RESTART: "ठीक आहे, पुन्हा सुरू करूया. तुम्ही किती दिवस काम केलं?",
        c.PREVIEW: "हा मेसेज आहे. बघून घ्या, मग व्हॉट्सॲपवर पाठवा हे बटण दाबा.",
        c.NO_SEND: "ठीक आहे, मेसेज पाठवत नाही. तुमचा हिशोब स्क्रीनवर आहे.",
        c.SENT: "व्हॉट्सॲप उघडलं आहे. मेसेज पाठवा. धन्यवाद.",
        c.DONE_LINE: "हिशोब झाला. धन्यवाद.",
        c.CHOICES: "खाली तीन कामं आहेत: व्हॉट्सॲप मेसेज, तक्रारीचा मसुदा, केस सेव्ह. हवी ती निवडा, एकापेक्षा जास्तही, मग करून द्या दाबा.",
        c.SAVED: "केस सेव्ह झाली. हॅश कार्डवर आहे. नंतर मेसेज किंवा तक्रारही करू शकता.",
        c.ESCALATED: "तक्रारीचा मसुदा स्क्रीनवर आहे. कॉपी करून समाधान पोर्टलवर किंवा कामगार कार्यालयात द्या.",
        c.EXTRAS_Q: "ठीक आहे. किती तास ओव्हरटाइम केला, एका तासाचे किती, आणि किती कपात झाली?",
        c.EXTRAS_SIMPLER: "जसं: दहा तास ओव्हरटाइम, शंभर रुपये तास, दोनशे कपात. काही नसेल तर नाही म्हणा.",
        c.FOLLOWUP_Q: "नमस्कार, पगार साथी पुन्हा. मागच्या केसबद्दल: ठेकेदार किंवा मॅनेजर काय म्हणाले?",
        c.DELETE_ASK: "नक्की केस डिलीट करू? ती परत येणार नाही. हो किंवा नाही म्हणा.",
        c.DELETED: "केस डिलीट झाली. तिचा कोणताही रेकॉर्ड आता नाही.",
        c.NOT_DELETED: "ठीक आहे, केस डिलीट केली नाही. ",
        c.NO_CASE: "आत्ता कोणतीही सेव्ह केलेली केस नाही. ",
        c.ASSIST_NUMBER: "काही हरकत नाही. एखाद्या साथीदाराची मदत घ्या. ",
        c.ASSIST_ZERO: "काही हरकत नाही, आत्तासाठी शून्य धरूया. कन्फर्म करताना बदलू शकता. ",
        c.WHAT_WRONG: "काय चुकलं? दिवस, रोजची मजुरी, ॲडव्हान्स की मिळालेले पैसे: बरोबर आकडा सांगा.",
        c.EDIT_OPEN: "काही हरकत नाही. खाली आकडे बदला, मग पुन्हा हिशोब दाबा.",
        c.SORRY: "माफ करा, नीट समजलं नाही. ",
        c.HELPLINE: "आत्ता पूर्ण हिशोब झाला नाही. तुम्ही सांगितलेलं स्क्रीनवर आहे. एखादा साथीदार, युनियन किंवा "
                    "इंडिया लेबरलाइन 1800-833-9020 कडून मदत घ्या.",
    }


def _GU_LINES(c):
    return {
        c.GREETING: "નમસ્તે, હું પગાર સાથી છું. કહો, પૈસાને લઈને શી તકલીફ છે?",
        c.STATES[c.ASK_DAYS]["question_hi"]: "તમે કેટલા દિવસ કામ કર્યું?",
        c.STATES[c.ASK_DAYS]["simpler"]: "કેટલા દિવસ કામ કર્યું? ફક્ત આંકડો કહો, જેમ કે છ દિવસ.",
        c.STATES[c.ASK_DAYS]["example"]: "અઠવાડિયાનો વિચાર કરો: જે અઠવાડિયાના પૈસા બાકી છે, તેમાં કેટલા દિવસ કામે ગયા?",
        c.STATES[c.ASK_RATE]["question_hi"]: "મજૂરી કેવી રીતે નક્કી થઈ હતી — મહિનાની, અઠવાડિયાની, કે રોજની?",
        c.STATES[c.ASK_RATE]["simpler"]: "પૈસા મહિનાના નક્કી હતા, અઠવાડિયાના, કે રોજના? અને કેટલા? જેમ કે મહિનાના દસ હજાર.",
        c.STATES[c.ASK_RATE]["example"]: "ઠેકેદારે પૈસા કેવી રીતે કહ્યા હતા: મહિનાના, અઠવાડિયાના, કે રોજના? રૂપિયા પણ કહો.",
        c.STATES[c.ASK_ADVANCE]["question_hi"]: "પહેલાં કોઈ એડવાન્સ મળ્યો હતો?",
        c.STATES[c.ASK_ADVANCE]["simpler"]: "કામ પહેલાં કેટલા પૈસા મળ્યા હતા? ન મળ્યા હોય તો ના કહો.",
        c.STATES[c.ASK_ADVANCE]["example"]: "કામ શરૂ થતાં પહેલાં કે વચ્ચે, મજૂરીમાંથી કપાવાના કેટલા પૈસા લીધા હતા?",
        c.STATES[c.ASK_PAYMENTS]["question_hi"]: "અત્યાર સુધી કેટલા પૈસા મળ્યા?",
        c.STATES[c.ASK_PAYMENTS]["simpler"]: "એડવાન્સ સિવાય અત્યાર સુધી કેટલા રૂપિયા મળ્યા? કંઈ ન મળ્યું હોય તો ના કહો.",
        c.STATES[c.ASK_PAYMENTS]["example"]: "આ કામ માટે હાથમાં કેટલા રૂપિયા આવ્યા છે? કંઈ ન આવ્યું હોય તો કંઈ નહીં કહો.",
        c.STATES[c.CONFIRM]["simpler"]: "આ બધું બરાબર છે? હા કે ના કહો.",
        c.STATES[c.ASK_SEND]["simpler"]: "કયાં કામ કરું? જેમ કે: ત્રણેય કરો, મેસેજ અને સેવ, કે ફક્ત સેવ.",
        c.RESTART: "ઠીક છે, ફરીથી શરૂ કરીએ. તમે કેટલા દિવસ કામ કર્યું?",
        c.PREVIEW: "આ મેસેજ છે. જોઈ લો, પછી વોટ્સએપ પર મોકલો બટન દબાવો.",
        c.NO_SEND: "ઠીક છે, મેસેજ મોકલતો નથી. તમારો હિસાબ સ્ક્રીન પર છે.",
        c.SENT: "વોટ્સએપ ખૂલ્યું છે. મેસેજ મોકલો. આભાર.",
        c.DONE_LINE: "હિસાબ થઈ ગયો. આભાર.",
        c.CHOICES: "નીચે ત્રણ કામ છે: વોટ્સએપ મેસેજ, ફરિયાદનો મુસદ્દો, કેસ સેવ. જે જોઈએ તે પસંદ કરો, એકથી વધુ પણ, પછી કરી આપો દબાવો.",
        c.SAVED: "કેસ સેવ થયો. હેશ કાર્ડ પર છે. પછી મેસેજ કે ફરિયાદ પણ કરી શકો.",
        c.ESCALATED: "ફરિયાદનો મુસદ્દો સ્ક્રીન પર છે. કૉપી કરીને સમાધાન પોર્ટલ પર કે શ્રમ કચેરીમાં આપો.",
        c.EXTRAS_Q: "ઠીક છે. કેટલા કલાક ઓવરટાઇમ કર્યો, એક કલાકના કેટલા, અને કેટલી કપાત થઈ?",
        c.EXTRAS_SIMPLER: "જેમ કે: દસ કલાક ઓવરટાઇમ, સો રૂપિયા કલાક, બસો કપાત. કંઈ ન હોય તો ના કહો.",
        c.FOLLOWUP_Q: "નમસ્તે, પગાર સાથી ફરીથી. ગયા કેસ વિશે: ઠેકેદાર કે મેનેજરે શું કહ્યું?",
        c.DELETE_ASK: "ખરેખર કેસ ડિલીટ કરું? તે પાછો નહીં આવે. હા કે ના કહો.",
        c.DELETED: "કેસ ડિલીટ થયો. તેનો કોઈ રેકોર્ડ હવે નથી.",
        c.NOT_DELETED: "ઠીક છે, કેસ ડિલીટ કર્યો નથી. ",
        c.NO_CASE: "અત્યારે કોઈ સેવ કરેલો કેસ નથી. ",
        c.ASSIST_NUMBER: "કોઈ વાંધો નહીં. કોઈ સાથીની મદદ લો. ",
        c.ASSIST_ZERO: "કોઈ વાંધો નહીં, અત્યારે શૂન્ય ગણીએ. કન્ફર્મ કરતી વખતે બદલી શકો. ",
        c.WHAT_WRONG: "શું ખોટું છે? દિવસ, રોજની મજૂરી, એડવાન્સ કે મળેલા પૈસા: સાચો આંકડો કહો.",
        c.EDIT_OPEN: "કોઈ વાંધો નહીં. નીચે આંકડા બદલો, પછી ફરી હિસાબ દબાવો.",
        c.SORRY: "માફ કરજો, બરાબર સમજાયું નહીં. ",
        c.HELPLINE: "અત્યારે પૂરો હિસાબ થયો નથી. તમે કહ્યું તે સ્ક્રીન પર છે. કોઈ સાથી, યુનિયન કે "
                    "ઇન્ડિયા લેબરલાઇન 1800-833-9020 પાસેથી મદદ લો.",
    }


def _EN_LINES(c):
    return {
        c.GREETING: "Hello, I am PagarSaathi. Tell me, what is the problem with your pay?",
        c.STATES[c.ASK_DAYS]["question_hi"]: "How many days did you work?",
        c.STATES[c.ASK_DAYS]["simpler"]: "How many days did you work? Just say the number, like six days.",
        c.STATES[c.ASK_DAYS]["example"]: "Think of one week: in the week you were not paid for, how many days did you go to work?",
        c.STATES[c.ASK_RATE]["question_hi"]: "How was the wage fixed — per month, per week, or per day?",
        c.STATES[c.ASK_RATE]["simpler"]: "Was the pay fixed per month, per week, or per day? And how much? Like ten thousand a month.",
        c.STATES[c.ASK_RATE]["example"]: "How did the contractor fix the pay: per month, per week, or per day? Say the rupees too.",
        c.STATES[c.ASK_ADVANCE]["question_hi"]: "Did you get any advance before?",
        c.STATES[c.ASK_ADVANCE]["simpler"]: "How much money did you get before the work? If none, say no.",
        c.STATES[c.ASK_ADVANCE]["example"]: "Before or during the work, how much money did you take that comes out of your wages?",
        c.STATES[c.ASK_PAYMENTS]["question_hi"]: "How much have you received so far?",
        c.STATES[c.ASK_PAYMENTS]["simpler"]: "Leaving out the advance, how many rupees have you received so far? If nothing, say no.",
        c.STATES[c.ASK_PAYMENTS]["example"]: "How many rupees have come into your hand for this work? If nothing, say nothing.",
        c.STATES[c.CONFIRM]["simpler"]: "Is all of this correct? Say yes or no.",
        c.STATES[c.ASK_SEND]["simpler"]: "Which ones — message, complaint, save, or all three?",
        c.RESTART: "All right, let us start again. How many days did you work?",
        c.PREVIEW: "Here is the message. Check it, then press the Send on WhatsApp button.",
        c.NO_SEND: "All right, I will not send the message. Your account is on the screen.",
        c.SENT: "WhatsApp is open. Send the message. Thank you.",
        c.DONE_LINE: "The account is done. Thank you.",
        c.CHOICES: "Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.",
        c.SAVED: "The case is saved. The hash is on the card. You can still send a message or a complaint later.",
        c.ESCALATED: "The complaint draft is on the screen. Copy it and give it on the Samadhan portal or at the labour office.",
        c.EXTRAS_Q: "All right. How many hours of overtime, how much per hour, and how much was deducted?",
        c.EXTRAS_SIMPLER: "Like: ten hours overtime, one hundred rupees an hour, two hundred deducted. If none, say no.",
        c.FOLLOWUP_Q: "Hello, PagarSaathi again. About the last case: what did the contractor or manager say?",
        c.DELETE_ASK: "Should I really delete the case? It cannot come back. Say yes or no.",
        c.DELETED: "The case is deleted. There is no record of it now.",
        c.NOT_DELETED: "All right, the case is not deleted. ",
        c.NO_CASE: "There is no saved case right now. ",
        c.ASSIST_NUMBER: "No problem. Take help from a friend. ",
        c.ASSIST_ZERO: "No problem, let us take zero for now. You can change it when you confirm. ",
        c.WHAT_WRONG: "What is wrong? Days, daily pay, advance or money received: say the right number.",
        c.EDIT_OPEN: "No problem. Change the numbers below, then press Recalculate.",
        c.SORRY: "Sorry, I did not understand that well. ",
        c.HELPLINE: "The full account is not done yet. What you said is on the screen. Take help from a friend, a union or "
                    "India Labourline 1800-833-9020.",
    }


# Lines Python builds at run time around a number ("Theek hai, mile 90300. ", "Roz 700. ",
# "Aapne pehle chhe din kaha, ab paanch din: kaunsa sahi hai?"): rebuilt in the session language.
import re as _re

_SLOT = {"din": "days", "roz": "rate", "advance": "advance", "mile": "payments", "rupaye roz": "rate"}
_OK = {"mr": "ठीक आहे, ", "gu": "ઠીક છે, ", "en-mix": "All right, "}
_MONTHS_RANGE = {"en-mix": "{a} or {b} months — for how many months is your pay still owed?",
                 "mr": "{a} की {b} महिने — किती महिन्यांचे पैसे बाकी आहेत?",
                 "gu": "{a} કે {b} મહિના — કેટલા મહિનાના પૈસા બાકી છે?"}
_WHICH = {"mr": "आधी {o}, आता {n}: कोणतं बरोबर आहे?", "gu": "પહેલાં {o}, હવે {n}: કયું સાચું છે?",
          "en-mix": "Earlier you said {o}, now {n}: which one is right?"}
_DYN = (
    ("ok", _re.compile(r"Theek hai, (din|roz|advance|mile) (\d+)\. ?")),
    ("ok_first", _re.compile(r"Theek hai, (\d+) (din|rupaye roz)\. ?")),
    ("also", _re.compile(r"(Din|Roz|Advance|Mile) (\d+)\. ?")),
    ("fixed", _re.compile(r"Theek hai, (din|roz|advance|mile) ([a-z ]+?) kar diya\. ?")),
    ("months_range", _re.compile(r"(\d+) ya (\d+) mahine — kitne mahine ka paisa baaki hai\? ?")),
    ("which", _re.compile(r"Aapne pehle ([a-z ]+?) (din|roz|advance|mile) kaha, ab ([a-z ]+?) (?:din|roz|advance|mile): "
                          r"kaunsa sahi hai\?")),
)


# Run-time and second-try lines that had no translation: an English, Marathi or Gujarati session got them in Hinglish, or
# (when the lock caught it) "please say that once more", so the worker could not answer (found with the case K5 loan
# question). (pattern, English, Marathi, Gujarati); {0}, {1} are the groups, described by _said_part where they are words.
_V = r"(\d[\d,.\-]*)"
_PART_SAID = r"((?:hafte mein )?\d[\d,.\-]*(?: (?:din|roz|hafte ke|mahine ke|trip ke|ghante ke|mahina|mahine|hafta|hafte))?)"
_MORE = tuple((_re.compile(rx), {"en-mix": en, "mr": mr, "gu": gu}) for rx, en, mr, gu in (
    (rf"Kya woh {_V} rupaye aapki mazdoori mein se kaate gaye ya katenge\? ?",
     "Was that {0} rupees cut from your wages, or will it be?", "ते {0} रुपये तुमच्या मजुरीतून कापले का, किंवा कापणार आहेत का?",
     "તે {0} રૂપિયા તમારી મજૂરીમાંથી કપાયા કે કપાશે?"),
    (rf"Theek hai, {_V} advance mein gine\. ?", "All right, {0} counted as advance.", "ठीक आहे, {0} ॲडव्हान्समध्ये धरले.",
     "ઠીક છે, {0} એડવાન્સમાં ગણ્યા."),
    (r"Theek hai, woh alag udhaar hai, mazdoori mein nahi ginenge\. ?",
     "All right, that is a separate loan; it will not count against your wages.", "ठीक आहे, ते वेगळं उधार आहे, मजुरीत धरणार नाही.",
     "ઠીક છે, તે અલગ ઉધાર છે, મજૂરીમાં નહીં ગણીએ."),
    (r"Theek hai, woh alag udhaar hai; mazdoori ka advance 0 likhta hoon\. ?",
     "All right, that is a separate loan; I will write the advance as 0.", "ठीक आहे, ते वेगळं उधार आहे; मजुरीचा ॲडव्हान्स 0 लिहितो.",
     "ઠીક છે, તે અલગ ઉધાર છે; મજૂરીનો એડવાન્સ 0 લખું છું."),
    (r"To mazdoori ka advance 0 likhta hoon\. ?", "So I will write the advance as 0.", "मग मजुरीचा ॲडव्हान्स 0 लिहितो.",
     "તો મજૂરીનો એડવાન્સ 0 લખું છું."),
    (r"Theek hai, koi advance nahi\. ?", "All right, no advance.", "ठीक आहे, ॲडव्हान्स नाही.", "ઠીક છે, કોઈ એડવાન્સ નહીં."),
    (rf"Theek hai, mile {_V}\. ?", "All right, {0} received.", "ठीक आहे, {0} मिळाले.", "ઠીક છે, {0} મળ્યા."),
    (r"Pakka yaad na ho to aise boliye: kitne hafte ya mahine kaam kiya, aur hafte mein kitne din\? ?",
     "If you are not sure, say it this way: how many weeks or months did you work, and how many days a week?",
     "नक्की आठवत नसेल तर असं सांगा: किती आठवडे किंवा महिने काम केलं, आणि आठवड्यात किती दिवस?",
     "પાકું યાદ ન હોય તો આમ કહો: કેટલાં અઠવાડિયાં કે મહિના કામ કર્યું, અને અઠવાડિયામાં કેટલા દિવસ?"),
    (r"Roz, hafte ya mahine ka, jaise bhi paisa tay hua tha, waise hi boliye\. Hisaab main kar lunga\. ?",
     "By the day, the week or the month: say it the way the pay was agreed. I will do the sum.",
     "रोजचे, आठवड्याचे किंवा महिन्याचे, जसे पैसे ठरले होते तसेच सांगा. हिशोब मी करतो.",
     "રોજના, અઠવાડિયાના કે મહિનાના, જેમ પૈસા નક્કી થયા હતા તેમ જ કહો. હિસાબ હું કરી લઈશ."),
    (r"Thekedar se kabhi beech mein paise uthaye the\? Haan to kitne, nahi to boliye nahi\. ?",
     "Did you ever take money from the contractor during the work? If yes, how much; if not, say no.",
     "ठेकेदाराकडून मध्ये कधी पैसे उचलले होते का? हो असेल तर किती, नसेल तर नाही म्हणा.",
     "ઠેકેદાર પાસેથી વચ્ચે ક્યારેય પૈસા ઉપાડ્યા હતા? હા તો કેટલા, નહીં તો ના કહો."),
    (r"Cash ya UPI, jitna bhi ab tak mila, andaaz se jod ke boliye\. Kuch nahi to boliye nahi\. ?",
     "Cash or UPI, say roughly how much you have received in all. If nothing, say no.",
     "रोख किंवा यूपीआय, आतापर्यंत एकूण किती मिळाले ते अंदाजे सांगा. काहीच नाही तर नाही म्हणा.",
     "રોકડ કે યુપીઆઈ, અત્યાર સુધી કુલ કેટલા મળ્યા તે અંદાજે કહો. કંઈ નહીં તો ના કહો."),
    (r"Overtime ke ek ghante ka kitna milna tha\? ?", "How much was one hour of overtime to be paid?",
     "ओव्हरटाइमच्या एका तासाचे किती मिळणार होते?", "ઓવરટાઇમના એક કલાકના કેટલા મળવાના હતા?"),
    (r"Theek hai\. To kul kitne din kaam kiya, andaaz se boliye\? ?", "All right. Then roughly how many days did you work in all?",
     "ठीक आहे. मग एकूण अंदाजे किती दिवस काम केलं?", "ઠીક છે. તો કુલ અંદાજે કેટલા દિવસ કામ કર્યું?"),
    (r"Theek hai\. Mazdoori kaise tay hui thi — mahine ka, hafte ka, ya roz ka\? ?",
     "All right. How was the wage fixed — per month, per week, or per day?",
     "ठीक आहे. मजुरी कशी ठरली होती — महिन्याची, आठवड्याची, की रोजची?", "ઠીક છે. મજૂરી કેવી રીતે નક્કી થઈ હતી — મહિનાની, અઠવાડિયાની, કે રોજની?"),
    (rf"Haan ya nahi boliye: kareeb {_V} din, sahi hai\? ?", "Please say yes or no: about {0} days, is that right?",
     "हो किंवा नाही म्हणा: अंदाजे {0} दिवस, बरोबर आहे का?", "હા કે ના કહો: આશરે {0} દિવસ, બરાબર છે?"),
    (rf"Haan ya nahi boliye: kareeb {_V} rupaye roz, sahi hai\? ?", "Please say yes or no: about {0} rupees a day, is that right?",
     "हो किंवा नाही म्हणा: अंदाजे रोज {0} रुपये, बरोबर आहे का?", "હા કે ના કહો: આશરે રોજના {0} રૂપિયા, બરાબર છે?"),
    (rf"Pehle {_V} din likhe the\. ?", "Earlier it was {0} days.", "आधी {0} दिवस लिहिले होते.", "પહેલાં {0} દિવસ લખ્યા હતા."),
    (rf"Pehle {_V} rupaye roz likhe the\. ?", "Earlier it was {0} rupees a day.", "आधी रोज {0} रुपये लिहिले होते.",
     "પહેલાં રોજના {0} રૂપિયા લખ્યા હતા."),
    (rf"{_V} rupaye katauti note kar li\. ?", "Noted, {0} rupees deducted.", "{0} रुपये कपात नोंदवली.", "{0} રૂપિયા કપાત નોંધી."),
    (rf"{_V} rupaye bonus note kar liya\. ?", "Noted, a bonus of {0} rupees.", "{0} रुपये बोनस नोंदवला.", "{0} રૂપિયા બોનસ નોંધ્યું."),
    (rf"Aapne pehle {_PART_SAID} kaha, ab {_PART_SAID} — kaunsa sahi hai\? ?", "Earlier you said {0}, now {1}: which one is right?",
     "आधी {0} सांगितले, आता {1}: कोणतं बरोबर आहे?", "પહેલાં {0} કહ્યું, હવે {1}: કયું સાચું છે?"),
    (r"Maaf kijiye, shayad main theek se samjha nahi\. ?", "Sorry, I may not have understood you.", "माफ करा, मला कदाचित नीट समजलं नाही.",
     "માફ કરશો, કદાચ મને બરાબર સમજાયું નહીં."),
    (r"Ek baar poori baat number ke saath boliye, jaise: 7 ghante overtime, 500 rupaye ghanta\. ?",
     "Please say it once in full with the numbers, for example: 7 hours of overtime, 500 rupees an hour.",
     "एकदा पूर्ण गोष्ट आकड्यांसह सांगा, जसे: 7 तास ओव्हरटाइम, 500 रुपये तास.",
     "એક વાર આખી વાત આંકડા સાથે કહો, જેમ કે: 7 કલાક ઓવરટાઇમ, 500 રૂપિયા કલાક."),
    (r"Note kar liya\. ?", "Noted.", "नोंद केली.", "નોંધી લીધું."),
    (r"Unhone (\d+ [A-Z][a-z]+) tak dene ko kaha hai\. Card par yaad dila dunga\. ?",
     "They said they will pay by {0}. I will remind you on the card.", "त्यांनी {0} पर्यंत द्यायला सांगितलं आहे. कार्डवर आठवण करून देईन.",
     "તેમણે {0} સુધી આપવાનું કહ્યું છે. કાર્ડ પર યાદ કરાવીશ."),
    (r"Na de to Escalate button se shikayat ka draft bana sakte hain\. Naya hisaab karna ho to bataiye, kya pareshani hai\? ?",
     "If they do not pay, the Escalate button makes a complaint draft. For a new account, tell me what the problem is.",
     "दिले नाहीत तर एस्कलेट बटणाने तक्रारीचा मसुदा बनवू शकता. नवीन हिशोब करायचा असेल तर सांगा, काय अडचण आहे?",
     "ન આપે તો એસ્કેલેટ બટનથી ફરિયાદનો મુસદ્દો બનાવી શકો છો. નવો હિસાબ કરવો હોય તો કહો, શું તકલીફ છે?"),
    (r"Theek hai\. ?", "All right.", "ठीक आहे.", "ઠીક છે."),
    # a weekly wage paid by the day (dates that are not whole weeks): the split said aloud (conversation.derive_turn)
    (rf"Theek hai, {_V} hafte ke, hafte mein {_V} din: roz ke {_V}\. ?",
     "All right, {0} a week, {1} days a week: {2} a day.",
     "ठीक आहे, आठवड्याचे {0}, आठवड्यात {1} दिवस: रोजचे {2}.",
     "ઠીક છે, અઠવાડિયાના {0}, અઠવાડિયામાં {1} દિવસ: રોજના {2}."),
    # days a week with no period: derive asks this (a "har hafte chaar din" at the read-back reaches it too)
    (rf"Hafte mein {_V} din\. Aise kitne hafte ya mahine kaam kiya\? ?",
     "{0} days a week. For how many weeks or months did you work like that?",
     "आठवड्यात {0} दिवस. असं किती आठवडे किंवा महिने काम केलं?",
     "અઠવાડિયામાં {0} દિવસ. આવું કેટલાં અઠવાડિયાં કે મહિના કામ કર્યું?"),
))
_SAID = {"en-mix": {"din": "{n} days", "roz": "{n} a day", "hafte ke": "{n} a week", "mahine ke": "{n} a month", "trip ke": "{n} a trip",
                    "ghante ke": "{n} an hour", "mahin": "{n} months", "haft": "{n} weeks", "freq": "{n} days a week"},
         "mr": {"din": "{n} दिवस", "roz": "रोज {n}", "hafte ke": "आठवड्याचे {n}", "mahine ke": "महिन्याचे {n}", "trip ke": "ट्रिपचे {n}",
                "ghante ke": "तासाचे {n}", "mahin": "{n} महिने", "haft": "{n} आठवडे", "freq": "आठवड्यात {n} दिवस"},
         "gu": {"din": "{n} દિવસ", "roz": "રોજના {n}", "hafte ke": "અઠવાડિયાના {n}", "mahine ke": "મહિનાના {n}", "trip ke": "ટ્રિપના {n}",
                "ghante ke": "કલાકના {n}", "mahin": "{n} મહિના", "haft": "{n} અઠવાડિયાં", "freq": "અઠવાડિયામાં {n} દિવસ"}}


def _said_part(words, lang):
    """derive.describe()'s short Hinglish ("5000 hafte ke", "hafte mein 5 din") in the session language."""
    date = _re.fullmatch(r"(\d+) ([A-Z][a-z]+)", words)
    if date and date.group(2) in MONTHS["en-mix"]:
        return f"{date.group(1)} {MONTHS.get(lang, MONTHS['en-mix'])[MONTHS['en-mix'].index(date.group(2))]}"
    n = _re.search(r"\d[\d,.\-]*", words)
    rest = words.replace(n.group(0), "").strip() if n else ""
    if not n or not rest:
        return words
    if words.startswith("hafte mein"):
        key = "freq"
    else:
        key = next((k for k in ("hafte ke", "mahine ke", "trip ke", "ghante ke", "roz", "din") if rest == k), None) or \
            ("mahin" if rest.startswith("mahin") else "haft" if rest.startswith("haft") else None)
    if key is None:
        return words
    text = _SAID[lang][key].format(n=n.group(0))
    return _re.sub(r"^1 (day|week|month)s", r"1 \1", text)


def _num(words):
    from hinglish_numbers import parse_amounts
    nums = parse_amounts(words)
    return nums[0] if nums else None


def _dynamic(rest, lang):
    """(translated piece, length consumed) for a run-time number line at the start of `rest`, or None."""
    also = _W[lang]["also"]
    for kind, rx in _DYN:
        m = rx.match(rest)
        if not m:
            continue
        g = m.groups()
        if kind == "ok":
            text = _OK[lang] + also[_SLOT[g[0]]].format(v=g[1])
        elif kind == "ok_first":
            text = _OK[lang] + also[_SLOT[g[1]]].format(v=g[0])
        elif kind == "also":
            text = also[_SLOT[g[0].lower()]].format(v=g[1])
        elif kind == "months_range":
            text = _MONTHS_RANGE[lang].format(a=g[0], b=g[1])
        elif kind == "fixed":
            v = _num(g[1])
            if v is None:
                return None
            text = _OK[lang] + also[_SLOT[g[0]]].format(v=v)
        else:
            o, n = _num(g[0]), _num(g[2])
            if o is None or n is None:
                return None
            slot = _SLOT[g[1]]
            text = _WHICH[lang].format(o=also[slot].format(v=o).strip(" ."), n=also[slot].format(v=n).strip(" ."))
        return text.strip() + " ", m.end()
    for rx, words in _MORE:
        m = rx.match(rest)
        if m:
            return words[lang].format(*(_said_part(g, lang) for g in m.groups())) + " ", m.end()
    return None


def _pieces(shown, lang="mr"):
    """Split a joined line back into known fixed lines (longest match first). A piece may be a
    Hindi fixed line (translated), a line already in `lang`, or a line this module built."""
    table = _table(lang)
    known = {k: v[0] for k, v in table.items()}
    known.update({v[0]: v[0] for v in table.values()})
    if lang == "en-mix":
        known.update({m: m for m in _MADE})
    out, rest = [], shown
    while rest:
        for key in sorted(known, key=len, reverse=True):
            if rest.startswith(key):
                out.append(known[key])
                rest = rest[len(key):].lstrip()
                break
        else:
            dyn = _dynamic(rest, lang)
            if dyn:
                out.append(dyn[0])
                rest = rest[dyn[1]:].lstrip()
                continue
            if lang != "en-mix" and _in_script(rest[0], lang):   # already localised (readback / result)
                out.append(rest)
                return out
            return None
    return out


def localise(session, line, lang=None):
    """(shown, spoken) in the session language where a translation exists, and the line's language."""
    if lang:                              # the LLM already wrote this line in the worker's language
        if lang == "en-mix":              # English in both fields: the English line is also the one spoken
            return (line[0], line[0]), lang
        return line, lang
    want = session.get("language", "hi")
    if want in NEW:
        built = _rebuild(session, line, want)
        if built:
            return (built, built), want
    if want in LOCAL:
        if line[1] and _in_script(line[0], want) and not _mixed(line[0], want):
            return line, want             # already localised (readback / result / derived lines)
        parts = _pieces(line[0], want)
        if parts:
            text = " ".join(p.strip() for p in parts)
            if want == "en-mix":
                _MADE.add(text)
            return (text, text), want
    return line, "hi"                     # Hindi, and the Hindi fallback for beta languages


# ---------- money in the session language (BUG 3): every amount a worker sees or hears goes through here ----------
# Digits (the lock allows them in every language) plus the currency word in the session language; the
# session-language voice reads the digits, so screen and voice are always in the same language.
_RUPEE = {"hi": "रुपये", "mr": "रुपये", "gu": "રૂપિયા", "en-mix": "rupees", "en": "rupees"}


def format_money(amount, language="hi"):
    """5000, "en-mix" -> "5000 rupees"; "mr" -> "5000 रुपये"; "gu" -> "5000 રૂપિયા". Beta languages: Hindi."""
    return f"{int(amount)} {_RUPEE.get(language, _RUPEE['hi'])}"


# BUG 2: the lines after the three actions, and the action errors, in every chosen language
CLOSING = {
    "all": {"hi": "धन्यवाद. तीनों काम हो गए.", "en-mix": "Thank you. All three actions are done.",
            "mr": "धन्यवाद. तीनही कामं झाली.", "gu": "આભાર. ત્રણેય કામ થઈ ગયાં."},
    "some": {"hi": "धन्यवाद. चुने हुए काम हो गए.", "en-mix": "Thank you. The chosen actions are done.",
             "mr": "धन्यवाद. निवडलेली कामं झाली.", "gu": "આભાર. પસંદ કરેલાં કામ થઈ ગયાં."},
}
ACTION_ERRORS = {
    "no_case": {"hi": "पहले हिसाब पूरा कीजिए।", "en-mix": "Finish the calculation first.",
                "mr": "आधी हिशोब पूर्ण करा.", "gu": "પહેલાં હિસાબ પૂરો કરો."},
    "not_found": {"hi": "यह केस नहीं मिला।", "en-mix": "This case was not found.",
                  "mr": "ही केस सापडली नाही.", "gu": "આ કેસ મળ્યો નથી."},
    "pick_one": {"hi": "कम से कम एक काम चुनिए।", "en-mix": "Pick at least one.",
                 "mr": "किमान एक काम निवडा.", "gu": "ઓછામાં ઓછું એક કામ પસંદ કરો."},
}


def closing_line(done, asked, lang="hi"):
    """The last line after /actions: only when every asked action worked."""
    if not done or set(done) != set(asked):
        return None
    table = CLOSING["all" if len(done) == 3 else "some"]
    return table.get(lang, table["hi"])


def action_error(key, lang="hi"):
    return ACTION_ERRORS[key].get(lang, ACTION_ERRORS[key]["hi"])


def _inr(n):
    return format_money(n, "mr")


def readback_mr(f, offer_extras=False, extras=None):
    adv = f"{_inr(f['advance'])} ॲडव्हान्स" if f["advance"] else "ॲडव्हान्स नाही"
    paid = f"{_inr(f['payments'])} मिळाले" if f["payments"] else "आतापर्यंत काही मिळाले नाही"
    ex = ""
    if extras and extras.get("overtime_hours"):
        ex += f", {extras['overtime_hours']} तास ओव्हरटाइम {_inr(extras['overtime_rate'])} तास"
    if extras and extras.get("deductions"):
        ex += f", {_inr(extras['deductions'])} कपात"
    text = f"कन्फर्म करतो: {f['days']} दिवस, रोज {_inr(f['rate'])}, {adv}, {paid}{ex}. बरोबर आहे का?"
    if offer_extras:
        text += " ओव्हरटाइम किंवा कपात असेल तर तीही सांगा."
    return (text, text)


def result_mr(case):
    parts = [f"एकूण कमाई {_inr(case['expected'])}."]
    if case["received"]:
        parts.append(f"ॲडव्हान्स {_inr(case['advance'])}, आतापर्यंत मिळाले {_inr(case['payments'])}, "
                     f"एकूण मिळाले {_inr(case['received'])}.")
    else:
        parts.append("आतापर्यंत काही मिळाले नाही.")
    if case["outstanding"] <= 0:
        if (case.get("advance") or 0) > (case.get("expected") or 0):
            excess = case["advance"] - case["expected"]
            parts.append(f"बाकी ₹0, पण ॲडव्हान्स {_inr(excess)} जास्त आहे. केस सेव्ह झाली.")
        else:
            parts.append("हिशोबानुसार कोणतेही पैसे बाकी नाहीत. केस सेव्ह झाली.")
    else:
        parts.append(f"बाकी {_inr(case['outstanding'])}. खाली तीन कामं आहेत: व्हॉट्सॲप मेसेज, तक्रारीचा मसुदा, केस सेव्ह. हवी ती निवडा, एकापेक्षा जास्तही, मग करून द्या दाबा.")
    text = " ".join(parts)
    return (text, text)


def _inr_gu(n):
    return format_money(n, "gu")


def readback_gu(f, offer_extras=False, extras=None):
    adv = f"{_inr_gu(f['advance'])} એડવાન્સ" if f["advance"] else "એડવાન્સ નથી"
    paid = f"{_inr_gu(f['payments'])} મળ્યા" if f["payments"] else "અત્યાર સુધી કંઈ મળ્યું નથી"
    ex = ""
    if extras and extras.get("overtime_hours"):
        ex += f", {extras['overtime_hours']} કલાક ઓવરટાઇમ {_inr_gu(extras['overtime_rate'])} કલાક"
    if extras and extras.get("deductions"):
        ex += f", {_inr_gu(extras['deductions'])} કપાત"
    text = f"કન્ફર્મ કરું છું: {f['days']} દિવસ, રોજ {_inr_gu(f['rate'])}, {adv}, {paid}{ex}. બરાબર છે?"
    if offer_extras:
        text += " ઓવરટાઇમ કે કપાત હોય તો તે પણ કહો."
    return (text, text)


def result_gu(case):
    parts = [f"કુલ કમાણી {_inr_gu(case['expected'])}."]
    if case["received"]:
        parts.append(f"એડવાન્સ {_inr_gu(case['advance'])}, અત્યાર સુધી મળ્યા {_inr_gu(case['payments'])}, "
                     f"કુલ મળ્યા {_inr_gu(case['received'])}.")
    else:
        parts.append("અત્યાર સુધી કંઈ મળ્યું નથી.")
    if case["outstanding"] <= 0:
        if (case.get("advance") or 0) > (case.get("expected") or 0):
            excess = case["advance"] - case["expected"]
            parts.append(f"બાકી ₹0, પણ એડવાન્સ {_inr_gu(excess)} વધારે છે. કેસ સેવ થયો.")
        else:
            parts.append("હિસાબ મુજબ કોઈ પૈસા બાકી નથી. કેસ સેવ થયો.")
    else:
        parts.append(f"બાકી {_inr_gu(case['outstanding'])}. નીચે ત્રણ કામ છે: વોટ્સએપ મેસેજ, ફરિયાદનો મુસદ્દો, કેસ સેવ. જે જોઈએ તે પસંદ કરો, એકથી વધુ પણ, પછી કરી આપો દબાવો.")
    text = " ".join(parts)
    return (text, text)


def _inr_en(n):
    return format_money(n, "en-mix")


def readback_en(f, offer_extras=False, extras=None):
    adv = f"{_inr_en(f['advance'])} advance" if f["advance"] else "no advance"
    paid = f"{_inr_en(f['payments'])} received" if f["payments"] else "nothing received so far"
    ex = ""
    if extras and extras.get("overtime_hours"):
        ex += f", {extras['overtime_hours']} hours overtime at {_inr_en(extras['overtime_rate'])} an hour"
    if extras and extras.get("deductions"):
        ex += f", {_inr_en(extras['deductions'])} deducted"
    text = f"Let me confirm: {f['days']} days, {_inr_en(f['rate'])} a day, {adv}, {paid}{ex}. Is that correct?"
    if offer_extras:
        text += " If there was overtime or a deduction, say that too."
    return _made(text)


def result_en(case):
    parts = [f"Total earned {_inr_en(case['expected'])}."]
    if case["received"]:
        parts.append(f"Advance {_inr_en(case['advance'])}, received so far {_inr_en(case['payments'])}, "
                     f"total received {_inr_en(case['received'])}.")
    else:
        parts.append("Nothing received so far.")
    if case["outstanding"] <= 0:
        if (case.get("advance") or 0) > (case.get("expected") or 0):
            excess = case["advance"] - case["expected"]
            parts.append(f"Outstanding ₹0, and advance exceeds earnings by {_inr_en(excess)}. The case is saved.")
        else:
            parts.append("By this account no money is outstanding. The case is saved.")
    else:
        parts.append(f"Outstanding {_inr_en(case['outstanding'])}. Below are three things I can do: a WhatsApp "
                     f"message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press "
                     f"Do it.")
    return _made(" ".join(parts))


# Derived numbers ("5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?") in mr / gu.
# Python computed the number; only the words change. Same assumptions as conversation._confirm_line.
_W = {
    "mr": {"month": ("महिना", "महिने"), "week": ("आठवडा", "आठवडे"), "day": ("दिवस", "दिवस"),
           "freq": "आठवड्यात {d} दिवस", "rate": {"day": "रोज {n}", "week": "आठवड्याचे {n}",
                                                  "month": "महिन्याचे {n}", "trip": "ट्रिपचे {n}"},
           "both": "{p}, {f} — म्हणजे साधारण {v} दिवस. बरोबर आहे का?",
           "month_only": "{p}, महिन्याचे {w} कामाचे दिवस — म्हणजे साधारण {v} दिवस. बरोबर आहे का, की आठवड्यात कमी दिवस जात होतात?",
           "week_only": "{p}, आठवड्याचे {w} दिवस — म्हणजे {v} दिवस. बरोबर आहे का, की आठवड्यात कमी दिवस होते?",
           "period_only": "{p} सांगितलं: {v} दिवस लिहू का?",
           "rate_month": "{r} — म्हणजे रोजचे साधारण {v} रुपये ({w} कामाचे दिवस). बरोबर आहे का?",
           "rate_week": "{r} — म्हणजे रोजचे साधारण {v} रुपये ({w} दिवसांचा आठवडा). बरोबर आहे का?",
           "rate_trip": "{r}, दिवसात {n} ट्रिप — म्हणजे रोजचे {v} रुपये. बरोबर आहे का?",
           "generic": "साधारण {v}. बरोबर आहे का?",
           "said": {"days": "ठीक आहे, {v} दिवस. ", "rate": "ठीक आहे, रोज {v} रुपये. "},
           "also": {"days": "{v} दिवस. ", "rate": "रोज {v}. ", "advance": "ॲडव्हान्स {v}. ", "payments": "{v} मिळाले. "}},
    "gu": {"month": ("મહિનો", "મહિના"), "week": ("અઠવાડિયું", "અઠવાડિયા"), "day": ("દિવસ", "દિવસ"),
           "freq": "અઠવાડિયે {d} દિવસ", "rate": {"day": "રોજ {n}", "week": "અઠવાડિયાના {n}",
                                                  "month": "મહિનાના {n}", "trip": "ટ્રિપના {n}"},
           "both": "{p}, {f} — એટલે આશરે {v} દિવસ. બરાબર છે?",
           "month_only": "{p}, મહિનાના {w} કામના દિવસ — એટલે આશરે {v} દિવસ. બરાબર છે, કે અઠવાડિયે ઓછા દિવસ જતા હતા?",
           "week_only": "{p}, અઠવાડિયાના {w} દિવસ — એટલે {v} દિવસ. બરાબર છે, કે અઠવાડિયે ઓછા દિવસ હતા?",
           "period_only": "{p} કહ્યું: {v} દિવસ લખું?",
           "rate_month": "{r} — એટલે રોજના આશરે {v} રૂપિયા ({w} કામના દિવસ). બરાબર છે?",
           "rate_week": "{r} — એટલે રોજના આશરે {v} રૂપિયા ({w} દિવસનું અઠવાડિયું). બરાબર છે?",
           "rate_trip": "{r}, દિવસમાં {n} ટ્રિપ — એટલે રોજના {v} રૂપિયા. બરાબર છે?",
           "generic": "આશરે {v}. બરાબર છે?",
           "said": {"days": "ઠીક છે, {v} દિવસ. ", "rate": "ઠીક છે, રોજ {v} રૂપિયા. "},
           "also": {"days": "{v} દિવસ. ", "rate": "રોજ {v}. ", "advance": "એડવાન્સ {v}. ", "payments": "{v} મળ્યા. "}},
    "en-mix": {"month": ("month", "months"), "week": ("week", "weeks"), "day": ("day", "days"),
               "freq": "{d} days a week", "rate": {"day": "{n} a day", "week": "{n} a week",
                                                   "month": "{n} a month", "trip": "{n} a trip"},
               "both": "{p}, {f} — that is about {v} days. Is that correct?",
               "month_only": "{p}, {w} working days a month — that is about {v} days. Is that correct, or did you work fewer days a week?",
               "week_only": "{p}, {w} days a week — that is {v} days. Is that correct, or were there fewer days a week?",
               "period_only": "You said {p}: shall I write {v} days?",
               "rate_month": "{r} — that is about {v} rupees a day ({w} working days). Is that correct?",
               "rate_week": "{r} — that is about {v} rupees a day (a {w}-day week). Is that correct?",
               "rate_trip": "{r}, {n} trips a day — that is {v} rupees a day. Is that correct?",
               "generic": "About {v}. Is that correct?",
               "said": {"days": "All right, {v} days. ", "rate": "All right, {v} rupees a day. "},
               "also": {"days": "{v} days. ", "rate": "{v} a day. ", "advance": "Advance {v}. ", "payments": "{v} received. "}},
}


def _latest(observations, kind):
    found = [o for o in observations if o.get("type") == kind]
    return found[-1] if found else None


def confirm_line_local(lang, slot, entry, observations):
    """The derived-number question in mr / gu, or None (the caller keeps the Hindi line)."""
    if lang not in _W:
        return None
    import derive
    w, v = _W[lang], entry["value"]
    line = w["generic"].format(v=v)
    if slot == "days":
        period, freq = _latest(observations, "period"), _latest(observations, "frequency")
        p = None
        if period:
            n, _ = derive._period_text(period)
            p = f"{n} {w[period.get('unit', 'day')][0 if n == '1' else 1]}"
        if period and freq and period.get("unit") != "day":
            line = w["both"].format(p=p, f=w["freq"].format(d=derive._fmt(freq["days_per_week"])), v=v)
        elif period and period.get("unit") == "month":
            line = w["month_only"].format(p=p, w=derive.WORK_DAYS_PER_MONTH, v=v)
        elif period and period.get("unit") == "week":
            line = w["week_only"].format(p=p, w=derive.DEFAULT_DAYS_PER_WEEK, v=v)
        elif period:
            line = w["period_only"].format(p=p, v=v)
    elif slot == "rate":
        r = _latest([o for o in observations if o.get("per") != "hour"], "rate")
        if r and r.get("per") in ("month", "week", "trip"):
            lo, hi = derive._span(r)
            n = derive._fmt(lo) if lo == hi else f"{derive._fmt(lo)}-{derive._fmt(hi)}"
            said = w["rate"][r["per"]].format(n=n)
            if r["per"] == "trip":
                t = _latest(observations, "trips")
                line = w["rate_trip"].format(r=said, n=derive._fmt(t["per_day"]) if t else "?", v=v)
            else:
                line = w["rate_" + r["per"]].format(r=said, v=v, w=derive.WORK_DAYS_PER_MONTH if r["per"] == "month"
                                                    else derive.DEFAULT_DAYS_PER_WEEK)
    return _made(line)


def said_local(lang, slot, value, also):
    """"Theek hai, 130 din. Roz 700." in mr / gu, or None."""
    if lang not in _W:
        return None
    w = _W[lang]
    text = w["said"][slot].format(v=value) + "".join(w["also"][k].format(v=v) for k, v in also.items())
    return _made(text)


# ---------- FIX A/C: the monthly-wage read-back and card (no per-day figure; amounts as ₹10,000) ----------
MONTHS = {
    "en-mix": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"),
    "hi": ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"),
    "mr": ("जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून", "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर",
           "डिसेंबर"),
    "gu": ("જાન્યુઆરી", "ફેબ્રુઆરી", "માર્ચ", "એપ્રિલ", "મે", "જૂન", "જુલાઈ", "ઑગસ્ટ", "સપ્ટેમ્બર", "ઑક્ટોબર", "નવેમ્બર",
           "ડિસેમ્બર"),
}
_MONTHLY = {
    "en-mix": {"wage": "Your monthly wage was {m}.", "wage_n": "Your monthly wage was {m}, for {n} months: {e}.",
               "adv": "{a} received as advance.", "no_adv": "No advance.", "paid": "{p} received.",
               "ot": "Overtime {h} hours at {r} an hour.", "ded": "{d} deducted.", "bonus": "Bonus {b}.",
               "out": "Outstanding {o}.", "q": "Is that correct?",
               "days": "{d} days a week, {mn} has {w} weeks: about {t} days.",
               "days_n": "{d} days a week, about {w} weeks a month: about {t} days.",
               "card": ("Monthly wage", "Advance", "Received", "Outstanding")},
    "hi": {"wage": "आपकी महीने की मज़दूरी {m} थी।", "wage_n": "आपकी महीने की मज़दूरी {m} थी, {n} महीने के {e}।",
           "adv": "{a} एडवांस मिला।", "no_adv": "एडवांस नहीं मिला।", "paid": "{p} मिले।",
           "ot": "ओवरटाइम {h} घंटे, {r} घंटा।", "ded": "{d} कटौती।", "bonus": "बोनस {b}।",
           "out": "बाकी {o}।", "q": "सही है?",
           "days": "हफ़्ते में {d} दिन, {mn} में {w} हफ़्ते — क़रीब {t} दिन।",
           "days_n": "हफ़्ते में {d} दिन, महीने में क़रीब {w} हफ़्ते — क़रीब {t} दिन।",
           "card": ("महीने की मज़दूरी", "एडवांस", "मिला", "बाकी")},
    "hi-roman": {"wage": "Aapki mahine ki mazdoori {m} thi.", "wage_n": "Aapki mahine ki mazdoori {m} thi, {n} mahine ke {e}.",
                 "adv": "{a} advance mila.", "no_adv": "Advance nahi mila.", "paid": "{p} mile.",
                 "ot": "Overtime {h} ghante, {r} ghanta.", "ded": "{d} katauti.", "bonus": "Bonus {b}.",
                 "out": "Baaki {o}.", "q": "Sahi hai?",
                 "days": "Hafte mein {d} din, {mn} mein {w} hafte — kareeb {t} din.",
                 "days_n": "Hafte mein {d} din, mahine mein kareeb {w} hafte — kareeb {t} din."},
    "mr": {"wage": "तुमची महिन्याची मजुरी {m} होती.", "wage_n": "तुमची महिन्याची मजुरी {m} होती, {n} महिन्यांचे {e}.",
           "adv": "{a} ॲडव्हान्स मिळाला.", "no_adv": "ॲडव्हान्स मिळाला नाही.", "paid": "{p} मिळाले.",
           "ot": "ओव्हरटाइम {h} तास, {r} तास.", "ded": "{d} कपात.", "bonus": "बोनस {b}.",
           "out": "बाकी {o}.", "q": "बरोबर आहे का?",
           "days": "आठवड्यात {d} दिवस, {mn} महिन्यात {w} आठवडे — साधारण {t} दिवस.",
           "days_n": "आठवड्यात {d} दिवस, महिन्यात साधारण {w} आठवडे — साधारण {t} दिवस.",
           "card": ("महिन्याची मजुरी", "ॲडव्हान्स", "मिळाले", "बाकी")},
    "gu": {"wage": "તમારી મહિનાની મજૂરી {m} હતી.", "wage_n": "તમારી મહિનાની મજૂરી {m} હતી, {n} મહિનાના {e}.",
           "adv": "{a} એડવાન્સ મળ્યો.", "no_adv": "એડવાન્સ મળ્યો નથી.", "paid": "{p} મળ્યા.",
           "ot": "ઓવરટાઇમ {h} કલાક, {r} કલાક.", "ded": "{d} કપાત.", "bonus": "બોનસ {b}.",
           "out": "બાકી {o}.", "q": "બરાબર છે?",
           "days": "અઠવાડિયે {d} દિવસ, {mn} મહિનામાં {w} અઠવાડિયા — આશરે {t} દિવસ.",
           "days_n": "અઠવાડિયે {d} દિવસ, મહિનામાં આશરે {w} અઠવાડિયા — આશરે {t} દિવસ.",
           "card": ("મહિનાની મજૂરી", "એડવાન્સ", "મળ્યા", "બાકી")},
}


# a weekly wage for whole weeks: the same read-back and card, with the weekly words
_WEEKLY = {
    "en-mix": {"wage": "Your weekly wage was {m}.", "wage_n": "Your weekly wage was {m}, for {n} weeks: {e}.",
               "card0": "Weekly wage"},
    "hi": {"wage": "आपकी हफ़्ते की मज़दूरी {m} थी।", "wage_n": "आपकी हफ़्ते की मज़दूरी {m} थी, {n} हफ़्तों के {e}।",
           "card0": "हफ़्ते की मज़दूरी"},
    "hi-roman": {"wage": "Aapki hafte ki mazdoori {m} thi.", "wage_n": "Aapki hafte ki mazdoori {m} thi, {n} hafton ke {e}.",
                 "card0": "Hafte ki mazdoori"},
    "mr": {"wage": "तुमची आठवड्याची मजुरी {m} होती.", "wage_n": "तुमची आठवड्याची मजुरी {m} होती, {n} आठवड्यांचे {e}.",
           "card0": "आठवड्याची मजुरी"},
    "gu": {"wage": "તમારી અઠવાડિયાની મજૂરી {m} હતી.", "wage_n": "તમારી અઠવાડિયાની મજૂરી {m} હતી, {n} અઠવાડિયાના {e}.",
           "card0": "અઠવાડિયાની મજૂરી"},
}


_JOB = {   # a lump sum for the whole job
    "en-mix": {"wage": "The agreed amount for the whole job was {m}.", "card0": "Whole job"},
    "hi": {"wage": "पूरे काम के {m} तय थे।", "card0": "पूरे काम का"},
    "hi-roman": {"wage": "Poore kaam ke {m} tay the.", "card0": "Poore kaam ka"},
    "mr": {"wage": "पूर्ण कामाचे {m} ठरले होते.", "card0": "पूर्ण कामाचे"},
    "gu": {"wage": "આખા કામના {m} નક્કી થયા હતા.", "card0": "આખા કામના"},
}

# days worked and the month's working days when the worker gave days a week but not which days: "kareeb", said aloud
_APPROX = {
    "en-mix": "({s} to {e}: {t} days, {p} days a week — about {d} days worked; {mn}: {mt} days, {p} days a week — about {a} working days.)",
    "hi-roman": "({s} se {e}: {t} din, hafte mein {p} din — kareeb {d} din kaam; {mn}: {mt} din, hafte mein {p} din — kareeb {a} kaam ke din.)",
    "hi": "({s} से {e}: {t} दिन, हफ़्ते में {p} दिन — क़रीब {d} दिन काम; {mn}: {mt} दिन, हफ़्ते में {p} दिन — क़रीब {a} काम के दिन।)",
    "mr": "({s} ते {e}: {t} दिवस, आठवड्यात {p} दिवस — साधारण {d} दिवस काम; {mn}: {mt} दिवस, आठवड्यात {p} दिवस — साधारण {a} कामाचे दिवस.)",
    "gu": "({s} થી {e}: {t} દિવસ, અઠવાડિયે {p} દિવસ — આશરે {d} દિવસ કામ; {mn}: {mt} દિવસ, અઠવાડિયે {p} દિવસ — આશરે {a} કામના દિવસ.)",
}

_PART = {
    "en-mix": {"part": "Your monthly wage was {m} for {a} working days; you worked {d} days: {m} ÷ {a} × {d} = {e}.",
               "assumed": "(I am taking {a} working days in the month; say the agreed days if different.)",
               "calendar": "({mn} has {a} working days, {wd}, on the calendar.)"},
    "hi-roman": {"part": "Mahine ki mazdoori {m}, {a} kaam ke din tay; aapne {d} din kaam kiya: {m} ÷ {a} × {d} = {e}.",
                 "assumed": "(Mahine ke {a} kaam ke din maan raha hoon; alag tay tha to bataiye.)",
                 "calendar": "({mn} mein {a} kaam ke din, {wd}, calendar se.)"},
    "hi": {"part": "महीने की मज़दूरी {m}, {a} काम के दिन तय; आपने {d} दिन काम किया: {m} ÷ {a} × {d} = {e}।",
           "assumed": "(महीने के {a} काम के दिन मान रहा हूँ; अलग तय था तो बताइए।)",
           "calendar": "({mn} में {a} काम के दिन, {wd}, कैलेंडर से।)"},
    "mr": {"part": "महिन्याची मजुरी {m}, {a} कामाचे दिवस ठरले; तुम्ही {d} दिवस काम केले: {m} ÷ {a} × {d} = {e}.",
           "assumed": "({a} दिवसांचा महिना धरला; वेगळे ठरले असेल तर सांगा.)",
           "calendar": "({mn} मध्ये {a} कामाचे दिवस, {wd}, कॅलेंडरप्रमाणे.)"},
    "gu": {"part": "મહિનાની મજૂરી {m}, {a} કામના દિવસ નક્કી; તમે {d} દિવસ કામ કર્યું: {m} ÷ {a} × {d} = {e}.",
           "assumed": "({a} દિવસનો મહિનો માન્યો; અલગ નક્કી હોય તો કહો.)",
           "calendar": "({mn}માં {a} કામના દિવસ, {wd}, કેલેન્ડર પ્રમાણે.)"},
}

_RANGE_PART = {
    "en-mix": {
        "range": "From {s} to {e}, you worked {d} days. Monthly wage {m}, {d} of {a} calendar days: {m} ÷ {a} × {d} = {ev}.",
        "range_weekdays": "From {s} to {e}, {d} of {a} working days ({wd}): {m} ÷ {a} × {d} = {ev}.",
    },
    "hi-roman": {
        "range": "{s} se {e} tak, aapne {d} din kaam kiya. Mahine ki mazdoori {m}, {a} calendar dino mein se {d} din: {m} ÷ {a} × {d} = {ev}.",
        "range_weekdays": "{s} se {e} tak, {a} kaam ke dino ({wd}) mein se {d} din: {m} ÷ {a} × {d} = {ev}.",
    },
    "hi": {
        "range": "{s} से {e} तक, आपने {d} दिन काम किया। महीने की मज़दूरी {m}, {a} कैलेंडर दिनों में से {d} दिन: {m} ÷ {a} × {d} = {ev}।",
        "range_weekdays": "{s} से {e} तक, {a} काम के दिनों ({wd}) में से {d} दिन: {m} ÷ {a} × {d} = {ev}।",
    },
    "mr": {
        "range": "{s} ते {e} पर्यंत, तुम्ही {d} दिवस काम केले. महिन्याची मजुरी {m}, {a} कॅलेंडर दिवसांपैकी {d} दिवस: {m} ÷ {a} × {d} = {ev}.",
        "range_weekdays": "{s} ते {e} पर्यंत, {a} कामाच्या दिवसांपैकी ({wd}) {d} दिवस: {m} ÷ {a} × {d} = {ev}.",
    },
    "gu": {
        "range": "{s} થી {e} સુધી, તમે {d} દિવસ કામ કર્યું. મહિનાની મજૂરી {m}, {a} કેલેન્ડર દિવસોમાંથી {d} દિવસ: {m} ÷ {a} × {d} = {ev}.",
        "range_weekdays": "{s} થી {e} સુધી, {a} કામના દિવસોમાંથી ({wd}) {d} દિવસ: {m} ÷ {a} × {d} = {ev}.",
    },
}

_ADV_EXCEEDS = {
    "en-mix": "Outstanding {o}, and the advance exceeds earnings by {ex}.",
    "hi-roman": "Baaki {o}, lekin advance kamaai se {ex} zyada hai.",
    "hi": "बाकी {o}, लेकिन एडवांस कमाई से {ex} ज़्यादा है।",
    "mr": "बाकी {o}, पण ॲडव्हान्स कमाईपेक्षा {ex} जास्त आहे.",
    "gu": "બાકી {o}, પણ એડવાન્સ કમાણી કરતાં {ex} વધારે છે.",
}


def _words(lang, plan):
    w = _MONTHLY.get(lang, _MONTHLY["hi"])
    if plan.get("unit") == "job":
        jb = _JOB.get(lang, _JOB["en-mix"])
        return {**w, "wage": jb["wage"], "wage_n": jb["wage"], "card": (jb["card0"], *w.get("card", _MONTHLY["hi"]["card"])[1:])}
    if plan.get("unit") == "week":
        wk = _WEEKLY.get(lang, _WEEKLY["hi"])
        w = {**w, "wage": wk["wage"], "wage_n": wk["wage_n"],
             "card": (wk["card0"], *w.get("card", _MONTHLY["hi"]["card"])[1:])}
    return w


def format_rupees(amount):
    """₹10,000 (Indian grouping): the monthly read-back and card name the amount the worker said."""
    from wage_math import format_inr
    return format_inr(amount)


def _periods(plan):
    """How many whole months (or weeks) the plan pays. `count` is the days worked when the worker said them, so "25 din
    ka mahina, 25 din kaam kiya" is one month, never 25 months (found live after the 100-case run)."""
    return plan["months"] if plan["unit"] == "month" else plan["count"]


def _monthly_text(w, plan, f, extras, lang):
    import derive
    x = extras or {}
    c = derive.plan_case(plan, f.get("advance", 0), f.get("payments", 0), x.get("overtime_hours", 0),
                         x.get("overtime_rate", 0), x.get("deductions", 0), x.get("bonus", 0))
    r = format_rupees
    parts = []
    if plan.get("work_days") and plan.get("days_per_week") and plan["unit"] == "month" and not plan.get("partial"):
        g = lambda v: f"{v:g}"                                              # noqa: E731
        if plan.get("month"):
            names = MONTHS.get("en-mix" if lang == "hi-roman" else lang, MONTHS["en-mix"])
            parts.append(w["days"].format(d=g(plan["days_per_week"]), mn=names[plan["month"] - 1], w=g(plan["weeks"]),
                                          t=plan["work_days"]))
        else:
            parts.append(w["days_n"].format(d=g(plan["days_per_week"]), w=g(plan["weeks"]), t=plan["work_days"]))
    if plan.get("days_worked") is not None and (plan.get("partial") or plan.get("agreed_source") in ("range", "range_weekdays")):
        if plan.get("agreed_source") in ("range", "range_weekdays") and plan.get("agreed_range") and lang in _RANGE_PART:
            import dates_talk
            key = {"en-mix": "en", "hi-roman": "roman"}.get(lang, lang if lang in ("hi", "mr", "gu") else "en")
            rs, re_ = plan["agreed_range"]
            if plan["agreed_source"] == "range_weekdays":
                parts.append(_RANGE_PART[lang]["range_weekdays"].format(
                    s=dates_talk._date(rs, key), e=dates_talk._date(re_, key),
                    wd=dates_talk._days(plan["agreed_weekdays"], key),
                    d=plan["days_worked"], m=r(plan["monthly"]), a=plan["agreed_days"], ev=r(plan["earned"])))
            else:
                parts.append(_RANGE_PART[lang]["range"].format(
                    s=dates_talk._date(rs, key), e=dates_talk._date(re_, key),
                    d=plan["days_worked"], m=r(plan["monthly"]), a=plan["agreed_days"], ev=r(plan["earned"])))
        else:
            p = _PART.get(lang, _PART["en-mix"])            # Fix 3: monthly ÷ agreed days × days worked, said aloud
            parts.append(p["part"].format(m=r(plan["monthly"]), a=plan["agreed_days"], d=plan["days_worked"],
                                          e=r(plan["earned"])))
            if plan.get("agreed_assumed"):
                parts.append(p["assumed"].format(a=plan["agreed_days"]))
            elif plan.get("agreed_source") == "approx" or plan.get("worked_approx"):
                import dates_talk
                key = {"en-mix": "en", "hi-roman": "roman"}.get(lang, lang if lang in ("hi", "mr", "gu") else "en")
                wa = plan.get("worked_approx") or {}
                g = lambda v: f"{v:g}"                                          # noqa: E731
                if wa:
                    parts.append(_APPROX.get(lang, _APPROX["en-mix"]).format(
                        s=dates_talk._date(wa["start"], key), e=dates_talk._date(wa["end"], key), t=wa["total"],
                        p=g(wa["days_per_week"]), d=plan["days_worked"], mn=dates_talk._month(plan["agreed_year"], plan["month"], key),
                        mt=plan["agreed_month_days"], a=plan["agreed_days"]))
            elif plan.get("agreed_source") == "calendar":    # the named month's working days, counted on the calendar
                import dates_talk
                key = {"en-mix": "en", "hi-roman": "roman"}.get(lang, lang if lang in ("hi", "mr", "gu") else "en")
                parts.append(p["calendar"].format(a=plan["agreed_days"], mn=dates_talk._month(plan["agreed_year"], plan["month"], key),
                                                  wd=dates_talk._days(plan["agreed_weekdays"], key)))
    elif _periods(plan) == 1:
        parts.append(w["wage"].format(m=r(plan["amount"])))
    else:
        parts.append(w["wage_n"].format(m=r(plan["amount"]), n=_periods(plan), e=r(_periods(plan) * plan["amount"])))
    if x.get("overtime_hours") and x.get("overtime_rate"):
        parts.append(w["ot"].format(h=x["overtime_hours"], r=r(x["overtime_rate"])))
    if x.get("bonus"):
        parts.append(w["bonus"].format(b=r(x["bonus"])))
    if x.get("deductions"):
        parts.append(w["ded"].format(d=r(x["deductions"])))
    parts.append(w["adv"].format(a=r(f["advance"])) if f.get("advance") else w["no_adv"])
    if f.get("payments"):
        parts.append(w["paid"].format(p=r(f["payments"])))
    if (f.get("advance") or 0) > c["expected"] and lang in _ADV_EXCEEDS:
        parts.append(_ADV_EXCEEDS[lang].format(o=r(c["outstanding"]), ex=r(f["advance"] - c["expected"])))
    else:
        parts.append(w["out"].format(o=r(c["outstanding"])))
    parts.append(w["q"])
    return " ".join(parts)


def monthly_readback(plan, f, lang="hi", extras=None):
    """ "Your monthly wage was ₹10,000. ₹2,000 received as advance. Outstanding ₹8,000. Is that correct?"
    No per-day figure: the monthly wage is the month's earning (derive.monthly_plan)."""
    if lang in ("en-mix", "mr", "gu") + NEW:
        text = _monthly_text(_words(lang, plan), plan, f, extras, lang)
        return _made(text) if lang == "en-mix" else (text, text)
    return (_monthly_text(_words("hi-roman", plan), plan, f, extras, "hi-roman"),
            _monthly_text(_words("hi", plan), plan, f, extras, "hi"))


_CARD_EXTRAS = {
    "en-mix": {"ot": "Overtime", "hrs": "hrs", "bonus": "Bonus", "ded": "Deductions", "earned": "Total earned"},
    "hi": {"ot": "ओवरटाइम", "hrs": "घंटे", "bonus": "बोनस", "ded": "कटौती", "earned": "कुल कमाई"},
    "mr": {"ot": "ओव्हरटाइम", "hrs": "तास", "bonus": "बोनस", "ded": "कपात", "earned": "एकूण कमाई"},
    "gu": {"ot": "ઓવરટાઇમ", "hrs": "કલાક", "bonus": "બોનસ", "ded": "કપાત", "earned": "કુલ કમાણી"},
}


def monthly_breakdown(case, plan, lang="hi"):
    """The card for a monthly case: Monthly wage, Advance, Received, Outstanding (C3)."""
    lab = _words(lang if lang in _MONTHLY and "card" in _MONTHLY[lang] else "hi", plan)["card"]
    r = format_rupees
    if plan.get("days_worked") is not None and plan.get("partial"):
        math = f"{r(plan['monthly'])} ÷ {plan['agreed_days']} × {plan['days_worked']}"
    else:
        math = "" if _periods(plan) == 1 else f"{_periods(plan)} × {r(plan['amount'])}"
    import derive
    wage = {"label": lab[0], "math": math, "amount": r(derive.plan_base(plan)), "icon": "rupee"}
    # 3c: overtime (and deductions, bonus) as their own lines, so every number on the card sums to Outstanding
    ex = _CARD_EXTRAS.get(lang, _CARD_EXTRAS["hi"])
    more = []
    if case.get("overtime"):
        more.append({"label": ex["ot"], "math": f"{case['overtime_hours']} {ex['hrs']} × {r(case['overtime_rate'])}",
                     "amount": "+ " + r(case["overtime"]), "icon": "clock"})
    if case.get("bonus"):
        more.append({"label": ex["bonus"], "math": "", "amount": "+ " + r(case["bonus"]), "icon": "rupee"})
    if case.get("deductions"):
        more.append({"label": ex["ded"], "math": "minus", "amount": "− " + r(case["deductions"]), "icon": "minus"})
    if more:
        more.append({"label": ex["earned"], "math": "", "amount": r(case["expected"]), "icon": "rupee"})
    return [wage, *more,
            {"label": lab[1], "math": "minus", "amount": "− " + r(case["advance"]), "icon": "wallet"},
            {"label": lab[2], "math": "minus", "amount": "− " + r(case["payments"]), "icon": "wallet"},
            {"label": lab[3], "math": "", "amount": r(case["outstanding"]), "total": True, "icon": "check"}]


# ---------- Bengali, Kannada, Punjabi, Tamil, Telugu (lang5/; written by the build, no native review yet) ----------
import lang5  # noqa: E402

NEW = lang5.CODES
for _c in NEW:
    _t = lang5.T[_c]
    SCRIPT[_c] = _t["range"]
    _OK[_c], _MONTHS_RANGE[_c], _WHICH[_c] = _t["ok"], _t["months_range"], _t["which"]
    _W[_c], _SAID[_c], MONTHS[_c] = _t["W"], _t["said"], _t["months"]
    _MONTHLY[_c], _WEEKLY[_c], _PART[_c], _CARD_EXTRAS[_c] = _t["monthly"], _t["weekly"], _t["part"], _t["card_extras"]
    _RUPEE[_c] = _t["rupee"]
    for _k in CLOSING:
        CLOSING[_k][_c] = _t["closing"][_k]
    for _k in ACTION_ERRORS:
        ACTION_ERRORS[_k][_c] = _t["errors"][_k]
    for (_rx, _by_lang), _line in zip(_MORE, _t["more"]):
        _by_lang[_c] = _line
assert all(len(lang5.T[c]["more"]) == len(_MORE) for c in NEW)

_RB_SHOWN, _RES_SHOWN = "Confirm karta hoon:", "Kul kamaai "


def _rebuild(session, line, lang):
    """The Hindi read-back or result line (Python builds those for hi / mr / gu / en only), rebuilt from the
    session's own numbers in `lang`; a known line before it (an acknowledgement) is translated too. None if the
    line holds neither."""
    shown, spoken = line[0] or "", line[1] or ""
    for marker, build in ((_RB_SHOWN, "rb"), (_RES_SHOWN, "res")):
        at = shown.find(marker)
        if at < 0:
            continue
        if build == "rb" and session.get("facts") and all(k in session["facts"] for k in ("days", "rate", "advance", "payments")):
            body = lang5.readback(lang, session["facts"], "ओवरटाइम या कटौती" in spoken, session.get("extras"))
        elif build == "res" and session.get("case"):
            body = lang5.result(lang, session["case"])
        else:
            return None
        head = shown[:at]
        if head.strip():
            parts = _pieces(head, lang)
            if parts is None:
                return None
            head = " ".join(p.strip() for p in parts)
        return (head + " " + body).strip()
    return None
