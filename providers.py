"""Speech providers: who turns the worker's voice into text (STT) and the agent's line into voice (TTS).

Today every working language runs on Sarvam: Saaras v4 listens, Bulbul v4-flash speaks. "bhashini" and
"whisper" are empty slots. To add one: write a class with the same two methods (available + transcribe, or
available + synthesize), put it in the table below, and point the language's entry at it.

`verified` is never typed in here. It comes from language_status.json through languages.offerable(): the live
voice check passed, every line the app says is translated, and one full live conversation reached the right
amount. So a language turns on when its evidence is recorded, and not before.
"""
import json
import os
import re

import httpx

import languages
import sarvam_tts

STT_URL = "https://api.sarvam.ai/speech-to-text"
STT_MODEL = "saaras:v4"           # docs.sarvam.ai, speech-to-text/transcribe (read 2026-12-04)
MAX_AUDIO_S = 30                  # the REST endpoint takes at most 30 seconds; the page stops at 28
# Words a wage conversation turns on; Saaras v4 takes up to 50 hints.
KEYTERMS = ["एडवांस", "ओवरटाइम", "ठेकेदार", "मज़दूरी", "दिहाड़ी", "रुपये", "advance", "overtime", "PagarSaathi"]
_PLACEHOLDERS = {"", "your_key_here"}


class STTError(Exception):
    """Speech-to-text failed. `kind`: "off" (no key, no credits, refused), "busy" or "failed" (try again)."""
    def __init__(self, kind, detail=""):
        super().__init__(detail or kind)
        self.kind = kind


class _Sarvam:
    name = "sarvam"

    def __init__(self, api_key=None):
        self._key = api_key

    @property
    def api_key(self):            # read late: .env is loaded after this module is imported
        value = (self._key or os.getenv("SARVAM_API_KEY") or "").strip()
        return None if value in _PLACEHOLDERS else value

    def available(self):
        return bool(self.api_key)


class SarvamSTT(_Sarvam):
    def transcribe(self, audio, mime, language_code, api_key=None):
        """The words in `audio` (bytes), in the language's own script with digits for numbers."""
        key = api_key or self.api_key
        if not key:
            raise STTError("off", "key not set")
        mime = (mime or "audio/webm").split(";")[0].strip().lower()
        ext = {"audio/mp4": "mp4", "audio/x-m4a": "m4a", "audio/ogg": "ogg", "audio/wav": "wav", "audio/x-wav": "wav",
               "audio/mpeg": "mp3"}.get(mime, "webm")
        try:
            r = httpx.post(STT_URL, headers={"api-subscription-key": key},
                           files={"file": (f"answer.{ext}", audio, mime)},
                           data={"model": STT_MODEL, "mode": "transcribe", "language_code": language_code,
                                 "keyterms": json.dumps(KEYTERMS, ensure_ascii=False)},
                           timeout=httpx.Timeout(20.0))
        except httpx.HTTPError as e:
            raise STTError("failed", type(e).__name__) from e
        if r.status_code in (401, 402, 403):
            raise STTError("off", f"HTTP {r.status_code}")
        if r.status_code == 429:
            raise STTError("busy", "HTTP 429")
        if r.status_code != 200:
            raise STTError("failed", f"HTTP {r.status_code}")
        try:
            return (r.json().get("transcript") or "").strip()
        except ValueError as e:
            raise STTError("failed", "bad JSON") from e


class SarvamTTS(_Sarvam):
    def synthesize(self, text, api_key, out_dir, log=None, lang="hi"):
        """The mp3 file name in out_dir, or None (the page then uses the browser's own voice)."""
        return sarvam_tts.synthesize(text, api_key, out_dir, log, lang)


STT_PROVIDERS = {"sarvam": SarvamSTT(), "bhashini": None, "whisper": None}
TTS_PROVIDERS = {"sarvam": SarvamTTS(), "bhashini": None}


_ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                    "fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
_BIG = {"thousand": 1000, "lakh": 100000, "lakhs": 100000}
_NUM = "|".join([*_ONES, *_TENS, "hundred", *_BIG])
_SPOKEN = re.compile(rf"\b(?:an?\s+(?=hundred|thousand|lakh))?(?:{_NUM})(?:(?:[\s-]+(?:and\s+)?)(?:{_NUM}))*\b", re.I)


