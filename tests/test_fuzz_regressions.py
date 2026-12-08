"""The fuzz checker's Round 1 violations that were fixed (fuzz/regressions/): each worker sequence is played again
on the rules path (mode "scripted") and the invariant it broke must hold now."""
import glob
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "fuzz"))

import run as fuzz_run  # noqa: E402
from invariants import INVARIANTS, check  # noqa: E402

CASES = sorted(glob.glob(os.path.join(ROOT, "fuzz", "regressions", "*.json")))


@pytest.fixture(scope="module")
def cl():
    return fuzz_run.Local()


def test_there_are_regressions():
    assert len(CASES) >= 20


@pytest.mark.parametrize("path", CASES, ids=[os.path.basename(p)[:-5].split("_", 1)[-1] for p in CASES])
def test_fixed_violation_stays_fixed(cl, path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    meta = {k: v for k, v in d["transcript"][0].items() if k in ("scenario", "order", "run")}
    follow = fuzz_run.compound_follow if meta.get("scenario") else None
    lines = d["workers"] if not meta.get("scenario") else [w for w in d["workers"] if w not in ("Yes", "No")]
    tr, session = fuzz_run.converse(cl, d["language"], lines, follow, meta)
    bad = check(tr, tr[-1]["resp"], session)
    assert d["invariant"] not in bad, bad.get(d["invariant"])
    assert not bad, bad


def test_all_seventeen_invariants_are_implemented():
    assert list(INVARIANTS) == [f"I{n}" for n in range(1, 18)]
