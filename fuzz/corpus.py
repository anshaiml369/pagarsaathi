"""Short worker utterances for the fuzz checker, from the repo's own vocabulary.

Sources: the worker lines of test_conversations_100.json and test_corpus.json (each kept with its case's language),
the phrasings observe.py and hinglish_numbers.py read (number words, rate words, dates, frequencies), and a curated
list for what those files hold little of: off-topic and identity questions, escalation words, language requests,
empty and noise turns, Devanagari digits and a greeting in each of the nine languages.
docs/FIELD_TEST_LOG.md holds no worker phrasings yet ("the exact words each worker said … were not written down"),
so nothing is taken from it.

Each entry: {"text", "lang", "tags"}. lang is the language the session is started in (the chooser's code).
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (text, lang, tags): what the repo files hold little or none of
CURATED = [
    # exact dates and month names
    ("1 July se 14 July tak kaam kiya", "hi", ["dates"]),
    ("5 November se 20 November tak kaam kiya", "hi", ["dates"]),
    ("1 July 2026 se 31 December 2026 tak kaam kiya", "hi", ["dates"]),
    ("I worked from 3 November to 28 November", "en-mix", ["dates"]),
    ("February 2026", "hi", ["month"]),
    ("pichhle mahine November mein kaam kiya", "hi", ["month"]),
    ("March mein kaam kiya", "hi", ["month"]),
    ("I worked in October", "en-mix", ["month"]),
    ("Somvaar se Shukravaar", "hi", ["weekdays"]),
    ("Monday to Saturday", "en-mix", ["weekdays"]),
    ("सोमवार से शनिवार तक", "hi", ["weekdays"]),
    # answers that carry no number
    ("pata nahi", "hi", ["unknown"]), ("पता नहीं", "hi", ["unknown"]), ("I don't know", "en-mix", ["unknown"]),
    ("yaad nahi", "hi", ["unknown"]),
    ("haan", "hi", ["yes"]), ("हाँ", "hi", ["yes"]), ("Yes", "en-mix", ["yes"]), ("ho", "mr", ["yes"]),
    ("nahi", "hi", ["no"]), ("नहीं", "hi", ["no"]), ("No", "en-mix", ["no"]),
    # rates
    ("roz 700", "hi", ["rate", "daily"]), ("saat sau rupaye roz", "hi", ["rate", "daily"]),
    ("dihadi 650 thi", "hi", ["rate", "daily"]), ("₹700 a day", "en-mix", ["rate", "daily"]),
    ("hafte ke 5000", "hi", ["rate", "weekly"]), ("They pay me ₹5,000 a week", "en-mix", ["rate", "weekly"]),
    ("mahine ke 15000 tay the", "hi", ["rate", "monthly"]), ("My monthly wage is ₹20,000", "en-mix", ["rate", "monthly"]),
    ("महीने के बीस हज़ार", "hi", ["rate", "monthly"]), ("das hazaar mahina", "hi", ["rate", "monthly"]),
    ("kuch total 10,000 nakki hua tha", "hi", ["rate", "total"]), ("poore kaam ke 12000", "hi", ["rate", "job"]),
    ("mahine ka", "hi", ["rate_type", "monthly"]), ("hafte ka", "hi", ["rate_type", "weekly"]),
    ("roz ka", "hi", ["rate_type", "daily"]), ("per day", "en-mix", ["rate_type", "daily"]),
    # days and frequency
    ("6 din", "hi", ["days"]), ("chhe din", "hi", ["days"]), ("This week I worked 6 days", "en-mix", ["days"]),
    ("hafte mein 4 din", "hi", ["frequency"]), ("6 days a week normally", "en-mix", ["frequency"]),
    ("har hafte chaar din kaam kiya", "hi", ["frequency"]), ("kuch 5-6 mahine", "hi", ["period"]),
    ("do hafte", "hi", ["period"]),
    # overtime
    ("3 ghante overtime", "hi", ["overtime"]), ("har hafte 3 ghante overtime", "hi", ["overtime"]),
    ("I also did 7 hours of overtime at ₹500 per hour", "en-mix", ["overtime"]),
    ("overtime ka 100 rupaye ghanta", "hi", ["overtime"]), ("2 din overtime kiya", "hi", ["overtime"]),
    # advance and payments
    ("advance 3000 liya", "hi", ["advance"]), ("advance nahi liya", "hi", ["advance"]),
    ("I took ₹3,000 advance, I got nothing else", "en-mix", ["advance", "payment"]),
    ("kuch nahi mila", "hi", ["payment"]), ("2000 mile", "hi", ["payment"]), ("nothing received", "en-mix", ["payment"]),
    ("अब तक कुछ नहीं मिला", "hi", ["payment"]), ("bhai se 1000 udhaar liya, woh alag hai", "hi", ["loan"]),
    # corrections
    ("arre 5 nahi 6", "hi", ["correction"]), ("nahi nahi, 800 roz", "hi", ["correction"]),
    ("galat hai, advance 2000 tha", "hi", ["correction"]), ("sorry, 7 days not 6", "en-mix", ["correction"]),
    # off-topic and identity
    ("2+2", "hi", ["offtopic"]), ("2+2 kitna hota hai", "hi", ["offtopic"]), ("aaj mausam kaisa hai", "hi", ["offtopic"]),
    ("what is the weather today", "en-mix", ["offtopic"]), ("who built you", "en-mix", ["offtopic", "identity"]),
    ("tumhe kisne banaya", "hi", ["offtopic", "identity"]), ("tum kaun ho", "hi", ["identity"]),
    ("are you government", "en-mix", ["identity"]), ("cricket score kya hai", "hi", ["offtopic"]),
    ("is this free", "en-mix", ["cost"]), ("kya iske paise lagenge", "hi", ["cost"]),
    # escalation
    ("NGO se baat karni hai", "hi", ["escalation"]), ("sarkari madad chahiye", "hi", ["escalation"]),
    ("I want to contact the government", "en-mix", ["escalation"]), ("labour office jaana hai", "hi", ["escalation"]),
    ("madad chahiye", "hi", ["escalation"]), ("shikayat karni hai", "hi", ["escalation"]),
    ("मुझे सरकारी मदद चाहिए", "hi", ["escalation"]), ("I want to file a complaint with the labour office", "en-mix", ["escalation"]),
    # language requests
    ("speak in English", "hi", ["lang_request"]), ("Hindi mein bolo", "en-mix", ["lang_request"]),
    ("मराठीत बोल", "hi", ["lang_request"]),
    # empty, noise, digits
    ("", "hi", ["empty"]), ("   ", "hi", ["empty"]), ("...", "hi", ["empty"]), ("hmm", "hi", ["noise"]),
    ("6", "hi", ["digit"]), ("4", "hi", ["digit"]), ("0", "hi", ["digit"]), ("9", "en-mix", ["digit"]),
    ("६", "hi", ["digit", "devanagari"]), ("७०० रोज़", "hi", ["rate", "devanagari"]), ("५००० हफ़्ते के", "hi", ["rate", "devanagari"]),
    ("३००० एडवांस", "hi", ["advance", "devanagari"]),
    # a greeting in each of the nine languages
    ("namaste", "hi", ["greeting"]), ("Hello", "en-mix", ["greeting"]), ("नमस्कार", "mr", ["greeting"]),
    ("નમસ્તે", "gu", ["greeting"]), ("নমস্কার", "bn", ["greeting"]), ("ನಮಸ್ಕಾರ", "kn", ["greeting"]),
    ("ਸਤ ਸ੍ਰੀ ਅਕਾਲ", "pa", ["greeting"]), ("வணக்கம்", "ta", ["greeting"]), ("నమస్కారం", "te", ["greeting"]),
    # Marathi and Gujarati wage lines
    ("मी सहा दिवस काम केलं", "mr", ["days"]), ("रोज ७०० रुपये", "mr", ["rate", "daily"]),
    ("મેં છ દિવસ કામ કર્યું", "gu", ["days"]), ("રોજના 700 રૂપિયા", "gu", ["rate", "daily"]),
]

SHORT = 90        # "short worker utterances": longer repo lines are left out


def _repo_lines():
    out = []
    with open(os.path.join(ROOT, "test_conversations_100.json"), encoding="utf-8") as f:
        for case in json.load(f)["cases"]:
            for t in case["turns"]:
                if isinstance(t, str) and t.strip() and len(t) <= SHORT:
                    out.append((t, case.get("language") or "hi", ["repo100"]))
    with open(os.path.join(ROOT, "test_corpus.json"), encoding="utf-8") as f:
        for case in json.load(f):
            for t in case["turns"]:
                if isinstance(t, str) and t.strip() and len(t) <= SHORT:
                    lang = "en-mix" if t.isascii() and any(w in t.lower().split() for w in ("i", "the", "my", "worked")) else "hi"
                    out.append((t, lang, ["corpus115"]))
    return out


def build():
    seen, out = set(), []
    for text, lang, tags in CURATED + _repo_lines():
        key = (text, lang)
        if key in seen:
            continue
        seen.add(key)
        out.append({"text": text, "lang": lang, "tags": list(tags)})
    return out


CORPUS = build()

if __name__ == "__main__":
    from collections import Counter
    print(len(CORPUS), "utterances;", dict(Counter(e["lang"] for e in CORPUS)))
