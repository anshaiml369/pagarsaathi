"""Phase 5: the random walks of run.py, played on the rules path (mode "scripted") and on the agentic path (the
tool-using agent with a model, in this process), compared: the final outstanding, and which slots got filled.

    python3 fuzz/differential.py --seed 1 --budget-usd 0.40

The model costs money, so the run stops before a walk would start once the measured spend (cost.estimate on each
session) passes --budget-usd; the walks not run are listed. No voice clip is made (agent_audio is stubbed).
Writes fuzz/divergences.json. Nothing is fixed here.
"""
import argparse
import json
import logging
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
os.environ["PAGARSAATHI_AGENT"] = "on"

import app as A  # noqa: E402
import run as R  # noqa: E402

SLOTS = ("days", "rate", "advance", "payments")


def play(cl, lang, lines, scripted):
    body = {"language": lang} | ({"mode": "scripted"} if scripted else {})
    r = cl.post("/turn", json=body).get_json()
    sid, out = r["session_id"], []
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t, **({"mode": "scripted"} if scripted else {})})
        out.append((r.status_code, r.get_json(silent=True) or {}))
    return sid, out


def summary(out):
    last = out[-1][1] if out else {}
    facts = last.get("facts") or {}
    return {"outstanding": (last.get("case_data") or {}).get("outstanding"),
            "filled": sorted(k for k in SLOTS if facts.get(k) is not None), "facts": {k: facts.get(k) for k in SLOTS},
            "state": last.get("state"), "statuses": sorted({s for s, _ in out}),
            "sources": [d.get("text_source") for _, d in out]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--budget-usd", type=float, default=0.40)
    a = ap.parse_args()
    if not A.agent_llm.enabled():
        print("no model key: the agentic path cannot run; skipped")
        return
    logging.disable(logging.WARNING)
    A.agent_audio = lambda *x, **k: (None, None)
    A.rate_limited = lambda: False                 # this process's own limiter (120 turns / 10 minutes per visitor)
    cl = A.app.test_client()
    # one probe turn: a model that answers no request (no credit, a bad key) would compare the rules with themselves
    _, probe = play(cl, "hi", ["6 din kaam kiya, roz 700"], False)
    if probe[-1][1].get("text_source") not in ("agent", "llm", "agentic"):
        why = probe[-1][1].get("llm_error") or "the agentic path fell back to the rules"
        out = {"seed": a.seed, "skipped": True, "reason": f"model provider unavailable: {why}", "divergences": []}
        with open(os.path.join(HERE, "divergences.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print("skipped:", out["reason"])
        return
    walks = [sc for sc in R.scenarios(a.seed) if sc[0] == "walk"]
    spent, rows, skipped = 0.0, [], []
    for n, (_, lang, lines, _, _) in enumerate(walks):
        if spent >= a.budget_usd:
            skipped.append(n)
            continue
        _, rules = play(cl, lang, lines, True)
        sid, agentic = play(cl, lang, lines, False)
        est = A.cost.estimate(A.SESSIONS[sid])
        spent += est["llm_inr"] / est["usd_inr"]
        r, g = summary(rules), summary(agentic)
        diff = []
        if r["outstanding"] != g["outstanding"]:
            diff.append("outstanding")
        if r["filled"] != g["filled"]:
            diff.append("slots filled")
        rows.append({"walk": n, "language": lang, "workers": lines, "rules": r, "agentic": g, "differs": diff})
        print(f"walk {n:2d} {lang:6s} {'DIFF ' + ','.join(diff) if diff else 'same'}  spent ${spent:.3f}", flush=True)
    out = {"seed": a.seed, "budget_usd": a.budget_usd, "spent_usd": round(spent, 3), "walks_run": len(rows),
           "walks_skipped_for_budget": skipped, "divergences": [x for x in rows if x["differs"]], "all": rows}
    with open(os.path.join(HERE, "divergences.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{len(out['divergences'])} divergences in {len(rows)} walks; ${spent:.3f} spent; {len(skipped)} walks not run")


if __name__ == "__main__":
    main()
