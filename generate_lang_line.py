"""Generate the one language sentence from language_status.json and write it into the docs.

The sentence is never hand-written: it lists the languages the app offers, the languages
whose voice passed but whose fixed lines are not translated, and those with no voice, with the reason.
A language is offered only if languages.offerable() holds: live voice check passed, every fixed
line translated, and one full live LLM conversation reached the right amount (live_e2e).
It replaces the text between <!-- lang-line --> and <!-- /lang-line --> in each file.

    python3 generate_lang_line.py            # print the sentence and update README.md, PITCH_DECK.md
    python3 generate_lang_line.py --print    # print only
"""
import re
import sys

from languages import LANGS, offerable, status

ORDER = ["hi", "mr", "gu", "en-IN", "bn", "kn", "pa", "ta", "te", "ml", "or"]
FILES = ["README.md", "PITCH_DECK.md"]
MARK = re.compile(r"(<!-- lang-line -->).*?(<!-- /lang-line -->)", re.S)
NOTE_MARK = re.compile(r"(<!-- lang-note -->).*?(<!-- /lang-note -->)", re.S)


def names(codes):
    n = [LANGS[c]["name"] for c in codes]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1]


def sentence():
    res = status()
    if not res:
        raise SystemExit("language_status.json is missing: run verify_languages.py first")
    offered = [c for c in ORDER if offerable(res.get(c, {}), LANGS[c])]
    voice_only = [c for c in ORDER if res.get(c, {}).get("pass") and c not in offered]
    no_voice = [c for c in ORDER if res.get(c, {}).get("reason") == "no_sarvam_tts_speaker"]
    failed = [c for c in ORDER if c in res and not res[c].get("pass") and c not in no_voice]
    parts = [f"Languages: {names(offered)}."]
    if voice_only:
        parts.append(f"Not offered, voice verified but the app's fixed lines are not translated: {names(voice_only)}.")
    if failed:
        parts.append(f"Not offered, live voice check failed: {names(failed)}.")
    if no_voice:
        parts.append(f"Not offered: {names(no_voice)} — no voice on the TTS model we use (Sarvam Bulbul `v4-flash`).")
    for c in offered:
        gap = res[c].get("live_e2e", {}).get("gap")
        if gap:
            parts.append(f"Known gap in the live {LANGS[c]['name']} run, which reached the right amount: {gap}.")
    parts.append("The worker picks the language on the first screen; it is held for the whole session and changes "
                 "only when the worker asks for another one.")
    return " ".join(parts)


def note():
    """The translation note, naming only the offered languages (same gate as the sentence)."""
    res = status()
    offered = [c for c in ["en-IN", "gu", "mr", "hi"] if offerable(res.get(c, {}), LANGS[c])]
    return (f"Translation note: the {names(offered)} UI strings were produced by the build and verified by a "
            f"live conversation reaching the correct amount. A native-speaker review is planned before the finale.")


def main():
    line, tnote = sentence(), note()
    print(line)
    print(tnote)
    if "--print" in sys.argv:
        return
    for path in FILES:
        text = open(path, encoding="utf-8").read()
        new, n = MARK.subn(lambda m: m.group(1) + line + m.group(2), text)
        if n != 1:
            raise SystemExit(f"{path}: expected one lang-line marker, found {n}")
        new = NOTE_MARK.sub(lambda m: m.group(1) + tnote + m.group(2), new)
        open(path, "w", encoding="utf-8").write(new)
        print(f"updated {path}")


if __name__ == "__main__":
    main()
