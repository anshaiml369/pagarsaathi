"""Writes docs/NATIVE_STRING_REVIEW.md (fix 14): every Marathi and Gujarati string a worker sees or hears,
next to its English and Hindi meaning, with an empty "Native Speaker Correction" column.

    python3 scripts/native_review_sheet.py

The strings are read from the code (i18n.py, static/app.js, drafts.py, emergency.py, worker_help.py,
conversation.py, lock.py, app.py, templates/complaint.md), so rerun it after any text change.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import app  # noqa: E402  (loads every module the strings live in)
import conversation as c  # noqa: E402
import drafts  # noqa: E402
import emergency  # noqa: E402
import i18n  # noqa: E402
import lock  # noqa: E402
import worker_help  # noqa: E402


def cell(v):
    if isinstance(v, (tuple, list)):
        v = v[0]
    return str(v if v is not None else "").replace("|", "\\|").replace("\n", " ⏎ ").strip()


rows = []          # (source, key, en, hi, mr, gu)


def add(source, key, en, hi, mr, gu):
    if mr or gu:
        rows.append((source, key, cell(en), cell(hi), cell(mr), cell(gu)))


def by_lang(source, table, en="en-mix", hi="hi", flatten=None):
    """A {lang: {key: text}} table (or {lang: text})."""
    langs = [table.get(en) or table.get("en"), table.get(hi) or table.get("hi-roman"), table.get("mr"), table.get("gu")]
    if all(isinstance(t, str) or t is None for t in langs):
        add(source, "", *langs)
        return
    keys = list((langs[0] or langs[2] or {}).keys())
    for k in keys:
        vals = [(t or {}).get(k) for t in langs]
        if any(isinstance(v, dict) for v in vals):
            for k2 in (vals[0] or vals[2] or {}):
                add(source, f"{k}.{k2}", *[(v or {}).get(k2) for v in vals])
        else:
            add(source, k, *vals)


# 1. fixed conversation lines: Hindi key -> Marathi / Gujarati / English
mr_t, gu_t, en_t = i18n._table("mr"), i18n._table("gu"), i18n._table("en-mix")
for key in mr_t:
    add("i18n.py (conversation lines)", "", en_t.get(key), key, mr_t.get(key), gu_t.get(key))

# 2. on-screen UI (static/app.js)
js = open("static/app.js", encoding="utf-8").read()
ui = {}
for lang in ("hi", "mr", "gu", "en"):
    block = re.search(r"\n    %s: \{(.*?)\n    \w+: \{" % lang, js, re.S).group(1)
    extra = re.search(r"Object\.assign\(UI\.%s, \{(.*?)\}\);" % lang, js, re.S).group(1)
    ui[lang] = {k: (a or b) for k, a, b in re.findall(r"(\w+): (?:'((?:[^'\\]|\\.)*)'|\"([^\"]*)\")", block + extra)}
for k in ui["en"]:
    add("static/app.js (screen)", k, ui["en"].get(k), ui["hi"].get(k), ui["mr"].get(k), ui["gu"].get(k))

# 3. the rest, table by table
for source, table in [
    ("i18n.py monthly read-back", i18n._MONTHLY), ("i18n.py weekly read-back", i18n._WEEKLY),
    ("i18n.py part-month read-back", i18n._PART), ("i18n.py result-card extras", i18n._CARD_EXTRAS),
    ("i18n.py closing lines", i18n.CLOSING), ("i18n.py action errors", i18n.ACTION_ERRORS),
    ("i18n.py months-range question", {**i18n._MONTHS_RANGE, "hi": "{a} ya {b} mahine — kitne mahine ka paisa baaki hai?"}),
    ("drafts.py WhatsApp message", drafts.MESSAGE), ("drafts.py action status", drafts.STATUS),
    ("drafts.py saved-case pages", drafts.PAGE), ("drafts.py /case lines", drafts.CASE_LINES),
    ("emergency.py advance request", emergency.LINES), ("emergency.py reasons", emergency.REASON),
    ("worker_help.py general answers", worker_help.ANSWERS), ("conversation.py 24h follow-up", c.FOLLOWUP_DEMO),
    ("conversation.py weekly overtime note", c.OT_WEEK_NOTE), ("lock.py fallback line", lock.TEMPLATE),
    ("app.py language switch", app.LANGUAGE_ACK),
]:
    by_lang(source, table)
for source, table in [("emergency.py card labels", emergency.CARD), ("emergency.py request message", emergency.MESSAGE),
                      ("emergency.py written record", emergency.RECORD)]:
    for i in range(len(table["en-mix"])):
        add(source, str(i + 1), table["en-mix"][i], table["hi"][i], table["mr"][i], table["gu"][i])
for i, (en, hi, mr, gu) in enumerate(zip(*(i18n.MONTHS[k] for k in ("en-mix", "hi", "mr", "gu")))):
    add("i18n.py month names", str(i + 1), en, hi, mr, gu)

# 4. the complaint draft template
tpl = open("templates/complaint.md", encoding="utf-8").read()
secs = {m.group(1): m.group(2).strip().split("\n") for m in re.finditer(r"^## (\S+)\n(.*?)(?=^## |\Z)", tpl, re.S | re.M)}
for i in range(max(len(v) for v in secs.values())):
    add("templates/complaint.md", str(i + 1), *[secs.get(k, [""] * 99)[i] if i < len(secs.get(k, [])) else ""
                                               for k in ("en-mix", "hi", "mr", "gu")])

# de-duplicate identical rows (the same text reused in two places)
seen, uniq = set(), []
for r in rows:
    if r[2:] not in seen:
        seen.add(r[2:])
        uniq.append(r)
mr_n = sum(1 for r in uniq if r[4])
gu_n = sum(1 for r in uniq if r[5])

out = [
    "# Native speaker review: Marathi and Gujarati strings",
    "",
    "Fix 14. Every Marathi and Gujarati line a worker sees or hears, next to its English and Hindi meaning. "
    "Two native speakers (one per language) read each row during field testing and write the corrected line in "
    "the last column; leave it empty when the line is right. Placeholders like `{m}`, `{a}`, `{d}` are filled in by "
    "the code: keep them exactly as they are. Generated by `python3 scripts/native_review_sheet.py`; "
    "corrections go back into the source file named in the first column.",
    "",
    f"**{mr_n} Marathi strings · {gu_n} Gujarati strings.**",
    "",
    "## Marathi (mr)",
    "",
    "| # | Source | Key | English | Hindi | Marathi | Native Speaker Correction |",
    "|---|---|---|---|---|---|---|",
]
n = 0
for src, key, en, hi, mr, gu in uniq:
    if mr:
        n += 1
        out.append(f"| {n} | {src} | {key} | {en} | {hi} | {mr} | |")
out += ["", "## Gujarati (gu)", "",
        "| # | Source | Key | English | Hindi | Gujarati | Native Speaker Correction |",
        "|---|---|---|---|---|---|---|"]
n = 0
for src, key, en, hi, mr, gu in uniq:
    if gu:
        n += 1
        out.append(f"| {n} | {src} | {key} | {en} | {hi} | {gu} | |")
open("docs/NATIVE_STRING_REVIEW.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(f"wrote docs/NATIVE_STRING_REVIEW.md: {mr_n} Marathi, {gu_n} Gujarati strings")
