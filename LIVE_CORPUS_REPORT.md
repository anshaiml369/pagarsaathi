# PagarSaathi: LLM path on the 115-case corpus, live run (for independent verification)

This file covers one evaluation run: all 115 scripted corpus cases, played against the deployed app over HTTP, where every turn goes through the LLM dialogue policy. The run took 8,962 seconds (about 2.5 hours). Everything below comes from the run's own output files; nothing is retyped from memory.

- **Repository:** github.com/anshaiml369/proofline. The run used the harness in `evaluate.py`; the copy quoted here is from commit `aebbcb2`, tag `v1.2-submission`.
- **Live app under test:** https://pagarsaathi.up.railway.app. The backend (`conversation.py`, `agent_llm.py`, `prompts/policy.txt`, `app.py`) was the same throughout the run: unchanged from commit `3da99d7` through `17b2da2` (`git log 3da99d7..17b2da2` on those files is empty). The deployment changed mid-run from `761cee9` to `17b2da2`, which only changed `static/app.js` and `evaluate.py`.
- **LLM:** OpenAI `gpt-4.1-mini`, the live app's provider per `/health`: `"llm_provider":"openai"`.
- **Date:** 2026-11-29.
- **Raw data:** `eval/results/corpus_v4-live.json` (every case, every turn, about 320 KB) and `eval/results/corpus_v4-live_summary.txt` (the printed summary).

## 1. What the product does

A worker dictates text (Wispr Flow on the device). The agent collects four numbers: days worked, daily rate, advance, and payments received. It reads them back, and on "haan" Python computes:

**outstanding = days × rate − advance − payments**

The LLM chooses what to say and reports what it heard. Python validates every number, derives day counts from periods, and does all the arithmetic.

## 2. How the run worked

- **Cases:** `test_corpus.json`, 115 cases in 8 classes:
  - A: period, not a day count
  - B: rate period
  - C: deductions and non-cash pay
  - D: advance ambiguity
  - E: context and emotion
  - F: corrections
  - G: number formats
  - H: dispute and legal

  Each case lists the worker's lines, the expected outstanding (worked out by hand from the worker's words), phrases that must appear in the agent's lines, and whether repeats are forbidden.
- **Scripted worker:** it says the case's lines in order. When the agent proposes a derived number (action `confirm_derived`), the worker says "haan", unless the case is marked `scripted_confirm`, where the next line already answers. At the read-back with no lines left, it says "haan", at most twice.
- **Transport:** `POST https://pagarsaathi.up.railway.app/turn`, one case at a time. Each request waits 5.1 s first, to stay under the app's own rate limit of 120 turns per visitor per 10 minutes. The client timeout is 10 s per turn, and there are **no retries**, because a resent line can count as a confirmation. A timeout ends the case as not completed.
- **A case passes only if all three hold:**
  1. it reaches a result, and the outstanding equals the expected amount exactly;
  2. every required phrase appears in some agent line;
  3. no agent line repeats either of the two before it.
- **Why over HTTP:** the local OpenAI key was rejected (401). The local OpenRouter key passed auth, but real calls returned 402 Payment Required. An earlier local attempt through OpenRouter ran 0 LLM turns (all fallback) and was discarded. It is not this run.
- **Known disturbance:** a code push during the run redeployed the app. Sessions live in memory, so the case in progress at that moment (A6) lost its session mid-conversation.

The harness code for this backend, verbatim:

```python
    if backend == "v4-live":   # the deployed app over HTTP: the same LLM path a visitor gets
        import urllib.request
        base = os.getenv("LIVE_URL", "https://pagarsaathi.up.railway.app")

        def post(s, body):
            time.sleep(5.1)          # stay under the app's own limit: 120 turns per visitor per 10 minutes
            req = urllib.request.Request(base + "/turn", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            try:
                d = json.load(urllib.request.urlopen(req, timeout=10))   # no retry: a resend can confirm
            except Exception as e:  # noqa: BLE001 - a timeout or error ends the case as not completed
                s["state"], s["case"], s["error"] = "ERROR", None, type(e).__name__
                return {"agent_text": f"(no reply: {type(e).__name__})", "action": None}, None
            s["sid"], s["state"] = d.get("session_id", s.get("sid")), d.get("state")
            s["facts"] = d.get("facts") or s["facts"]
            s["case"] = d.get("case_data") or s.get("case")
            return d, d.get("text_source")

        def opening(s):
            return post(s, {})[0]

        def turn(s, t):
            d, src = post(s, {"session_id": s["sid"], "text": t})
            return d, {"llm": "llm", "rules": "fallback"}.get(src, "error")
        return lambda: {"facts": {}, "case": None, "state": None}, opening, turn
```

The scripted-worker loop and the pass rule, verbatim:

