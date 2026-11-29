"""Generate the one language sentence from language_status.json and write it into the docs.

The sentence is never hand-written: it lists the languages the app offers (live voice check
passed AND every fixed line translated, the same rule as languages.offered()), the languages
whose voice passed but which are not offered yet, and those not offered at all, with the reason.
It replaces the text between <!-- lang-line --> and <!-- /lang-line --> in each file.

    python3 generate_lang_line.py            # print the sentence and update README.md, PITCH_DECK.md
    python3 generate_lang_line.py --print    # print only
"""
import re
import sys

from languages import LANGS, status

ORDER = ["hi", "en-IN", "bn", "gu", "kn", "mr", "pa", "ta", "te", "ml", "or"]
FILES = ["README.md", "PITCH_DECK.md"]
MARK = re.compile(r"(<!-- lang-line -->).*?(<!-- /lang-line -->)", re.S)


def names(codes):
    n = [LANGS[c]["name"] for c in codes]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1] if len(n) == 2 else ", ".join(n)


def sentence():
    res = status()
    if not res:
        raise SystemExit("language_status.json is missing: run verify_languages.py first")
    offered = [c for c in ORDER if res.get(c, {}).get("pass") and LANGS[c]["app_support"] == "full"]
    voice_only = [c for c in ORDER if res.get(c, {}).get("pass") and LANGS[c]["app_support"] != "full"]
    no_voice = [c for c in ORDER if res.get(c, {}).get("reason") == "no_sarvam_tts_speaker"]
    failed = [c for c in ORDER if c in res and not res[c].get("pass") and c not in no_voice]
    parts = [f"Languages: {names(offered)}."]
    if voice_only:
        parts.append(f"Voice verified on the live app but not offered yet, because the app's fixed lines "
                     f"are not translated: {names(voice_only)}.")
    if failed:
        parts.append(f"Not offered, live voice check failed: {names(failed)}.")
    if no_voice:
        parts.append(f"Not offered: {names(no_voice)} — Sarvam's TTS does not currently provide voices "
                     f"for these; on the roadmap.")
    parts.append("Detection and reply happen in the worker's language when it is offered; "
                 "otherwise the agent uses Hindi.")
    return " ".join(parts)


def main():
    line = sentence()
    print(line)
    if "--print" in sys.argv:
        return
    for path in FILES:
        text = open(path, encoding="utf-8").read()
        new, n = MARK.subn(lambda m: m.group(1) + line + m.group(2), text)
        if n != 1:
            raise SystemExit(f"{path}: expected one lang-line marker, found {n}")
        open(path, "w", encoding="utf-8").write(new)
        print(f"updated {path}")


if __name__ == "__main__":
    main()
