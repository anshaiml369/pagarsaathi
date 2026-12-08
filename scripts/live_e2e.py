"""One live conversation against the live app (LLM path). Used for the gate's part (c) and for the
language-mirroring checks.

Sends each worker line exactly once in one session (never resends), prints the transcript, and
writes it to eval/results/live_<case>_e2e.txt. Pass = outstanding as expected AND at least 5 of 7
agent lines are mostly (>60% of letters) in the expected script.

    python3 scripts/live_e2e.py gu|mr|en|mirror-en|mirror-hinglish|mirror-hindi|mirror-mr|mirror-gu [base_url]

gu, mr and en start the session in that language (the picker). The mirror-* cases start with no
language at all: the app has to follow the worker's own words.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

LIVE = "https://pagarsaathi.up.railway.app"
LATIN, DEVA, GUJ = ("a", "z"), ("ऀ", "ॿ"), ("઀", "૿")
CASES = {
    "gu": {"language": "gu", "range": GUJ, "outstanding": 700,
           "lines": ["મારા પગાર પૂરા મળ્યા નથી.", "લગભગ પાંચ-છ મહિના, અઠવાડિયે પાંચ દિવસ કામ કર્યું.", "ખબર નથી",
                     "ખબર નથી", "રોજ 700",
                     "એડવાન્સ નહીં", "90,300 મળ્યા", "હા"]},
    "mr": {"language": "mr", "range": DEVA, "outstanding": 700,
           "lines": ["मला पूर्ण पैसे मिळाले नाहीत.", "साधारण पाच-सहा महिने, आठवड्यात पाच दिवस काम केलं.", "माहीत नाही",
                     "माहीत नाही", "रोज 700",
                     "अ‍ॅडव्हान्स नाही", "90,300 मिळाले", "हो"]},
    "en": {"language": "en-mix", "range": LATIN, "outstanding": 700,
           "lines": ["I worked 5-6 months, 5 days a week.", "I don't know the dates.", "I don't know.",
                     "700 per day.", "No advance.", "90,300 received.", "Yes."]},
    "mirror-en": {"range": LATIN, "outstanding": 1200,
                  "lines": ["My contractor did not pay me fully.", "I worked 6 days.", "700 per day.", "No advance.",
                            "3000 received.", "Yes."]},
    "mirror-hinglish": {"range": LATIN, "outstanding": 1200,
                        "lines": ["mere paise poore nahi mile", "maine 6 din kaam kiya", "700 roz",
                                  "advance nahi mila", "3000 mile", "haan"]},
    "mirror-hindi": {"range": DEVA, "outstanding": 1200,
                     "lines": ["मेरे पैसे पूरे नहीं मिले।", "मैंने 6 दिन काम किया।", "रोज 700", "एडवांस नहीं मिला",
                               "3000 मिले", "हाँ"]},
    "mirror-mr": {"range": DEVA, "outstanding": 1200,
                  "lines": ["मला पूर्ण पैसे मिळाले नाहीत.", "मी सहा दिवस काम केलं.", "रोज 700", "ॲडव्हान्स नाही",
                            "3000 मिळाले", "हो"]},
    "mirror-gu": {"range": GUJ, "outstanding": 1200,
                  "lines": ["મારા પગાર પૂરા મળ્યા નથી.", "મેં છ દિવસ કામ કર્યું.", "રોજ 700", "એડવાન્સ નહીં",
                            "3000 મળ્યા", "હા"]},
}
NAMES = {LATIN: "Latin", DEVA: "Devanagari", GUJ: "Gujarati"}


def share(text, lo, hi):
    letters = [ch for ch in text.lower() if ch.isalpha()]
    return sum(lo <= ch <= hi for ch in letters) / len(letters) if letters else 0.0


def post(base, body):
    req = urllib.request.Request(f"{base}/turn", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read()), time.time() - t


def main():
    name = sys.argv[1]
    base = (sys.argv[2] if len(sys.argv) > 2 else LIVE).rstrip("/")
    case = CASES[name]
    lo, hi = case["range"]
    script = NAMES[case["range"]]
    start = {"language": case["language"]} if case.get("language") else {}
    out = [f"# Live {name}, LLM path, {base}, one session, no resends, start {json.dumps(start)}"]
    r, _ = post(base, start)
    sid, shares, retries = r["session_id"], [share(r["agent_text"], lo, hi)], 0
    out.append(f"Agent [{r.get('policy_source')}] {script}={shares[0]:.2f}: {r['agent_text']}")
    for line in case["lines"]:
        r, dt = post(base, {"session_id": sid, "text": line})
        shares.append(share(r["agent_text"], lo, hi))
        out += ["", f"Worker: {line}", f"Agent  ({dt:.1f}s, state={r['state']}, lang={r.get('language')}, "
                f"source={r.get('policy_source')}, {script}={shares[-1]:.2f}): {r['agent_text']}"]
    data = r.get("case_data") or {}
    good = sum(s > 0.6 for s in shares)
    ok = data.get("outstanding") == case["outstanding"] and good >= 5
    out += ["", f"outstanding: {data.get('outstanding')} (expected {case['outstanding']}) | days: {data.get('days')} | "
                f"state: {r['state']}",
            f"agent lines in {script} (>60% of letters): {good} of {len(shares)}", f"RESULT: {'PASS' if ok else 'FAIL'}"]
    text = "\n".join(out) + "\n"
    print(text)
    Path(__file__).resolve().parent.parent.joinpath("eval", "results", f"live_{name}_e2e.txt").write_text(
        text, encoding="utf-8")


if __name__ == "__main__":
    main()
