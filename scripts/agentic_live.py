"""Run against a deployed PagarSaathi (default: the live site).

    python3 scripts/agentic_live.py --scripted        # the on-camera ₹5,498 case, ?mode=scripted: rules only, no LLM
    python3 scripts/agentic_live.py                   # the ten external cases, one turn each, through the real model

The second form spends LLM credit (about ten short calls, plus the agent for the three wage lines)."""
import argparse
import json

import httpx

TEN = ["I want medical leave for 5 days", "I need an emergency fund of ₹2,000", "I want to contact the NGO",
       "I want to contact the government", "The manager is not giving me leave even though I am sick",
       "My dealer is cutting ₹500 from my wages", "The contractor is arguing about money and won't pay", "2+2",
       "Who built you", "Maine 6 din kaam kiya, 700 roz, advance nahi, 3,500 mila"]
J2 = ["This week I worked 6 days.", "They pay me ₹5,000 a week.", "I also did 7 hours of overtime at ₹500 per hour.",
      "I took ₹3,000 advance. I got nothing else.", "Yes."]


def turn(c, base, body):
    r = c.post(f"{base}/turn", json=body, timeout=60)
    r.raise_for_status()
    return r.json()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://pagarsaathi.up.railway.app")
    ap.add_argument("--scripted", action="store_true")
    a = ap.parse_args()
    with httpx.Client() as c:
        if a.scripted:
            sid = turn(c, a.base, {"language": "en-mix", "mode": "scripted"})["session_id"]
            for line in J2:
                r = turn(c, a.base, {"session_id": sid, "text": line, "mode": "scripted"})
                print(f"WORKER: {line}\nAGENT [{r['text_source']}]: {r['agent_text']}")
            print("OUTSTANDING:", (r.get("case_data") or {}).get("outstanding"))
            return
        for i, line in enumerate(TEN, 1):
            lang = "hi" if line.startswith("Maine") else "en-mix"
            sid = turn(c, a.base, {"language": lang})["session_id"]
            r = turn(c, a.base, {"session_id": sid, "text": line})
            cites = [x["section"] for x in r.get("citations") or [] if x.get("cited")]
            print(json.dumps({"case": i, "worker": line, "source": r["text_source"], "action": r.get("action"),
                              "state": r["state"], "cited": cites, "agent": r["agent_text"],
                              "contacts": bool(r.get("ladder")), "notes": r.get("context_notes")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
