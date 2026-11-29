"""One live A1 conversation in one language against the live app (LLM path): the gate's part (c).

Sends each worker line exactly once in one session (never resends), prints the transcript, and
writes it to eval/results/live_<lang>_e2e.txt. Pass = outstanding == 700 AND at least 5 of 7
agent lines are mostly (>60% of letters) in the language's own script.

    python3 scripts/live_e2e.py gu|mr [base_url]
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

LIVE = "https://pagarsaathi.up.railway.app"
SCRIPTS = {"gu": ("Gujarati", "઀", "૿"), "mr": ("Devanagari", "ऀ", "ॿ")}
LINES = {
    "gu": ["મારા પગાર પૂરા મળ્યા નથી.", "લગભગ પાંચ-છ મહિના, અઠવાડિયે પાંચ દિવસ કામ કર્યું.", "રોજ 700",
           "એડવાન્સ નહીં", "90,300 મળ્યા", "હા"],
    "mr": ["मला पूर्ण पैसे मिळाले नाहीत.", "साधारण पाच-सहा महिने, आठवड्यात पाच दिवस काम केलं.", "रोज 700",
           "अ‍ॅडव्हान्स नाही", "90,300 मिळाले", "हो"],
}


def share(text, lo, hi):
    letters = [ch for ch in text if ch.isalpha()]
    return sum(lo <= ch <= hi for ch in letters) / len(letters) if letters else 0.0


def post(base, body):
    req = urllib.request.Request(f"{base}/turn", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read()), time.time() - t


def main():
    lang = sys.argv[1]
    base = (sys.argv[2] if len(sys.argv) > 2 else LIVE).rstrip("/")
    name, lo, hi = SCRIPTS[lang]
    out = [f"# Live {lang} A1, LLM path, {base}, one session, no resends"]
    r, _ = post(base, {"language": lang})
    sid, shares = r["session_id"], [share(r["agent_text"], lo, hi)]
    out.append(f"Agent [{r.get('policy_source')}] {name}={shares[0]:.2f}: {r['agent_text']}")
    for line in LINES[lang]:
        r, dt = post(base, {"session_id": sid, "text": line})
        shares.append(share(r["agent_text"], lo, hi))
        out += ["", f"Worker: {line}", f"Agent  ({dt:.1f}s, state={r['state']}, lang={r.get('language')}, "
                f"source={r.get('policy_source')}, {name}={shares[-1]:.2f}): {r['agent_text']}"]
    case = r.get("case_data") or {}
    good = sum(s > 0.6 for s in shares)
    ok = case.get("outstanding") == 700 and good >= 5
    out += ["", f"outstanding: {case.get('outstanding')} | days: {case.get('days')} | state: {r['state']}",
            f"agent lines in {name} (>60% of letters): {good} of {len(shares)}", f"RESULT: {'PASS' if ok else 'FAIL'}"]
    text = "\n".join(out) + "\n"
    print(text)
    Path(__file__).resolve().parent.parent.joinpath("eval", "results", f"live_{lang}_e2e.txt").write_text(
        text, encoding="utf-8")


if __name__ == "__main__":
    main()
