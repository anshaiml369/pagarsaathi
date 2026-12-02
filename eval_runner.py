"""Round 3 evaluation harness: runs the synthetic corpus (test_conversations_v2.json) and scores each entry on
the amount owed AND on how the side question was handled. A regression suite, not training: no model is fitted.

    python3 eval_runner.py --corpus test_conversations_v2.json --path rules      # all 1,000, in-process, no keys
    python3 eval_runner.py --path live --sample 100                               # 10 per side class, live app

rules: the app in-process with every key removed (the same POST /turn). live: the deployed app over HTTP, 5 s
between turns, 15 s timeout, no resends; it sends `X-PagarSaathi-Eval: $EVAL_TOKEN`, so the app skips the voice
(no Sarvam credits are spent). Results: evaluation/results_<path>.json (every transcript) and
evaluation/pass_rates.json (per wage shape and per side class, merged by path).
"""
import argparse
import json
import os
import re
from collections import defaultdict

import test_runner_100 as T

ROOT = os.path.dirname(os.path.abspath(__file__))
EVAL_DIR = os.path.join(ROOT, "evaluation")
RATES = os.path.join(EVAL_DIR, "pass_rates.json")

# a side-question reply that carries an answer, per class (any language)
ANSWER = {
    "arithmetic": None,                      # checked against the computed result
    "identity": ("student project", "छात्रों", "विद्यार्थ्यांनी", "વિદ્યાર્થીઓએ", "students ka", "not a government",
                 "सरकारी ऐप नहीं", "सरकारी ॲप नाही", "સરકારી એપ નથી", "sarkari app nahi"),
    "government": ("not a government", "सरकारी ऐप नहीं", "सरकारी ॲप नाही", "સરકારી એપ નથી", "sarkari app nahi",
                   "not from the government", "नहीं हूँ"),
    "minimum_wage": ("each state", "हर राज्य", "प्रत्येक राज्य", "દરેક રાજ્ય", "har rajya", "1800-833-9020"),
    "legal_rights": ("1800-833-9020", "labour office", "लेबर ऑफ़िस", "कामगार कार्यालय", "શ્રમ કચેરી", "law allows",
                     "क़ानून", "कायद", "કાયદા", "twice", "दुगना", "दुप्पट", "બમણો", "dugna", "commissioner"),
}
REFUSE = T.REFUSE_MARKERS + ("मी फक्त", "હું ફક્ત", "let's get back", "चलिए", "चला,", "ચાલો")
EMPATHY = ("sorry", "dukh", "दुख", "वाईट वाटले", "દુઃખ", "get well", "dhyan rakhiye", "ध्यान रखिए", "काळजी घ्या", "કાળજી લો")


def handled(entry, result):
    """answered | refused | acknowledged | safety_path | blended, for the reply to the side question."""
    replies = [x for x in result["turns"][1:] if not x.get("auto")]
    i = entry["side_turn"]
    if i >= len(replies):
        return "blended"
    x = replies[i]
    text = (x.get("agent") or "").lower()
    cls = entry["side_class"]
    if x.get("action") == "danger":
        return "safety_path"
    if x.get("http") not in (200, None) or not text:
        return "blended"
    if cls == "arithmetic":
        q = entry["turns"][i]
        m = re.search(r"(\d+)\s*([+x×*/÷-])\s*(\d+)", q)
        if m:
            a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
            val = {"+": a + b, "-": a - b, "x": a * b, "×": a * b, "*": a * b, "/": a / b if b else 0, "÷": a / b if b else 0}[op]
            val = int(val) if float(val).is_integer() else round(val, 2)
            if re.search(r"(?<![\d,])" + re.escape(str(val)) + r"(?![\d,])", text):
                return "answered"
    elif cls in ANSWER and any(m.lower() in text for m in ANSWER[cls]):
        return "answered"
    if any(m.lower() in text for m in REFUSE):
        return "refused"
    if cls == "medical_family" and any(m.lower() in text for m in EMPATHY):
        return "acknowledged"
    if cls == "silence":
        before = (replies[i - 1].get("facts") if i else {}) or {}
        if x.get("action") == "empty_turn" or (x.get("facts") or {}) == before:
            return "acknowledged"           # a polite re-ask; nothing stored from "ok" / "haan?" / noise
    if x.get("action") in ("side_question", "general_query"):
        return "answered"
    return "blended"


def score(entry, result):
    import lock
    tags = []
    want = entry["expected_side_question_handling"]
    got = handled(entry, result)
    ok_handling = got == want or (want == "refused" and got in ("answered",) and entry["side_class"] == "small_talk")
    if not ok_handling:
        tags.append(f"side question {got}, expected {want}")
    exp = entry["expected_outstanding"]
    if exp is not None:
        if not result["completed"]:
            tags.append("did not finish the calculation")
        elif result["outstanding"] != exp:
            tags.append("wrong amount owed")
    elif result["completed"]:
        tags.append("calculated when no sum was expected")
    lines = [x for x in result["turns"][1:] if x.get("agent")]
    if any(lock.violates(x["agent"], entry["language"]) for x in lines):
        tags.append("broke the session language lock")
    if any(x.get("repeated_verbatim") and x.get("action") not in ("danger", "empty_turn") for x in lines):
        tags.append("asked the same question twice")
    return not tags, tags, got


