"""Reads fuzz/failures/ and prints: invariant ID | violation count | 3 example repros."""
import collections
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from invariants import INVARIANTS  # noqa: E402


def table(folder=os.path.join(HERE, "failures")):
    by = collections.defaultdict(list)
    for p in sorted(glob.glob(os.path.join(folder, "*.json"))):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        by[d["invariant"]].append((os.path.basename(p), d))
    rows = ["| Invariant | Violations | Example repros |", "|---|---|---|"]
    for inv in INVARIANTS:
        items = by.get(inv, [])
        ex = "<br>".join(f"`{name}`: {' / '.join(repr(w) for w in d['workers'])[:110]} → {d['observed'][:140]}"
                         for name, d in items[:3])
        rows.append(f"| {inv} | {len(items)} | {ex or '—'} |")
    total = sum(len(v) for v in by.values())
    rows.append(f"\n{total} violations across {sum(1 for v in by.values() if v)} invariants")
    return "\n".join(rows)


if __name__ == "__main__":
    print(table(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "failures")))
