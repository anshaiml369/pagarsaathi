"""Live agent runs against the real model (no mocks), through the app's /turn endpoint in-process.
Sarvam is NOT called (agent_audio is stubbed), so no voice credits are used.

    python3 scripts/live_agent.py compound|a1|open

Writes eval/results/live_agent_<case>.txt: every turn with the agent's tools, the reply, the facts,
the voice plan, and the final case. Each line is sent once; nothing is retried.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

CASES = {
    "compound": [
        "इस हफ्ते मैंने चार दिन काम किया। और 2 दिन का overtime किया।",
        "over time के लिए ₹500 हर घंटे",
        "Overtime में मैंने कुल 7 घंटे काम किए।",
        "हाँ, मैंने बीच में कुछ 3,000 रुपये लिए थे उनसे।",
        "ये पैसे मेरी मजदूरी से काटे गए।",
        "कहा ना, ₹3,000 मिले।",
        "₹500 प्रति घंटे के हिसाब से मैंने 2 दिन overtime किया था... हफ्ते का कुछ ₹5,000 वो लोग मुझे देते हैं।",
        "हाँ, सही है",
    ],
    "a1": ["kuch 5-6 mahine, har hafte paanch din, roz 700, advance nahi, 90,300 mila", "haan"],
    "open": [
        "6 din kaam kiya",
        "waise 2 + 2 kitna hota hai?",
        "roz 700",
        "nahi galti ho gayi, 700 toh overtime ka ek ghante ka tha, roz ke 600 the",
        "mere bhai ko 800 roz milta hai, uska alag hai",
        "overtime 3 ghante kiya tha",
        "advance ka matlab kya hota hai?",
        "advance nahi liya",
        "I received 2000 rupees",
        "yes",
    ],
}


def main(case):
    import agent_llm
    import app as A
    A.agent_audio = lambda *a: (None, None)                 # no Sarvam calls
    os.environ["PAGARSAATHI_AGENT"] = "on"
    if not agent_llm.enabled():
        sys.exit("no LLM key configured")
    cl = A.app.test_client()
    out, t0 = [], time.time()
    r = cl.post("/turn", json={}).get_json()
    sid = r["session_id"]
    out.append(f"AGENT: {r['agent_text']}")
    for line in CASES[case]:
        started = time.time()
        A.SESSIONS[sid].pop("agent_error", None)
        r = cl.post("/turn", json={"session_id": sid, "text": line}).get_json()
        took = time.time() - started
        s = A.SESSIONS[sid]
        tools = s["turns"][-1].get("agent_tools") if s["turns"] else None
        out += [f"WORKER: {line}",
                f"AGENT [{r['text_source']}, {r['state']}, {took:.1f}s, voice={r['voice']['plan']}]: {r['agent_text']}",
                f"  tools: {json.dumps(tools, ensure_ascii=False)}",
                f"  decision: {s['turns'][-1].get('decision') if s['turns'] else None}",
                f"  facts: {r['facts']} extras: {r['extras']}"
                + (f"  guarded: {s['turns'][-1].get('guarded')}" if s["turns"] and s["turns"][-1].get("guarded") else "")
                + (f"  llm_error: {r['llm_error']}" if r.get("llm_error") else "")
                + (f"  agent_error: {s.get('agent_error')}" if s.get("agent_error") else "")]
    s = A.SESSIONS[sid]
    case_data = s.get("case")
    out += ["", f"CASE: {json.dumps({k: case_data[k] for k in ('days', 'rate', 'advance', 'payments', 'expected', 'outstanding') if k in case_data} | ({'overtime': case_data.get('overtime')} if case_data.get('overtime') else {}), ensure_ascii=False) if case_data else None}",
            f"MEMORY: {json.dumps([{k: e.get(k) for k in ('id', 'entity', 'kind', 'value', 'status', 'quote')} for e in s.get('ledger', [])], ensure_ascii=False)}",
            f"UNCLASSIFIED: {s.get('memory', {}).get('unclassified')}",
            f"USAGE: {s.get('agent_usage')}  total {time.time() - t0:.1f}s"]
    path = os.path.join(ROOT, "eval", "results", f"live_agent_{case}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "compound")