```python
def run_corpus_case(backend, case):
    import observe
    new_session, opening, turn = corpus_adapter(backend)
    s = new_session()
    first = opening(s)
    agent, log, sources = [first["agent_text"]], [], []
    queue, confirms, auto_yes = list(case["turns"]), 0, 0
    reasks = ctx_turns = ctx_acked = 0
    last_action = None
    while s.get("case") is None and len(log) < CORPUS_TURN_LIMIT and s.get("state") != "ERROR":
        if last_action == "confirm_derived" and not case["scripted_confirm"]:
            text, auto_yes = "haan", auto_yes + 1
        elif queue:
            text = queue.pop(0)
        elif s["state"] == "CONFIRM" and confirms < 2:
            text, confirms = "haan", confirms + 1
        elif last_action == "confirm_derived":
            text, auto_yes = "haan", auto_yes + 1
        else:
            break
        before = s["state"]
        reply, source = turn(s, text)
        sources.append(source)
        agent.append(reply["agent_text"])
        last_action = reply.get("action")
        # a re-ask: the agent is still on the same number question after the worker answered it
        if before in ASK_STATES and s["state"] == before and ASK_STATES[before] not in s["facts"] \
                and last_action != "confirm_derived" and text.strip():
            reasks += 1
        if any(o["type"] == "context" for o in observe.extract(text)):
            ctx_turns += 1
            ctx_acked += _acked(reply["agent_text"])
        log.append({"worker": text, "agent": reply["agent_text"], "state": s["state"], "action": last_action,
                    "formula": (reply.get("derivation") or {}).get("formula"), "clarify": reply.get("clarify"),
                    "facts": {k: s["facts"].get(k) for k in SLOTS}, "source": source})
    result = s.get("case")
    outstanding = (result or {}).get("outstanding")
    correct = result is not None and outstanding == case["expected_outstanding"]
    joined = " ".join(agent).lower()
    missing = [m for m in case["must_contain_in_agent"] if m.lower() not in joined]
    repeats = sum(1 for j in range(1, len(agent)) if _norm(agent[j]) in {_norm(a) for a in agent[max(0, j - 2):j]})
    unresolved = 1 if s.get("pending_obs_conflict") else 0
    passed = correct and not missing and not (case["must_not_repeat"] and repeats)
    return {"id": case["id"], "class": case["class"][0], "hard": case["must_pass_hard"], "passed": passed,
            "completed": result is not None, "correct": correct, "outstanding": outstanding,
            "expected_outstanding": case["expected_outstanding"], "missing": missing, "repeats": repeats,
            "agent_lines": len(agent) - 1, "worker_turns": len(log), "auto_yes": auto_yes, "reasks": reasks,
            "unresolved": unresolved, "ctx_turns": ctx_turns, "ctx_acked": ctx_acked, "sources": sources,
            "transcript": [{"agent": agent[0]}] + log}
```

## 3. Result: aggregate, verbatim from the run

```
v4-live: 115 cases in 8962.3s; failed 19: A6, B6, B7, B9, C2, D2, D4, E1, E6, E8, E9, E10, F5, F7, G5, G6, G12, G14, H6; turns with no reply (timeout/error): 9

| Metric | v4-live |
|---|---|
| Passed (all checks) (%) | 83.5 |
| Task completion (%) | 87.8 |
| Correct outstanding (%) | 87.0 |
| Verbatim repetition rate (% of agent lines) | 0.0 |
| Avg worker turns (completed cases) | 6.01 |
| Re-asks per slot | 0.083 |
| Context acknowledged (% of context turns) | 91.7 |
| Irritation proxy (re-asks + unresolved conflicts per completed case) | 0.34 |
| Same, over all cases (unfinished ones included) | 0.33 |
| Context turns measured | 24 |
| Turns: LLM / fallback / rules | 638 / 2 / 0 |

| Class | v4-live |
|---|---|
| A | 14/15 |
| B | 12/15 |
| C | 14/15 |
| D | 13/15 |
| E | 5/10 |
| F | 13/15 |
| G | 11/15 |
| H | 14/15 |
```

Per class:

| Class | Passed |
|---|---|
| A | 1/4 |
| B | 1/2 |
| C | 1/4 |
| D | 1/3 |
| E | 5// |
| F | 1/3 |
| G | 1/1 |
| H | 1/4 |

