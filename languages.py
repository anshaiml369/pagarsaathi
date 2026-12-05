"""The 11 Sarvam languages, one entry each: the single source of truth for which languages exist,
which Bulbul voice speaks each one, and whether the app supports it.

Every non-null `tts_speaker` is a `bulbul:v4-flash` persona listed in the `speaker` enum of
https://docs.sarvam.ai/api-reference-docs/text-to-speech/convert (read 2026-11-29). Malayalam and
Odia have no persona in that list, so their speaker is None and verify_languages.py fails them
without a call. Language codes are Sarvam's: Odia is `od-IN`, not `or-IN`.

`app_code` is the code language.py and i18n.py use; None means the app has no lines for it.
`app_support` is "full" (every fixed line, the read-back, the result and the derived-number
confirmation are in the language: i18n.py), "voice_only" (the live voice check passed; the app's fixed
lines are not translated) or "impossible_no_speaker" (no voice on the TTS model we use).
`check` is the fixed sentence the live /voice-check route speaks, in the language's own script.

verify_languages.py calls /voice-check on the live app once per language and writes
language_status.json; each live end-to-end run is recorded there as "live_e2e". The picker shows
a language only if offerable() (below) holds. Nothing else decides what the app offers or what
the docs claim.
"""
import json
import os

DOC = "https://docs.sarvam.ai/api-reference-docs/text-to-speech/convert"
STATUS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "language_status.json")

LANGS = {
    "hi": {"name": "Hindi", "name_native": "हिन्दी", "stt": "hi-IN", "tts_speaker": "shubh_enhi_companion", "app_code": "hi",
           "app_support": "full", "check": "मेरा नाम पगार साथी है, आपकी मज़दूरी का हिसाब।"},
    "en-IN": {"name": "English", "name_native": "English", "stt": "en-IN", "tts_speaker": "simran_en_conversation", "app_code": "en-mix",
              "app_support": "full", "check": "My name is PagarSaathi, the account of your wages."},
    "mr": {"name": "Marathi", "name_native": "मराठी", "stt": "mr-IN", "tts_speaker": "nilesh_mr_conversation", "app_code": "mr",
           "app_support": "full", "check": "माझे नाव पगार साथी आहे, तुमच्या मजुरीचा हिशोब."},
    "bn": {"name": "Bengali", "name_native": "বাংলা", "stt": "bn-IN", "tts_speaker": "arnab_bn_conversation", "app_code": "bn",
           "app_support": "full", "check": "আমার নাম পগার সাথী, আপনার মজুরির হিসাব।"},
    "gu": {"name": "Gujarati", "name_native": "ગુજરાતી", "stt": "gu-IN", "tts_speaker": "bhavik_gu_conversation", "app_code": "gu",
           "app_support": "full", "check": "મારું નામ પગાર સાથી છે, તમારી મજૂરીનો હિસાબ."},
    "kn": {"name": "Kannada", "name_native": "ಕನ್ನಡ", "stt": "kn-IN", "tts_speaker": "chaitra_kn_conversation", "app_code": "kn",
           "app_support": "full", "check": "ನನ್ನ ಹೆಸರು ಪಗಾರ್ ಸಾಥಿ, ನಿಮ್ಮ ಕೂಲಿಯ ಲೆಕ್ಕ."},
    "ml": {"name": "Malayalam", "name_native": "മലയാളം", "stt": "ml-IN", "tts_speaker": None, "app_code": None,
           "app_support": "impossible_no_speaker", "check": "എന്റെ പേര് പഗാർ സാഥി, നിങ്ങളുടെ കൂലിയുടെ കണക്ക്."},
    "or": {"name": "Odia", "name_native": "ଓଡ଼ିଆ", "stt": "od-IN", "tts_speaker": None, "app_code": None,
           "app_support": "impossible_no_speaker", "check": "ମୋ ନାମ ପଗାର ସାଥୀ, ଆପଣଙ୍କ ମଜୁରୀର ହିସାବ।"},
    "pa": {"name": "Punjabi", "name_native": "ਪੰਜਾਬੀ", "stt": "pa-IN", "tts_speaker": "anand_pa_conversation", "app_code": "pa",
           "app_support": "full", "check": "ਮੇਰਾ ਨਾਮ ਪਗਾਰ ਸਾਥੀ ਹੈ, ਤੁਹਾਡੀ ਮਜ਼ਦੂਰੀ ਦਾ ਹਿਸਾਬ।"},
    "ta": {"name": "Tamil", "name_native": "தமிழ்", "stt": "ta-IN", "tts_speaker": "gokul_ta_narration", "app_code": "ta",
           "app_support": "full", "check": "என் பெயர் பகார் சாத்தி, உங்கள் கூலியின் கணக்கு."},
    "te": {"name": "Telugu", "name_native": "తెలుగు", "stt": "te-IN", "tts_speaker": "kavitha_te_conversation", "app_code": "te",
           "app_support": "full", "check": "నా పేరు పగార్ సాథీ, మీ కూలీ లెక్క."},
}


def status():
    """language_status.json as written by verify_languages.py, or {} if it has not been run."""
    try:
        with open(STATUS_FILE, encoding="utf-8") as f:
            return json.load(f).get("results", {})
    except (OSError, ValueError):
        return {}


def offerable(result, lang):
    """The three-part gate: the live voice check passed, every fixed line is translated
    (app_support "full", and not set back to "voice_only" in language_status.json), and one full conversation
    reached the right amount: a live LLM run ("live_e2e"), or for Bengali, Kannada, Punjabi, Tamil and Telugu a
    run on the built-in rules ("rules_e2e"; their lines were written by the build and have no native review)."""
    full = lang["app_support"] == "full" and result.get("app_support", "full") == "full"
    ran = result.get("live_e2e", {}).get("pass") is True or result.get("rules_e2e", {}).get("pass") is True
    return bool(result.get("pass")) and full and ran


def awaiting_e2e():
    """App codes whose voice check passed and whose lines are all translated, but with no live
    end-to-end pass recorded yet (gate part c). Not offered; usable only for that live run."""
    res = status()
    return {v["app_code"] for k, v in LANGS.items() if v["app_code"] and res.get(k, {}).get("pass")
            and v["app_support"] == "full" and res[k].get("live_e2e", {}).get("pass") is not True}


def offered():
    """[(app_code, label)] the picker shows: offerable() per language_status.json.
    Hindi is always first: it is the base language and the fallback."""
    res = status()
    out = [(v["app_code"], v["name_native"]) for k, v in LANGS.items()
           if v["app_code"] != "hi" and offerable(res.get(k, {}), v)]
    return [("hi", LANGS["hi"]["name_native"])] + out