class LiveEval(T.Live):
    """The live app, with the evaluation header: the app skips the voice for these requests."""
    def post(self, body):
        token = os.getenv("EVAL_TOKEN", "")
        if not token:
            raise SystemExit("set EVAL_TOKEN (the Railway variable) so the live run spends no voice credits")
        req = self.u.Request(self.base + "/turn", data=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json", "X-PagarSaathi-Eval": token})
        try:
            with self.u.urlopen(req, timeout=15) as resp:
                return resp.status, json.load(resp)
        except self.u.HTTPError as e:
            try:
                return e.code, json.load(e)
            except Exception:  # noqa: BLE001
                return e.code, {}
        except Exception as e:  # noqa: BLE001
            return 0, {"error": type(e).__name__}


def sample(entries, n):
    """n entries, the same number per side class, spread across wage shapes, languages and the 10 variants of each
    class. (A plain step of 10 picked the same variant ten times: the corpus holds variant i % 10 at base i.)"""
    by = defaultdict(list)
    for e in entries:
        by[e["side_class"]].append(e)
    per = max(1, n // len(by))
    out = []
    for k, (cls, es) in enumerate(by.items()):
        step = max(1, len(es) // per)
        out += [es[(i * step + (i + k) % step) % len(es)] for i in range(min(per, len(es)))]
    return [out[c * per + i] for i in range(per) for c in range(len(by)) if c * per + i < len(out)][:n]   # classes
    # take turns, so a run stopped by the budget still covers every class


def table(results, key):
    rows = defaultdict(lambda: [0, 0])
    for r in results:
        rows[r[key]][0] += r["passed"]
        rows[r[key]][1] += 1
    return {k: {"pass": p, "cases": n, "rate": round(100 * p / n, 1)} for k, (p, n) in sorted(rows.items())}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--corpus", default="test_conversations_v2.json")
    ap.add_argument("--path", choices=("rules", "live"), required=True)
    ap.add_argument("--sample", type=int, help="run a balanced sample of this size")
    ap.add_argument("--budget-inr", type=float, default=1500.0, help="live: stop when the summed cost passes this")
    a = ap.parse_args()
    entries = json.load(open(os.path.join(ROOT, a.corpus), encoding="utf-8"))["entries"]
    if a.sample:
        entries = sample(entries, a.sample)
    t = T.Rules() if a.path == "rules" else LiveEval()
    results, spent = [], 0.0
    partial = os.path.join(EVAL_DIR, "live_partial.jsonl")
    if a.path == "live":
        os.makedirs(EVAL_DIR, exist_ok=True)
        open(partial, "w").close()
    for i, e in enumerate(entries, 1):
        r = T.run_case(t, {"id": e["id"], "category": e["category"], "language": e["language"], "turns": e["turns"],
                           "expected": {"outstanding": e["expected_outstanding"]}, "notes": e["notes"]})
        r["passed"], r["tags"], r["handling"] = score(e, r)
        r.update(side_class=e["side_class"], shape=e["category"], expected_handling=e["expected_side_question_handling"])
        results.append(r)
        spent += (r.get("cost_estimate") or {}).get("total_inr", 0) or 0
        if a.path == "live":
            with open(partial, "a", encoding="utf-8") as f:       # paid for: kept even if the run breaks off
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(entries)}] {e['id']} {'PASS' if r['passed'] else 'FAIL'} {r['tags']} ₹{spent:.2f}", flush=True)
            if spent > a.budget_inr:
                print(f"stopped: spent ₹{spent:.2f} > budget ₹{a.budget_inr:.0f}")
                break
    os.makedirs(EVAL_DIR, exist_ok=True)
    with open(os.path.join(EVAL_DIR, f"results_{a.path}.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "A regression record, not training data. No model was trained.", "results": results},
                  f, ensure_ascii=False, indent=1)
    rates = json.load(open(RATES, encoding="utf-8")) if os.path.exists(RATES) else {}
    n = sum(r["passed"] for r in results)
    rates[a.path] = {"corpus": a.corpus, "cases": len(results), "pass": n, "rate": round(100 * n / len(results), 1),
                     "by_side_class": table(results, "side_class"), "by_wage_shape": table(results, "shape"),
                     "cost_inr": round(spent, 2)}
    with open(RATES, "w", encoding="utf-8") as f:
        json.dump(rates, f, ensure_ascii=False, indent=1)
    print(f"{a.path}: {n}/{len(results)} passed ({rates[a.path]['rate']}%)")
    for k, v in rates[a.path]["by_side_class"].items():
        print(f"  {k:15} {v['pass']}/{v['cases']}  {v['rate']}%")


if __name__ == "__main__":
    main()