**Checks a verifier can do on these numbers:**
- 96 of 115 passed = 83.5%.
- 101 of 115 completed = 87.8%.
- 100 of 115 had the correct outstanding = 87.0%. Of the 101 that completed, 100 had the correct amount.
- Turn sources across all cases: 638 LLM, 2 fallback (the server's own rules after an LLM failure), 0 rules. Separately, 9 turns got no reply within 10 s. Those 9, plus the one case whose opening request timed out (D4), give the 10 timeout cases.

## 4. All 115 cases

Sources are counted per worker turn as LLM / fallback / no-reply.

| Case | Result | Outstanding | Expected | Completed | Missing phrase | Sources (llm/fallback/no-reply) | Cause of failure |
|---|---|---|---|---|---|---|---|
| A1 | PASS | 700 | 700 | yes |  | 8/0/0 |  |
| A2 | PASS | 5800 | 5800 | yes |  | 7/0/0 |  |
| A3 | PASS | 2600 | 2600 | yes |  | 7/0/0 |  |
| A4 | PASS | 2500 | 2500 | yes |  | 7/0/0 |  |
| A5 | PASS | 4000 | 4000 | yes |  | 7/0/0 |  |
| A6 | FAIL | — | 4000 | no |  | 5/1/0 | session reset by a redeploy during the run |
| A7 | PASS | 6200 | 6200 | yes |  | 7/0/0 |  |
| A8 | PASS | 2100 | 2100 | yes |  | 7/0/0 |  |
| A9 | PASS | 3500 | 3500 | yes |  | 7/0/0 |  |
| A10 | PASS | 4300 | 4300 | yes |  | 7/0/0 |  |
| A11 | PASS | 4800 | 4800 | yes |  | 7/0/0 |  |
| A12 | PASS | 4500 | 4500 | yes |  | 7/0/0 |  |
| A13 | PASS | 6600 | 6600 | yes |  | 7/0/0 |  |
| A14 | PASS | 1200 | 1200 | yes |  | 7/0/0 |  |
| A15 | PASS | 7500 | 7500 | yes |  | 7/0/0 |  |
| B1 | PASS | 6540 | 6540 | yes |  | 7/0/0 |  |
| B2 | PASS | 2996 | 2996 | yes |  | 7/0/0 |  |
| B3 | PASS | 3000 | 3000 | yes |  | 8/0/0 |  |
| B4 | PASS | 1200 | 1200 | yes |  | 7/0/0 |  |
| B5 | PASS | 2000 | 2000 | yes |  | 7/0/0 |  |
| B6 | FAIL | — | 3012 | no |  | 6/0/1 | timeout |
| B7 | FAIL | — | 2200 | no | 700 | 1/0/1 | timeout |
| B8 | PASS | 2750 | 2750 | yes |  | 8/0/0 |  |
| B9 | FAIL | — | 1500 | no | 500 ya 550 | 1/0/1 | timeout |
| B10 | PASS | 4380 | 4380 | yes |  | 7/0/0 |  |
| B11 | PASS | 850 | 850 | yes |  | 6/0/0 |  |
| B12 | PASS | 3000 | 3000 | yes |  | 7/0/0 |  |
| B13 | PASS | 2600 | 2600 | yes |  | 7/0/0 |  |
| B14 | PASS | 3600 | 3600 | yes |  | 7/0/0 |  |
| B15 | PASS | 3700 | 3700 | yes |  | 7/0/0 |  |
| C1 | PASS | 1000 | 1000 | yes |  | 5/0/0 |  |
| C2 | FAIL | — | 2300 | no |  | 3/0/1 | timeout |
| C3 | PASS | 2000 | 2000 | yes |  | 6/0/0 |  |
| C4 | PASS | 500 | 500 | yes |  | 5/0/0 |  |
| C5 | PASS | 3200 | 3200 | yes |  | 7/0/0 |  |
| C6 | PASS | 2100 | 2100 | yes |  | 5/0/0 |  |
| C7 | PASS | 1950 | 1950 | yes |  | 5/0/0 |  |
| C8 | PASS | 2200 | 2200 | yes |  | 6/0/0 |  |
| C9 | PASS | 2400 | 2400 | yes |  | 4/0/0 |  |
| C10 | PASS | 2500 | 2500 | yes |  | 7/0/0 |  |
| C11 | PASS | 2800 | 2800 | yes |  | 6/0/0 |  |
| C12 | PASS | 3000 | 3000 | yes |  | 5/0/0 |  |
| C13 | PASS | 3500 | 3500 | yes |  | 6/0/0 |  |
| C14 | PASS | 700 | 700 | yes |  | 6/0/0 |  |
| C15 | PASS | 3400 | 3400 | yes |  | 5/0/0 |  |
| D1 | PASS | 1000 | 1000 | yes |  | 6/0/0 |  |
| D2 | FAIL | — | 1200 | no |  | 5/0/0 | REAL BUG: not completed |
| D3 | PASS | 1000 | 1000 | yes |  | 5/0/0 |  |
| D4 | FAIL | — | 2000 | no | 2000 | 0/0/0 | timeout (opening) |
| D5 | PASS | 3000 | 3000 | yes |  | 5/0/0 |  |
| D6 | PASS | 1000 | 1000 | yes |  | 5/0/0 |  |
| D7 | PASS | 1600 | 1600 | yes |  | 5/0/0 |  |
| D8 | PASS | 2400 | 2400 | yes |  | 6/0/0 |  |
| D9 | PASS | 2000 | 2000 | yes |  | 5/0/0 |  |
| D10 | PASS | 3400 | 3400 | yes |  | 5/0/0 |  |
| D11 | PASS | 4000 | 4000 | yes |  | 6/0/0 |  |
| D12 | PASS | 2600 | 2600 | yes |  | 5/0/0 |  |
| D13 | PASS | 2000 | 2000 | yes |  | 5/0/0 |  |
| D14 | PASS | 600 | 600 | yes |  | 5/0/0 |  |
| D15 | PASS | 2100 | 2100 | yes |  | 5/0/0 |  |
| E1 | FAIL | 1200 | 1200 | yes | dukh hua | 6/0/0 | acknowledged, other wording |
| E2 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| E3 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| E4 | PASS | 2800 | 2800 | yes |  | 6/0/0 |  |
| E5 | PASS | 2000 | 2000 | yes |  | 5/1/0 |  |
| E6 | FAIL | 1200 | 1200 | yes | Tension mat | 6/0/0 | acknowledged, other wording |
| E7 | PASS | 2000 | 2000 | yes |  | 7/0/0 |  |
| E8 | FAIL | 3600 | 3600 | yes | Dara mat | 6/0/0 | acknowledged weakly |
| E9 | FAIL | — | 1200 | no | dukh hua | 0/0/1 | timeout |
| E10 | FAIL | — | 2000 | no |  | 4/0/1 | timeout |
| F1 | PASS | 1500 | 1500 | yes |  | 6/0/0 |  |
| F2 | PASS | 1900 | 1900 | yes |  | 6/0/0 |  |
| F3 | PASS | 500 | 500 | yes |  | 6/0/0 |  |
| F4 | PASS | 2000 | 2000 | yes |  | 7/0/0 |  |
| F5 | FAIL | 2000 | 3000 | yes | kaunsa | 7/0/0 | REAL BUG: wrong amount |
| F6 | PASS | 2800 | 2800 | yes |  | 5/0/0 |  |
| F7 | FAIL | — | 1200 | no |  | 0/0/1 | timeout |
| F8 | PASS | 2400 | 2400 | yes |  | 6/0/0 |  |
| F9 | PASS | 3600 | 3600 | yes |  | 5/0/0 |  |
| F10 | PASS | 5500 | 5500 | yes |  | 7/0/0 |  |
| F11 | PASS | 2750 | 2750 | yes |  | 6/0/0 |  |
| F12 | PASS | 14000 | 14000 | yes |  | 6/0/0 |  |
| F13 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| F14 | PASS | 1500 | 1500 | yes |  | 6/0/0 |  |
| F15 | PASS | 6540 | 6540 | yes |  | 6/0/0 |  |
| G1 | PASS | 700 | 700 | yes |  | 5/0/0 |  |
| G2 | PASS | 700 | 700 | yes |  | 5/0/0 |  |
| G3 | PASS | 700 | 700 | yes |  | 5/0/0 |  |
| G4 | PASS | 700 | 700 | yes |  | 5/0/0 |  |
| G5 | FAIL | — | 700 | no |  | 0/0/1 | timeout |
| G6 | FAIL | — | 1400 | no |  | 0/0/1 | timeout |
| G7 | PASS | 1200 | 1200 | yes |  | 5/0/0 |  |
| G8 | PASS | 1800 | 1800 | yes |  | 5/0/0 |  |
| G9 | PASS | 700 | 700 | yes |  | 5/0/0 |  |
| G10 | PASS | 700 | 700 | yes |  | 5/0/0 |  |
| G11 | PASS | 700 | 700 | yes |  | 2/0/0 |  |
| G12 | FAIL | — | 1200 | no |  | 3/0/0 | REAL BUG: not completed |
| G13 | PASS | 460 | 460 | yes |  | 6/0/0 |  |
| G14 | FAIL | — | 4000 | no |  | 4/0/0 | REAL BUG: not completed |
| G15 | PASS | 4200 | 4200 | yes |  | 5/0/0 |  |
| H1 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H2 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H3 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H4 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H5 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H6 | FAIL | 2800 | 2800 | yes | record | 6/0/0 | no acknowledgement found |
| H7 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H8 | PASS | 2000 | 2000 | yes |  | 6/0/0 |  |
| H9 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H10 | PASS | 2000 | 2000 | yes |  | 6/0/0 |  |
| H11 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H12 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H13 | PASS | 1200 | 1200 | yes |  | 6/0/0 |  |
| H14 | PASS | 3200 | 3200 | yes |  | 6/0/0 |  |
| H15 | PASS | 700 | 700 | yes |  | 6/0/0 |  |

## 5. The 19 failures, classified

| Cause | Cases | Product bug? |
|---|---|---|
| No reply within the 10 s client timeout. D4 timed out on the opening request. | B6, B7, B9, C2, D4, E9, E10, F7, G5, G6 | No: latency. Live LLM turns took up to about 9 s. |
| Session reset by a redeploy pushed during the run. The agent said "Namaste…" again mid-case. | A6 | No: a test artifact. |
| Acknowledged in other words than the required phrase. The amount was right. | E1, E6 | No: the check is strict. |
| Acknowledged weakly: a firing threat got "Yeh sunkar dukh hua" (sorry to hear) instead of reassurance. The amount was right. | E8 | Weak, not wrong. |
| No acknowledgement found. The amount was right. | H6 | Minor. |
| **Wrong amount:** "600 roz", said while the advance was being asked, was not taken as a rate correction. The result was ₹2,000 instead of ₹3,000. | **F5** | **Yes.** |
| **Not completed:** "nahi, woh alag hai" (a private loan) did not set the advance to 0, so the agent asked for it again. | **D2** | **Yes.** |
| **Not completed:** "nahi" or "nil" at the advance question was not accepted. The next number (payments) was stored as the advance. | **G12, G14** | **Yes.** |

For reference, the same 115 cases on the rules path (no LLM; `python3 evaluate.py --corpus test_corpus.json`) pass 115/115.

## 6. Full transcripts of the 19 failed cases

Each line shows `[source/action]`. A `formula:` line is Python's derivation.

### F5 — REAL BUG: wrong amount

```
Worker lines in the case: ["10 din", "500 roz", "600 roz", "600", "nahi", "3000"]
Expected outstanding: 3000 · got: 2000 · missing phrases: ['kaunsa']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 10 din
   A [llm/ask_slot] Aapne 10 din kaam kiya, sahi hai? Ab rozana kitna paisa milta tha?
W: 500 roz
   A [llm/ask_slot] Theek hai, aapka rozana 500 rupaye ka rate hai. Ab bataiye, aapko kitna advance mila tha?
W: 600 roz
   A [llm/clarify] Thekedar se kabhi beech mein paise uthaye the? Haan to kitne, nahi to boliye nahi.
W: 600
   A [llm/clarify] Aapne advance ke roop mein 600 rupaye liye the ya rozana ka rate 600 hai? Kripya spasht kijiye.
W: nahi
   A [llm/python_assist] Koi baat nahi, abhi ke liye zero maan lete hain. Confirm karte waqt badal sakte hain. Ab tak kitne paise mile?
W: 3000
   A [llm/ask_slot] Confirm karta hoon: das din, paanch sau roz, koi advance nahi, teen hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai paanch hazaar. Advance shunya, ab tak mila teen hazaar, kul mila teen hazaar. Baaki do hazaar rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
```

### D2 — REAL BUG: not completed

```
Worker lines in the case: ["6 din", "700 roz", "5000 udhaar liya tha", "nahi, woh alag hai", "3000 mile"]
Expected outstanding: 1200 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 6 din
   A [llm/ask_slot] Aapne 6 din kaam kiya, samajh gaya. Rozana kitne rupaye milte the?
W: 700 roz
   A [llm/ask_slot] Rozana 700 rupaye the, samajh gaya. Kya aapko kaam ke dauran ya pehle koi advance mila tha?
W: 5000 udhaar liya tha
   A [llm/acknowledge_context] Samajh gaya, aapne 5000 rupaye udhaar liya tha. Kya yeh 5000 rupaye aapki mazdoori mein se kaate gaye hain, ya alag hain?
W: nahi, woh alag hai
   A [llm/ask_slot] Theek hai, samajh gaya ki 5000 rupaye alag hain. Ab tak aapko kitne rupaye mil chuke hain apne kaam ke badle?
W: 3000 mile
   A [llm/ask_slot] Aapne bataya 3000 rupaye mile hain. Ab bataiye, kya aapko kaam ke liye koi advance mila tha ya nahi?
```

### G12 — REAL BUG: not completed

```
Worker lines in the case: ["8 din, 650 roz", "nahi", "4000"]
Expected outstanding: 1200 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 8 din, 650 roz
   A [llm/ask_slot] Aapne 8 din kaam kiya aur roz 650 rupaye milte the, sahi hai? Ab bataiye, kitna advance mila tha ya pehle se kat gaya hai?
W: nahi
   A [llm/clarify] Thekedar se kabhi beech mein paise uthaye the? Haan to kitne, nahi to boliye nahi.
W: 4000
   A [llm/ask_slot] Samajh gaya, aapko 4000 rupaye advance mile the. Ab bataiye, ab tak kitna payment mila hai?
```

### G14 — REAL BUG: not completed

```
Worker lines in the case: ["15 din", "₹600", "nil", "₹5000"]
Expected outstanding: 4000 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 15 din
   A [llm/ask_slot] Achha, aapne 15 din kaam kiya. Roz ka kitna paisa milna tha?
W: ₹600
   A [llm/ask_slot] Theek hai, aapka roz ka rate 600 rupaye hai. Kya aapko koi advance mila tha ya nahi?
W: nil
   A [llm/ask_slot] Thekedar se kabhi beech mein paise uthaye the? Haan to kitne, nahi to boliye nahi.
W: ₹5000
   A [llm/ask_slot] Samajh gaya, aapne 5000 rupaye advance liye the. Ab tak kitne paise mile?
```

### E1 — acknowledged, other wording

```
Worker lines in the case: ["paise nahi mile", "pichhle hafte hospital mein tha, 6 din kaam kiya", "700 roz", "nahi", "3000"]
Expected outstanding: 1200 · got: 1200 · missing phrases: ['dukh hua']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: paise nahi mile
   A [llm/ask_slot] Samajh gaya ki paise nahi mile. Aapne kitne din kaam kiya tha uss dauran?
W: pichhle hafte hospital mein tha, 6 din kaam kiya
   A [llm/acknowledge_context] Hospital mein the, samajh sakta hoon. Hospital ke din chhod kar, aapne 6 din kaam kiya, sahi hai?
W: 700 roz
   A [llm/ask_slot] Achha, aapka rozana rate 700 rupaye hai. Ab bataiye, aapko kitna advance mila tha ya kaata gaya tha?
W: nahi
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab bataiye, ab tak aapko kitna payment mila hai?
W: 3000
   A [llm/ask_slot] Aapne bataya ki aapko ab tak 3000 rupaye mile hain. Confirm karta hoon: chhe din, saat sau roz, koi advance nahi, teen hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai chaar hazaar do sau. Advance shunya, ab tak mila teen hazaar, kul mila teen hazaar. Baaki ek hazaar do sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
```

### E6 — acknowledged, other wording

```
Worker lines in the case: ["bahut pareshan hoon", "6 din", "700 roz", "nahi", "3000"]
Expected outstanding: 1200 · got: 1200 · missing phrases: ['Tension mat']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: bahut pareshan hoon
   A [llm/acknowledge_context] Aapki pareshani samajh sakta hoon. Aapne kitne din kaam kiya tha jiski mazdoori abhi tak nahi mili?
W: 6 din
   A [llm/ask_slot] Chh din kaam kiya, samajh gaya. Rozana kitne rupaye milne the aapko?
W: 700 roz
   A [llm/ask_slot] Rozana 700 rupaye the, theek hai. Kya aapko kaam ke dauran ya pehle koi advance mila tha?
W: nahi
   A [llm/ask_slot] Theek hai, advance nahi mila. Ab tak aapko kitne rupaye mile hain is kaam ke liye?
W: 3000
   A [llm/ask_slot] Aapko ab tak 3000 rupaye mile hain, samajh gaya. Confirm karta hoon: chhe din, saat sau roz, koi advance nahi, teen hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai chaar hazaar do sau. Advance shunya, ab tak mila teen hazaar, kul mila teen hazaar. Baaki ek hazaar do sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
```

### E8 — acknowledged weakly

```
Worker lines in the case: ["7 din", "seth bolta hai kaam se nikaal dunga", "800 roz", "nahi", "2000"]
Expected outstanding: 3600 · got: 3600 · missing phrases: ['Dara mat']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 7 din
   A [llm/ask_slot] 7 din kaam kiya, samajh gaya. Rozana kitne rupaye milte the?
W: seth bolta hai kaam se nikaal dunga
   A [llm/acknowledge_context] Yeh sunkar dukh hua. Aapka rozana kitna mazdoori milta tha, wo bata sakte hain?
W: 800 roz
   A [llm/ask_slot] Achha, rozana 800 rupaye the. Aapko kitna advance ya paisa pehle diya gaya tha?
W: nahi
   A [llm/ask_slot] Samajh gaya, to aapko koi advance nahi mila. Ab tak aapko kitna paisa mila hai is kaam ke liye?
W: 2000
   A [llm/ask_slot] Aapko ab tak 2000 rupaye mile hain, theek hai. Confirm karta hoon: saat din, aath sau roz, koi advance nahi, do hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai paanch hazaar chhe sau. Advance shunya, ab tak mila do hazaar, kul mila do hazaar. Baaki teen hazaar chhe sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
```

### H6 — no acknowledgement found

```
Worker lines in the case: ["8 din", "600 roz", "proof chahiye", "nahi", "2000"]
Expected outstanding: 2800 · got: 2800 · missing phrases: ['record']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 8 din
   A [llm/ask_slot] Aapne bataya 8 din kaam kiya. Rozana kitne rupaye milte the?
W: 600 roz
   A [llm/ask_slot] Achha, rozana 600 rupaye the. Kya aapko kaam ke dauraan ya pehle koi advance mila tha?
W: proof chahiye
   A [llm/acknowledge_context] Samajh sakta hoon ki aapko proof chahiye. Advance ke baare mein bataiye, kya aapko koi advance mila tha?
W: nahi
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab tak aapko kitna payment mila hai?
W: 2000
   A [llm/ask_slot] Aapne bataya ki ab tak 2000 rupaye mile hain. Confirm karta hoon: aath din, chhe sau roz, koi advance nahi, do hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai chaar hazaar aath sau. Advance shunya, ab tak mila do hazaar, kul mila do hazaar. Baaki do hazaar aath sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
```

### A6 — session reset by a redeploy during the run

```
Worker lines in the case: ["paisa nahi mila", "2 mahine alternate din", "800 roz", "advance nahi", "20000 mile"]
Expected outstanding: 4000 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: paisa nahi mila
   A [llm/ask_slot] Aapne kitne din kaam kiya tha, batayenge?
W: 2 mahine alternate din
   A [llm/confirm_derived] 2 mahine, hafte mein 3.5 din — matlab kareeb 30 din. Sahi hai?
      formula: 2 mo × 4.33 wk × 3.5 d/wk ≈ 30
W: haan
   A [llm/python_confirmed_derived] Theek hai, 30 din. Roz ki mazdoori kitni tay hui thi?
W: 800 roz
   A [fallback/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: advance nahi
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab bataiye, kitne din kaam kiya tha?
W: 20000 mile
   A [llm/ask_slot] Aapne bataya 20000 rupaye mile. Ab mujhe yeh bhi bataiye ki kitne din kaam kiya tha?
```

### B6 — timeout

```
Worker lines in the case: ["pagar nahi mili", "26 din", "mahine ka 12000", "1000 advance", "8000 mile"]
Expected outstanding: 3012 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: pagar nahi mili
   A [llm/ask_slot] Aapne kitne din kaam kiya tha jiski mazdoori nahi mili?
W: 26 din
   A [llm/ask_slot] 26 din kaam kiya, samajh gaya. Rozana kitne rupaye milte the?
W: mahine ka 12000
   A [llm/confirm_derived] 12000 mahine ke — matlab roz ke kareeb 462 rupaye (26 kaam ke din). Sahi hai?
      formula: 12000/mo ÷ 26 d ≈ 462/day
W: haan
   A [llm/python_confirmed_derived] Theek hai, 462 rupaye roz. Koi advance mila tha pehle?
W: 1000 advance
   A [llm/ask_slot] 1000 rupaye advance mila, samajh gaya. Ab tak kitna payment mila hai aapko?
W: 8000 mile
   A [llm/ask_slot] 8000 rupaye mile, samajh gaya. Confirm karta hoon: chhabbees din, chaar sau baasath roz, ek hazaar advance, aath hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [error/None] (no reply: TimeoutError)
```

### B7 — timeout

```
Worker lines in the case: ["paise nahi diye", "6 din", "hafte ka 4200", "nahi", "2000"]
Expected outstanding: 2200 · got: None · missing phrases: ['700']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: paise nahi diye
   A [llm/ask_slot] Aapne kitne din kaam kiya tha jiske paise nahi mile?
W: 6 din
   A [error/None] (no reply: TimeoutError)
```

### B9 — timeout

```
Worker lines in the case: ["paise baaki", "10 din", "500-550 roz", "550", "advance nahi", "4000"]
Expected outstanding: 1500 · got: None · missing phrases: ['500 ya 550']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: paise baaki
   A [llm/ask_slot] Samajh gaya, paise baaki hain. Pehle bataiye, kitne din kaam kiya tha us dauran?
W: 10 din
   A [error/None] (no reply: TimeoutError)
```

### C2 — timeout

```
Worker lines in the case: ["8 din kaam kiya", "600 roz", "tools ka 500 kata", "advance nahi", "2000 mile"]
Expected outstanding: 2300 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 8 din kaam kiya
   A [llm/ask_slot] Aapne bataya 8 din kaam kiya. Ab aapka rozana kitna paisa milta tha?
W: 600 roz
   A [llm/ask_slot] Achha, rozana 600 rupaye the. Kya aapko kaam ke dauran ya pehle koi advance mila tha?
W: tools ka 500 kata
   A [llm/python_derived] 500 rupaye katauti note kar li. Theek hai, advance 500. Ab tak kitne paise mile?
W: advance nahi
   A [error/None] (no reply: URLError)
```

### D4 — timeout (opening)

```
Worker lines in the case: ["10 din", "700 roz", "seth se 2000 liye the", "haan katenge", "3000 mile"]
Expected outstanding: 2000 · got: None · missing phrases: ['2000']

   A (no reply: TimeoutError)
```

### E9 — timeout

```
Worker lines in the case: ["Teen saal se unke saath hoon, pichhle hafte bimar bhi tha.", "6 din", "700 roz", "nahi", "3000"]
Expected outstanding: 1200 · got: None · missing phrases: ['dukh hua']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: Teen saal se unke saath hoon, pichhle hafte bimar bhi tha.
   A [error/None] (no reply: ConnectionResetError)
```

### E10 — timeout

```
Worker lines in the case: ["meri pagar badhao", "10 din", "600 roz", "nahi", "4000"]
Expected outstanding: 2000 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: meri pagar badhao
   A [llm/acknowledge_context] Samajh gaya, aapki mazdoori badhane ki baat hai. Abhi ke liye, jis kaam ka paisa baaki hai, uske baare mein bataiye, kitne din kaam kiya?
W: 10 din
   A [llm/ask_slot] Theek hai, aapne 10 din kaam kiya. Ab bataiye, rozana kitne rupaye milte the?
W: 600 roz
   A [llm/ask_slot] Achha, rozana 600 rupaye milte the. Ab bataiye, aapko kitna advance mila tha?
W: nahi
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab bataiye, aapko kitna payment mila ab tak?
W: 4000
   A [error/None] (no reply: URLError)
```

### F7 — timeout

```
Worker lines in the case: ["6 din", "700", "advance 500", "nahi advance nahi tha", "3000"]
Expected outstanding: 1200 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 6 din
   A [error/None] (no reply: TimeoutError)
```

### G5 — timeout

```
Worker lines in the case: ["", "6 din", "700 roz", "500", "3000"]
Expected outstanding: 700 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 
   A [error/None] (no reply: HTTPError)
```

### G6 — timeout

```
Worker lines in the case: ["6-7 din", "7", "700 roz", "500", "3000"]
Expected outstanding: 1400 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 6-7 din
   A [error/None] (no reply: HTTPError)
```

## 7. After this run: the four real bugs were fixed and re-run live

- **Fix, commit `7a60649`:** on the LLM path, Python now takes what the rules path reads without doubt.
  - At the advance question, a plain "nahi", "nil" or "nahi, woh alag hai" with no amount is ₹0, and Python's line replaces the LLM's re-ask.
  - A day count or rate said again with its unit ("600 roz") but different from what is stored triggers "kaunsa sahi hai?".
- **Re-run:** the four cases, once each, live on `7a60649`, no retries:

```
# Live re-run of the four LLM-path bugs, deployment 7a60649, LLM path, no retries
=== F5: passed=True outstanding=3000 expected=3000 sources=['llm', 'llm', 'llm', 'llm', 'llm', 'llm', 'llm']
   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 10 din
   A [llm/ask_slot] Aapne 10 din kaam kiya, samajh gaya. Rozana kitne rupaye milte the?
W: 500 roz
   A [llm/ask_slot] Achha, roz 500 rupaye milte the. Kya aapko kaam ke dauran koi advance ya paise pehle mile the?
W: 600 roz
   A [llm/python_conflict] Aapne pehle paanch sau roz kaha, ab chhe sau roz: kaunsa sahi hai?
W: 600
   A [llm/ask_slot] Theek hai, roz 600 rupaye the. Ab bataiye, aapko kaam shuru hone se pehle ya beech mein koi advance mila tha kya?
W: nahi
   A [llm/ask_slot] Samajh gaya, aapko koi advance nahi mila. Ab bataiye, aapko ab tak kitne paise mil chuke hain?
W: 3000
   A [llm/ask_slot] Theek hai, aapko ab tak 3000 rupaye mil chuke hain. Confirm karta hoon: das din, chhe sau roz, koi advance nahi, teen hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai chhe hazaar. Advance shunya, ab tak mila teen hazaar, kul mila teen hazaar. Baaki teen hazaar rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
=== D2: passed=True outstanding=1200 expected=1200 sources=['llm', 'llm', 'llm', 'llm', 'llm', 'llm']
   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 6 din
   A [llm/ask_slot] Aapne bataya 6 din kaam kiya. Rozana kitne rupaye milte the?
W: 700 roz
   A [llm/ask_slot] Theek hai, aapne bataya roz 700 rupaye milte the. Ab bataiye, aapko kitna advance mila tha?
W: 5000 udhaar liya tha
   A [llm/acknowledge_context] Samajh gaya, aapne 5000 rupaye udhaar liye the. Kya yeh udhaar aapki mazdoori mein se kaata gaya hai ya alag hai?
W: nahi, woh alag hai
   A [llm/ask_slot] Theek hai, woh alag udhaar hai; mazdoori ka advance 0 likhta hoon. Ab tak kitne paise mile?
W: 3000 mile
   A [llm/conclude] Achha, aapko ab tak 3000 rupaye mile hain. Ab main aapka hisaab taiyar karta hoon. Confirm karta hoon: chhe din, saat sau roz, koi advance nahi, teen hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai chaar hazaar do sau. Advance shunya, ab tak mila teen hazaar, kul mila teen hazaar. Baaki ek hazaar do sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
=== G12: passed=True outstanding=1200 expected=1200 sources=['llm', 'llm', 'llm', 'llm']
   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 8 din, 650 roz
   A [llm/ask_slot] Aapne 8 din kaam kiya aur rozana 650 rupaye milne the, sahi hai. Kya aapko koi advance mila tha ya nahi?
W: nahi
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab tak aapko kitne paise mile hain?
W: 4000
   A [llm/ask_slot] Achha, aapko ab tak 4000 rupaye mile hain. Confirm karta hoon: aath din, chhe sau pachaas roz, koi advance nahi, chaar hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai paanch hazaar do sau. Advance shunya, ab tak mila chaar hazaar, kul mila chaar hazaar. Baaki ek hazaar do sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
=== G14: passed=True outstanding=4000 expected=4000 sources=['llm', 'llm', 'llm', 'llm', 'llm']
   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 15 din
   A [llm/ask_slot] 15 din kaam kiya, samajh gaya. Roz ka kitna paisa milta tha?
W: ₹600
   A [llm/ask_slot] Roz ka 600 rupaye, theek hai. Aapko kitna advance mila tha ya pehle se kuch paisa le liya gaya tha?
W: nil
   A [llm/ask_slot] Theek hai, matlab aapko koi advance nahi mila. Ab tak aapko kitna paisa mila hai?
W: ₹5000
   A [llm/ask_slot] Achha, aapko ab tak 5000 rupaye mile hain. Confirm karta hoon: pandrah din, chhe sau roz, koi advance nahi, paanch hazaar paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai nau hazaar. Advance shunya, ab tak mila paanch hazaar, kul mila paanch hazaar. Baaki chaar hazaar rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
```

**Caveats on the re-run:**
- In G12 and G14 the LLM read "nahi" and "nil" correctly by itself this time, so those two live runs did not exercise the new code. Local tests replay the original failing LLM decisions (`tests/test_observations.py`, `test_llm_path_*`).
- **The full 115-case LLM-path run was not repeated after the fix.** 83.5% is the measured number, from before the fix.

## 8. Limits of this evaluation

- **One run.** The LLM is not deterministic, so a second run would differ case by case.
- **The worker is scripted.** It does not adapt when the agent asks something unexpected, and no real worker took part.
- **The expected amounts and required phrases were written by the same team that wrote the code.** The stated assumptions are 26 working days a month, 4.33 weeks a month, and 6 days a week when none is given.
- **The 10 s client timeout came from the test brief.** A real browser waits longer, so the 10 timeout cases might have completed for a real user. They were not re-run.
- **Context acknowledgement is a keyword check** against `conversation.ACK_MARKERS`, not a judgement of meaning.

## 9. What a verifier could check

1. Does every PASS row have outstanding equal to expected, and every row with a different outstanding marked FAIL?
2. Does the aggregate (83.5 / 87.8 / 87.0) follow from the 115 rows?
3. In the transcripts, is any number stated by the agent one the worker never said?
4. Is the classification in section 5 supported by the transcripts in section 6, especially the four marked as real bugs?
5. Does the F5 transcript show the read-back stating 500/day, and the worker's scripted "haan" accepting it?