def digits(text):
    """English amounts said in words, as digits: "five thousand rupees a week" -> "₹5000 a week". Saaras
    writes Hindi amounts in digits but English ones often in words, which the built-in reader misses. Only
    amounts with hundred, thousand or lakh change; "six days" is read correctly as it is."""
    def one(m):
        words = re.findall(r"[a-z]+", m.group(0).lower())
        if not any(w == "hundred" or w in _BIG for w in words):
            return m.group(0)
        if re.search(rf"\b(?:{_NUM})\s+(?:to|or)\s+$", text[:m.start()], re.I):
            return m.group(0)                     # "five to six thousand": a range, left for the reader
        total = part = 0
        for w in words:
            if w in _ONES or w in _TENS:
                part += _ONES.get(w, 0) + _TENS.get(w, 0)
            elif w == "hundred":
                part = (part or 1) * 100
            elif w in _BIG:
                total, part = total + (part or 1) * _BIG[w], 0
        return str(total + part)
    # "₹5000 a week" is read as a weekly wage; "5000 rupees a week" is not
    return re.sub(r"(?<![\d₹])(\d[\d,]*)\s+rupees?\b", r"₹\1", _SPOKEN.sub(one, text), flags=re.I)


def _reason(code, lang, result):
    if not lang["tts_speaker"]:
        return "no_bulbul_v4_flash_speaker"
    if lang["app_support"] != "full":
        return "voice_checked_but_app_lines_not_translated"
    return None if languages.offerable(result, lang) else "no_full_live_conversation_recorded"


def _language_map():
    results, out = languages.status(), {}
    for code, lang in languages.LANGS.items():
        result = results.get(code, {})
        out[code] = {"stt": "sarvam", "tts": "sarvam" if lang["tts_speaker"] else None,
                     "stt_code": lang["stt"], "app_code": lang["app_code"], "native_name": lang["name_native"],
                     "voice_checked": bool(result.get("pass")),          # its voice speaks; says nothing about the app
                     "verified": languages.offerable(result, lang), "reason": _reason(code, lang, result)}
    return out


LANGUAGE_MAP = _language_map()    # the 11 languages Bulbul and the app know about

# The 22 scheduled languages, as Bhashini slots. Nothing is connected: no registration, no adapter.
_SCHEDULED = {
    "as": "অসমীয়া", "bn": "বাংলা", "brx": "बड़ो", "doi": "डोगरी", "gu": "ગુજરાતી", "hi": "हिन्दी", "kn": "ಕನ್ನಡ",
    "ks": "کٲشُر", "kok": "कोंकणी", "mai": "मैथिली", "ml": "മലയാളം", "mni": "ꯃꯤꯇꯩꯂꯣꯟ", "mr": "मराठी", "ne": "नेपाली",
    "or": "ଓଡ଼ିଆ", "pa": "ਪੰਜਾਬੀ", "sa": "संस्कृतम्", "sat": "ᱥᱟᱱᱛᱟᱲᱤ", "sd": "سنڌي", "ta": "தமிழ்", "te": "తెలుగు",
    "ur": "اردو",
}
BHASHINI_LANGUAGES = {code: {"provider": None, "verified": False, "reason": "bhashini_not_registered",
                             "native_name": name} for code, name in _SCHEDULED.items()}


def entry(app_code):
    """The LANGUAGE_MAP entry for a session language ("hi", "en-mix", ...); Hindi when unknown."""
    return next((v for v in LANGUAGE_MAP.values() if v["app_code"] == app_code), LANGUAGE_MAP["hi"])


def stt_for(app_code):
    """(provider or None, its language code) for a session language."""
    e = entry(app_code)
    return STT_PROVIDERS.get(e["stt"]), e["stt_code"]


def tts_for(app_code):
    return TTS_PROVIDERS.get(entry(app_code)["tts"] or "sarvam")


def summary(has_key=None):
    """The /health fields. A provider is listed only when it can be used right now."""
    ok = (lambda p: p is not None and (p.available() if has_key is None else has_key))
    return {"stt_providers": [n for n, p in STT_PROVIDERS.items() if ok(p)],
            "tts_providers": [n for n, p in TTS_PROVIDERS.items() if ok(p)],
            "languages_verified": sum(v["verified"] for v in LANGUAGE_MAP.values()),
            "languages_voice_checked": sum(v["voice_checked"] for v in LANGUAGE_MAP.values()),
            "languages_supported": len(LANGUAGE_MAP)}
