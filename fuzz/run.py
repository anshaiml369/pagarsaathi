"""The fuzz checker: every corpus utterance as a one-turn session, 50 five-turn random walks, the compound case in
every order of its five lines (I12) and the scripted compound demo three times over (I17); I1–I17 on every transcript.

    python3 fuzz/run.py                      # in-process (the Flask test client), the rules path
    python3 fuzz/run.py --base https://…     # a deployed app over HTTP
    python3 fuzz/run.py --seed 7             # the random walks' seed (default: a new one each run, printed)

Every request is mode "scripted": the built-in rules, no model call and no voice clip. Each violation is written to
fuzz/failures/<timestamp>_<invariant>_<hash>.json (the transcript with session IDs redacted, the invariant, expected
and observed); the folder is emptied at the start of each run. A summary goes to fuzz/runs/<timestamp>.json.
"""
import argparse
import concurrent.futures
import hashlib
import itertools
import json
import logging
import os
import random
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from corpus import CORPUS  # noqa: E402
from invariants import INVARIANTS, check  # noqa: E402

FAIL_DIR = os.path.join(HERE, "failures")
RUN_DIR = os.path.join(HERE, "runs")
COMPOUND = ["This week I worked 6 days", "They pay me ₹5,000 a week", "6 days a week normally",
            "I also did 7 hours of overtime at ₹500 per hour", "I took ₹3,000 advance, I got nothing else"]
WALKS, WALK_TURNS, SCRIPTED_RUNS, TURN_CAP = 50, 5, 3, 16


class Local:
    """The app in this process, through Flask's test client."""
    def __init__(self):
        os.environ.setdefault("PAGARSAATHI_AGENT", "off")
        import app as A
        logging.getLogger("app").setLevel(logging.WARNING)
        A.app.logger.setLevel(logging.WARNING)
        self.A, self.c = A, A.app.test_client()

    def post(self, body):
        r = self.c.post("/turn", json={**body, "mode": "scripted"})
        return r.status_code, r.get_json(silent=True) or {}

    def session(self, sid):
        return self.A.SESSIONS.get(sid)


class Live:
    def __init__(self, base):
        import httpx
        self.base, self.h = base.rstrip("/"), httpx.Client(timeout=30)

    def post(self, body):
        try:
            r = self.h.post(self.base + "/turn", json={**body, "mode": "scripted"})
            return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else {})
        except Exception as e:  # noqa: BLE001 - a network failure is an I7 violation, not a crash
            return 0, {"error": type(e).__name__}

    def session(self, sid):
        try:
            return self.h.get(self.base + "/state", params={"session_id": sid}).json()
        except Exception:  # noqa: BLE001
            return None


def converse(cl, lang, lines, follow=None, meta=None):
    """One session: the opening, then each line; `follow(resp)` may add answers once the lines run out."""
    status, resp = cl.post({"language": lang})
    tr = [{"worker": None, "status": status, "resp": resp, **(meta or {})}]
    sid = resp.get("session_id")
    queue = list(lines)
    while sid and len(tr) <= TURN_CAP:
        if queue:
            text = queue.pop(0)
        else:
            text = follow(tr[-1]["resp"]) if follow else None
            if text is None:
                break
        status, resp = cl.post({"session_id": sid, "text": text})
        tr.append({"worker": text, "status": status, "resp": resp})
        if resp.get("case_data") and not queue:
            break
    return tr, (cl.session(sid) if sid else None)


def compound_follow(resp):
    """After the five lines: yes to a read-back or a proposed number; "no" to the overtime-or-anything-else prompt."""
    if resp.get("state") == "CONFIRM" or resp.get("action") == "confirm_derived":
        return "Yes"
    if resp.get("state") == "ASK_EXTRAS":
        return "No"
    return None


def scenarios(seed):
    rng = random.Random(seed)
    out = [("single", e["lang"], [e["text"]], None, {}) for e in CORPUS]
    by_lang = {}
    for e in CORPUS:
        by_lang.setdefault(e["lang"], []).append(e["text"])
    for e in rng.sample(CORPUS, WALKS):
        pool = by_lang[e["lang"]] if len(by_lang[e["lang"]]) > 10 else by_lang["hi"]
        out.append(("walk", e["lang"], [e["text"]] + [rng.choice(pool) for _ in range(WALK_TURNS - 1)], None, {}))
    for order in itertools.permutations(range(len(COMPOUND))):
        out.append(("compound_order", "en-mix", [COMPOUND[i] for i in order], compound_follow,
                    {"scenario": "compound_order", "order": list(order)}))
    for n in range(SCRIPTED_RUNS):
        out.append(("scripted_repeat", "en-mix", COMPOUND + ["Yes"], compound_follow, {"scenario": "scripted_repeat", "run": n}))
    return out


def _redact(tr):
    out = []
    for t in tr:
        resp = dict(t.get("resp") or {})
        for k in ("session_id", "reference_id", "case_id"):
            if resp.get(k):
                resp[k] = "REDACTED"
        out.append({**t, "resp": resp})
    return out


def run_one(cl, sc):
    kind, lang, lines, follow, meta = sc
    tr, session = converse(cl, lang, lines, follow, meta)
    return kind, lang, tr, check(tr, tr[-1]["resp"], session)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.getenv("FUZZ_BASE", ""))
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    seed = a.seed if a.seed is not None else random.randrange(1, 10**6)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.rmtree(FAIL_DIR, ignore_errors=True)
    os.makedirs(FAIL_DIR)
    os.makedirs(RUN_DIR, exist_ok=True)
    scs = scenarios(seed)
    started = time.time()
    if a.base:
        clients = [Live(a.base) for _ in range(a.workers)]
        with concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
            results = list(ex.map(lambda p: run_one(clients[p[0] % a.workers], p[1]), enumerate(scs)))
    else:
        cl = Local()
        results = [run_one(cl, sc) for sc in scs]
    counts = {k: 0 for k in INVARIANTS}
    turns = 0
    for kind, lang, tr, bad in results:
        turns += len(tr) - 1
        for inv, why in bad.items():
            counts[inv] += 1
            body = {"invariant": inv, "expected": INVARIANTS[inv].__doc__.strip(), "observed": why, "kind": kind,
                    "language": lang, "workers": [t["worker"] for t in tr[1:]], "transcript": _redact(tr)}
            h = hashlib.sha1(json.dumps([inv, lang, body["workers"]], ensure_ascii=False).encode()).hexdigest()[:10]
            with open(os.path.join(FAIL_DIR, f"{stamp}_{inv}_{h}.json"), "w", encoding="utf-8") as f:
                json.dump(body, f, ensure_ascii=False, indent=1)
    summary = {"stamp": stamp, "base": a.base or "in-process", "seed": seed, "sessions": len(results), "turns": turns,
               "seconds": round(time.time() - started, 1), "violations": sum(counts.values()),
               "invariants_failing": sum(1 for v in counts.values() if v), "counts": counts}
    with open(os.path.join(RUN_DIR, f"{stamp}.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "counts"}))
    print(" ".join(f"{k}={v}" for k, v in counts.items()))
    return summary


if __name__ == "__main__":
    main()
