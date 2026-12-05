"""The language lock: every line PagarSaathi shows is in the session language's script.

Allowed in any language: the product names below, digits, ₹ amounts, the case hash (hex) and the
case reference (PS-2026-0001). Everything else must be in the session language's own script.
"""
import re

LIMIT = 0.05                      # more than 5% of a line's letters in another script = a violation
PRODUCT_NAMES = ("PagarSaathi", "Wispr Flow", "WhatsApp", "iPhone", "Mac", "Fn")
HOME = {"hi": ("ऀ", "ॿ"), "mr": ("ऀ", "ॿ"), "gu": ("઀", "૿"),
        "en-mix": ("a", "z"), "en": ("a", "z")}
import lang5  # noqa: E402

HOME.update({c: lang5.T[c]["range"] for c in lang5.CODES})
_NAMES = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in PRODUCT_NAMES) + r")\b")
_CODES = re.compile(r"\bPS-\d{4}-\d{4}\b|\b[0-9a-f]{8,64}\b|https?://\S+|tel:\S+")


def letters(text):
    """The letters that count: product names, hashes, references and links taken out."""
    text = _CODES.sub(" ", _NAMES.sub(" ", text or ""))
    return [ch for ch in text.lower() if ch.isalpha()]


def foreign_share(text, lang):
    """Share of a line's letters that are NOT in the session language's script (0.0 when it has none)."""
    lo, hi = HOME.get(lang, HOME["hi"])
    ls = letters(text)
    return sum(not (lo <= ch <= hi) for ch in ls) / len(ls) if ls else 0.0


def violates(text, lang):
    """Another script above the limit; for English, also Hinglish written in Latin letters."""
    if foreign_share(text, lang) > LIMIT:
        return True
    if lang in ("en-mix", "en"):
        import language
        return language.hinglish_words(_NAMES.sub(" ", text or "")) >= 2
    return False


# The pre-written line used when a model's reply breaks the lock twice: never a mixed line.
TEMPLATE = {"hi": "माफ़ कीजिए, एक बार फिर से बताइए।", "mr": "माफ करा, पुन्हा एकदा सांगा.",
            "gu": "માફ કરશો, ફરી એક વાર કહો.", "en-mix": "Sorry, please say that once more."}


# Not in TEMPLATE: agent.py re-prompts only for the languages in TEMPLATE, by name, and has no name for these.
TEMPLATE_MORE = {c: lang5.T[c]["lock"] for c in lang5.CODES}


def template_line(lang):
    return TEMPLATE.get(lang) or TEMPLATE_MORE.get(lang) or TEMPLATE["hi"]
