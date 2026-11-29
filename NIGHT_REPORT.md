# Night report (Phases 27–32)

Live: https://pagarsaathi.up.railway.app · code under test: 17b2da2 · tag `v1.2-submission` (`v1.1-submission` kept)

| Phase | Result | Evidence |
|---|---|---|
| 27 No mic that looks broken | **PASS** | `screenshots/phase27_live_input_390.jpg`; README "How voice works" |
| 28 LLM path on the 115-case corpus | **PASS**: measured, 83.5% | EVALUATION.md "LLM path on the 115-case corpus"; `eval/results/corpus_v4-live_summary.txt` |
| 29 Irritation proxy reframed (docs only) | **PASS** | commit 761cee9: PITCH_DECK.md + TESTING_REPORT.md only |
| 30 Scripted mode, report header, README link | **PASS**, with one caveat | `screenshots/phase30_scripted_local_700.jpg`; TESTING_REPORT.md lines 1–3; README "Tests" |
| 31 Live click sweep, artifacts | **PASS**: 3 dead controls found and fixed | below |
| 32 Commit, tag, report | **PASS** | this file |

- **27: no mic is shown.** `stt` is false by design: the app has no mic code, and Wispr Flow types into the box. The answer box is captioned "Wispr Flow se bolein (Mac: Fn do baar · iPhone: keyboard mein mic)". Nothing on the page is a mic or a record button. The brief's README wording ("if SARVAM_API_KEY is absent, the mic is disabled") was not used, because it is false: Sarvam is voice output only.
- **28: 96/115 passed on the LLM path**, over the live app, run once. Of the 101 cases that completed, 100 had the right amount. The 19 failures:
  - 10 client timeouts, at 10 s;
  - 1 session reset by our own redeploy;
  - 4 acknowledgement-wording checks, all with the right amount;
  - **4 real bugs: F5 (wrong amount after a rate correction said out of turn), D2, G12 and G14 ("alag udhaar", "nahi" and "nil" at the advance question).**

  An OpenRouter attempt run locally used 0 LLM turns (402 Payment Required) and was discarded.
- **30a caveat: Wi-Fi was not switched off.** Turning it off would also cut this session. Instead I checked locally:
  - the scripted run reaches ₹700;
  - every request during the run went to localhost;
  - every server turn was `text=rules`, taking 0.00 s;
  - fonts and Motion still load from CDNs, but the page works without them.

  Live `?mode=scripted` also reached ₹700.
- **31: dead controls found and fixed.**
  1. "Copy karein" did nothing when the clipboard was blocked. Now the text is selected and the button tells you how to copy it.
  2. After the result, Bolo was greyed out but still said "Dabaiye". Now it is hidden once the case is done.
  3. In `?mode=scripted`, Delete and any typed answer were ignored after the script ended. Now they work.

  All three were checked on live. No 404s or missing images. Samadhan link: 200.
- **31b: all eight artifacts are present and linked from the README:** README, TESTING_REPORT, EVALUATION, DESIGN, DEMO_SCRIPT, PITCH_DECK, WISPR_FLOW_SETUP, JUDGE_QA.
- **31c: cold load.** `/`, CSS, JS and Motion took 1.73 s in total, fetched one after another.
- **Health:** `{"key_set":true,"llm":true,"llm_provider":"openai","missing":[],"mode":"live","status":"ok","stt":false,"voice":true}`
- **Tests:** 166 passed.

**Still unresolved:** the four LLM-path bugs F5, D2, G12 and G14. Next action: in `conversation.py`, make the policy path accept "nahi", "nil" and "alag" at the advance question the way the rules path does, and take "N roz" as a rate correction in any state. Then re-run those four cases live. Also: record the video and add its YouTube link to the README.
