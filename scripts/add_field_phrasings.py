"""Fix 13: add real worker phrasings from the field to test_corpus_holdout.json, then check them offline.

    # one conversation, line by line, with the amount the worker is really owed
    python3 scripts/add_field_phrasings.py --utterance "kuch 3 hafte kaam kiya" --utterance "roz 600" \
        --utterance "advance nahi" --utterance "kuch nahi mila" --expected-outstanding 10800 --notes "W3, Thane"

    # every filled row of the "Phrasings to add" table in docs/FIELD_TEST_LOG.md
    python3 scripts/add_field_phrasings.py --from-log docs/FIELD_TEST_LOG.md

Each new case gets the holdout schema (id F1, F2, …), is skipped if the same turns are already in the file,
and is then played through the built-in rules path (no LLM, no network; evaluate.run_corpus_case "v4"). Only
the new entries are run, never the whole corpus. A failing case is still added: it is the next thing to fix.
Never put a name or a phone number in a phrasing.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOLDOUT = os.path.join(ROOT, "test_corpus_holdout.json")
FIELDS = ("id", "class", "turns", "expected_canonical", "expected_outstanding", "must_contain_in_agent",
          "must_not_repeat", "must_pass_hard", "scripted_confirm", "notes")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")


def _norm(turns):
    return tuple(re.sub(r"\s+", " ", t.strip().lower()) for t in turns)


def make_case(turns, expected_outstanding, case_id, cls="F field phrasing", notes="", canonical=None):
    turns = [t.strip() for t in turns if t and t.strip()]
    return {"id": case_id, "class": cls, "turns": turns, "expected_canonical": canonical or {},
            "expected_outstanding": expected_outstanding, "must_contain_in_agent": [], "must_not_repeat": True,
            "must_pass_hard": False, "scripted_confirm": False, "notes": notes}


def validate(case):
    """Raises ValueError if the case does not match the holdout schema (or carries a phone number)."""
    if set(case) != set(FIELDS):
        raise ValueError(f"fields must be exactly {FIELDS}")
    if not case["turns"] or not all(isinstance(t, str) and 0 < len(t) <= 500 for t in case["turns"]):
        raise ValueError("turns: one or more lines of at most 500 characters")
    if any(PHONE.search(t) for t in case["turns"] + [case["notes"]]):
        raise ValueError("a phone number is in the phrasing: remove it (no personal data in the corpus)")
    if not isinstance(case["expected_outstanding"], int) or case["expected_outstanding"] < 0:
        raise ValueError("expected_outstanding: a whole number of rupees, 0 or more")
    if not isinstance(case["expected_canonical"], dict) or not isinstance(case["must_contain_in_agent"], list):
        raise ValueError("expected_canonical must be an object, must_contain_in_agent a list")
    for k in ("must_not_repeat", "must_pass_hard", "scripted_confirm"):
        if not isinstance(case[k], bool):
            raise ValueError(f"{k} must be true or false")
    return case


def from_log(path):
    """(turns, expected outstanding, notes) for each filled row of the "Phrasings to add" table."""
    text = open(path, encoding="utf-8").read()
    m = re.search(r"^## Phrasings to add.*?\n((?:\|.*\n?)+)", text, re.M | re.S)
    out = []
    for line in (m.group(1).strip().split("\n")[2:] if m else []):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not cells[1] or not re.fullmatch(r"[\d,]+", cells[2] or ""):
            continue                                      # an empty template row
        turns = [t.strip() for t in cells[1].split(" / ") if t.strip()]
        out.append((turns, int(cells[2].replace(",", "")), f"{cells[0]} {cells[3] if len(cells) > 3 else ''}".strip()))
    return out


def add(cases_in, path=HOLDOUT):
    """Appends the new cases (skipping turns already present); returns the ones added."""
    data = json.load(open(path, encoding="utf-8"))
    have = {_norm(c["turns"]) for c in data}
    used = {c["id"] for c in data}
    n = 1 + max([int(c["id"][1:]) for c in data if re.fullmatch(r"F\d+", c["id"])] or [0])
    added = []
    for turns, owed, notes in cases_in:
        if _norm(turns) in have:
            continue
        while f"F{n}" in used:
            n += 1
        case = validate(make_case(turns, owed, f"F{n}", notes=notes))
        used.add(case["id"])
        have.add(_norm(turns))
        data.append(case)
        added.append(case)
    if added:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    return added


def check(cases):
    """Plays each new case on the built-in rules path, offline. Returns [(id, passed, outstanding, expected)]."""
    sys.path.insert(0, ROOT)
    os.environ.setdefault("PAGARSAATHI_AGENT", "off")
    import evaluate
    rows = []
    for case in cases:
        r = evaluate.run_corpus_case("v4", case)
        rows.append((case["id"], r["passed"], r["outstanding"], case["expected_outstanding"]))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--utterance", action="append", default=[], help="one worker line (repeat, in order)")
    ap.add_argument("--expected-outstanding", type=int, help="rupees the worker is really owed")
    ap.add_argument("--notes", default="", help="where and when (no names, no phone numbers)")
    ap.add_argument("--from-log", help="read the 'Phrasings to add' table of docs/FIELD_TEST_LOG.md")
    ap.add_argument("--file", default=HOLDOUT, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    todo = []
    if a.utterance:
        if a.expected_outstanding is None:
            ap.error("--expected-outstanding is needed with --utterance")
        todo.append((a.utterance, a.expected_outstanding, a.notes))
    if a.from_log:
        todo += from_log(a.from_log)
    if not todo and a.from_log:
        print(f"no filled rows in the 'Phrasings to add' table of {a.from_log} yet; nothing added")
        return 0
    if not todo:
        ap.error("give --utterance … --expected-outstanding N, or --from-log docs/FIELD_TEST_LOG.md")
    added = add(todo, a.file)
    print(f"added {len(added)} new case(s) to {os.path.basename(a.file)}; {len(todo) - len(added)} already there")
    for cid, passed, got, want in check(added):
        print(f"  {cid}: {'PASS' if passed else 'FAIL'} (rules path: owed {got}, expected {want})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
