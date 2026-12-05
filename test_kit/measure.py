"""Word error rate of dictation per language and per volume, from a CSV in test_kit/schema.csv.

    python3 test_kit/measure.py test_kit/sample.csv            # writes test_kit/REPORT.md
    python3 test_kit/measure.py data.csv --out other.md

Offline: reads one CSV, writes one Markdown file, makes no network call. Uses jiwer when it is installed; otherwise
a word-level Levenshtein distance in this file (the report says which). Nothing is trained.

WER = (substitutions + deletions + insertions) / words in intended_text, after the same normalisation on both sides:
Unicode NFC, lower case, punctuation removed (including the danda), spaces collapsed. Digits stay digits.
"""
import argparse
import csv
import os
import sys
import unicodedata
from collections import defaultdict

LANGS = ("hi", "en-mix", "mr", "gu", "bn", "kn", "pa", "ta", "te")
MODES = ("normal", "low")
COLUMNS = ("row_id", "language", "intended_text", "mode", "actual_text", "notes")
NAMES = {"hi": "Hindi", "en-mix": "Hinglish / English", "mr": "Marathi", "gu": "Gujarati", "bn": "Bengali", "kn": "Kannada",
         "pa": "Punjabi", "ta": "Tamil", "te": "Telugu"}

try:
    import jiwer  # noqa: F401
    ENGINE = "jiwer " + getattr(jiwer, "__version__", "")
except ImportError:
    jiwer = None
    ENGINE = "built-in word-level Levenshtein (jiwer is not installed)"


def normalise(text):
    t = unicodedata.normalize("NFC", text or "").lower().replace("‌", "").replace("‍", "")
    # punctuation and symbols become spaces (the danda "।" included); letters, digits and the vowel signs that Python's
    # \w does not count as letters (Devanagari "ि", Tamil "ு"...) stay, so a word is never split in two
    t = "".join(" " if unicodedata.category(ch)[0] in "PS" else ch for ch in t)
    return " ".join(t.split())


def edits(ref_words, hyp_words):
    """Minimum substitutions + deletions + insertions turning ref into hyp (word level)."""
    prev = list(range(len(hyp_words) + 1))
    for i, r in enumerate(ref_words, 1):
        cur = [i] + [0] * len(hyp_words)
        for j, h in enumerate(hyp_words, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1]


def errors(intended, actual):
    """(word errors, reference words) for one row, both texts normalised."""
    ref, hyp = normalise(intended).split(), normalise(actual).split()
    if not ref:
        return 0, 0
    if jiwer is not None:
        out = jiwer.process_words(" ".join(ref), " ".join(hyp) if hyp else "")
        return out.substitutions + out.deletions + out.insertions, len(ref)
    return edits(ref, hyp), len(ref)


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"{path}: missing columns {missing}; expected {list(COLUMNS)}")
        rows = list(reader)
    bad = [r["row_id"] for r in rows if r["language"] not in LANGS or r["mode"] not in MODES]
    if bad:
        sys.exit(f"{path}: rows with an unknown language or mode: {bad}")
    return rows


def measure(rows):
    cells = defaultdict(lambda: [0, 0, 0])       # (lang, mode) -> [errors, ref words, rows]
    scored, empty = [], 0
    for r in rows:
        if not (r.get("actual_text") or "").strip():
            empty += 1
            continue
        e, n = errors(r["intended_text"], r["actual_text"])
        if n == 0:
            continue
        c = cells[(r["language"], r["mode"])]
        c[0], c[1], c[2] = c[0] + e, c[1] + n, c[2] + 1
        scored.append({**r, "wer": e / n})
    return cells, scored, empty


def pct(x):
    return f"{100 * x:.1f}%"


def headline(cells):
    """The language where low volume is furthest above normal, as a relative increase."""
    best = None
    for lang in LANGS:
        n, low = cells.get((lang, "normal")), cells.get((lang, "low"))
        if not (n and low and n[1] and low[1]):
            continue
        wn, wl = n[0] / n[1], low[0] / low[1]
        if wn == 0:
            gap = None if wl == 0 else float("inf")
        else:
            gap = (wl - wn) / wn
        if gap is not None and (best is None or (gap, wl) > (best[1], best[3])):   # ties (no normal errors): the worse low WER
            best = (lang, gap, wn, wl)
    if best is None:
        return "No language has both normal and low rows with errors to compare yet."
    lang, gap, wn, wl = best
    if gap == float("inf"):
        return (f"Low-voice dictation is worse than normal volume in {NAMES[lang]}: WER {pct(wl)} at low volume against "
                f"{pct(wn)} at normal volume (no relative figure: normal volume had no errors).")
    return (f"Low-voice dictation is {100 * gap:.0f}% worse than normal volume in {NAMES[lang]} "
            f"(WER {pct(wl)} low vs {pct(wn)} normal).")


def report(path, rows, cells, scored, empty):
    sample = any("SAMPLE ROW" in (r.get("notes") or "") for r in rows)
    out = ["# Indian voice test kit: report", ""]
    if sample:
        out += ["> **SAMPLE DATA.** These rows were made up to test the script. The numbers below are not measurements of "
                "any dictation app and must not be quoted.", ""]
    out += [f"- **Input:** `{os.path.basename(path)}`, {len(rows)} rows",
            f"- **Scored:** {len(scored)} rows. **Excluded (empty `actual_text`):** {empty}",
            f"- **WER engine:** {ENGINE}",
            "- **WER:** word errors (substitutions + deletions + insertions) ÷ words intended, summed over the rows in each "
            "cell. Both texts are lower-cased, NFC-normalised and stripped of punctuation first.", "",
            "## Headline", "", ("Sample only: " if sample else "") + headline(cells), "",
            "## WER by language and volume", "", "| Language | Normal: WER (rows) | Low: WER (rows) |", "|---|---|---|"]
    for lang in LANGS:
        if not any((lang, m) in cells for m in MODES):
            continue
        cols = []
        for m in MODES:
            c = cells.get((lang, m))
            cols.append(f"{pct(c[0] / c[1])} ({c[2]})" if c else "— (0)")
        out.append(f"| {NAMES[lang]} (`{lang}`) | {cols[0]} | {cols[1]} |")
    out += ["", "## The ten worst rows", "", "| # | Row | Language | Volume | WER | Intended | Dictated |", "|---|---|---|---|---|---|---|"]
    worst = sorted(scored, key=lambda r: (-r["wer"], r["row_id"]))[:10]
    for i, r in enumerate(worst, 1):
        cell = lambda s: (s or "").replace("|", "\\|")                     # noqa: E731
        out.append(f"| {i} | {r['row_id']} | {r['language']} | {r['mode']} | {pct(r['wer'])} | {cell(r['intended_text'])} | "
                   f"{cell(r['actual_text'])} |")
    if not worst:
        out.append("| — | no scored rows | | | | | |")
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "REPORT.md"))
    a = p.parse_args(argv)
    rows = read(a.csv)
    cells, scored, empty = measure(rows)
    text = report(a.csv, rows, cells, scored, empty)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
