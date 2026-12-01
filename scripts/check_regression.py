"""The no-regression gate (Round 3, spec §4). Exits 1 if any category's pass rate is below its baseline.

    python3 test_runner_100.py --path rules --out evaluation/v1_rules.json
    python3 eval_runner.py --path rules
    python3 scripts/check_regression.py            # exit 0: nothing went down

Checks: the 100-case set on the rules path (overall >= 80%, and each category A–O >= its Round 2 rate), the synthetic
corpus on the rules path (overall, per side class, per wage shape >= the first Round 3 run), and, when a live
sample is in evaluation/pass_rates.json, the live LLM overall >= the Round 2 sample (66.7%).
"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(ROOT, "evaluation")


def main():
    base = json.load(open(os.path.join(EVAL, "baseline.json"), encoding="utf-8"))
    drops = []

    def check(name, now, floor):
        if now + 1e-9 < floor:
            drops.append(f"{name}: {now:.1f}% < {floor:.1f}%")

    v1_path = os.path.join(EVAL, "v1_rules.json")
    if os.path.exists(v1_path):
        rs = json.load(open(v1_path, encoding="utf-8"))["rules"]
        check("100-case rules overall", 100 * sum(r["passed"] for r in rs) / len(rs), base["round2"]["rules_overall"])
        by = defaultdict(list)
        for r in rs:
            by[r["id"][0]].append(r["passed"])
        for cat, floor in base["round2"]["rules_by_category"].items():
            if by.get(cat):
                check(f"100-case rules {cat}", 100 * sum(by[cat]) / len(by[cat]), floor)
    else:
        drops.append("evaluation/v1_rules.json missing: run test_runner_100.py --path rules --out evaluation/v1_rules.json")

    rates = json.load(open(os.path.join(EVAL, "pass_rates.json"), encoding="utf-8"))
    v2 = base["corpus_v2_rules"]
    if "rules" in rates:
        r = rates["rules"]
        check("corpus rules overall", r["rate"], v2["overall"])
        for k, floor in v2["by_side_class"].items():
            if k in r["by_side_class"]:
                check(f"corpus rules side class {k}", r["by_side_class"][k]["rate"], floor)
        for k, floor in v2["by_wage_shape"].items():
            if k in r["by_wage_shape"]:
                check(f"corpus rules wage shape {k}", r["by_wage_shape"][k]["rate"], floor)
    if "live" in rates:
        check("live LLM sample overall", rates["live"]["rate"], base["round2"]["llm_overall"])

    if drops:
        print("REGRESSION:\n  " + "\n  ".join(drops))
        return 1
    print("no regression: every category at or above its baseline")
    return 0


if __name__ == "__main__":
    sys.exit(main())
