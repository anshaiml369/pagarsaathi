# PagarSaathi: before and after, measured

> **Note (8 December 2026):** the transcripts below were recorded before the exact-dates change. The "…matlab kareeb 130 din" lines and the `× 4.33 wk` formulas show the estimate as it was proposed then. Today the app first asks for the dates and the months, counts them on the calendar (`calendar_utils.py`), and uses 4.33 weeks or 26 days a month only as a fallback assumption after two "pata nahi", said out loud and confirmed.

## Phase 16: observations and derivation

Every number in this section was printed by `evaluate.py` and is pasted from `eval/results/corpus_summary.txt`, `eval/results/holdout_run1.txt` and `eval/results/summary_phase16_testset.txt`. Transcripts are in `eval/results/corpus_*.json` and `eval/results/corpus_holdout_*.json`. To reproduce:

```bash
python3 evaluate.py --corpus test_corpus.json
```

```bash
python3 evaluate.py --corpus test_corpus_holdout.json
```

**What is compared:**
- **v3-before** is `legacy/v3_current.py`, a snapshot of `conversation.py` at tag `v3-before-derivation`.
- **v4** is `conversation.py` with `observe.py` and `derive.py`.

**Rules path only.** Both columns ran without an LLM. The OpenAI key in the local `.env` is rejected (`agent_llm.decide` returns `None`), so the `v3-before-llm` and `v4-llm` backends could not be measured on this machine. The live site's key works. To measure the LLM path:

```bash
python3 evaluate.py --corpus test_corpus.json v3-before-llm v4-llm
```

The corpus classes and the simulated worker are described in [docs/TEST_CORPUS.md](docs/TEST_CORPUS.md). It has 115 cases, because the brief's per-class counts add up to 115.

### The proof conversation (A1)

A1 5-6 months → 130 days → ₹700: v3-before FAIL, v4 PASS

| Worker | v3-before | v4 |
|---|---|---|
| (opening) | Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai? | Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai? |
| meri pagar badhao. | Aapne kitne din kaam kiya? | Pagar badhwane se pehle, jo baaki hai uska hisaab pakka karte hain. Aapne kitne din kaam kiya? |
| kuch 5-6 mahine | Theek hai. Us mahine mein asal mein kitne din kaam kiya? Chhutti ke din chhod kar boliye. | 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the? `5-6 mo (6 used) × 26 d/mo ≈ 156` |
| maine kareeb har hafte ke paanch din | Roz ki mazdoori kitni tay hui thi? | 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai? `5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130` |
| Hafte mein 7 din mein se 5 din kaam kiye. 5 din | Ek din ke kitne rupaye tay hue the? Jaise saat sau rupaye. | Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi? |
| roz 700 | Koi advance mila tha pehle? | Koi advance mila tha pehle? |
| advance nahi mila | Ab tak kitne paise mile? | Ab tak kitne paise mile? |
| nabbe hazaar teen sau mile | Confirm karta hoon: paanch din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye. | Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye. |
| haan | Kul kamaai teen hazaar paanch sau. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Hisaab ke hisaab se koi paisa baaki nahi hai. Case save ho gaya. | Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun? |
| **outstanding** | 0 | 700 |

### A1 on the live site (LLM path)

The corpus above ran on the rules path only. A1 was also played against https://pagarsaathi.up.railway.app, where the OpenAI key works and every turn ran on the LLM path (`text_source: llm`). These were HTTP runs of the same seven worker lines, plus the final "haan", sent to `/turn`.

| After commit | Runs | Outstanding | What the runs showed |
|---|---|---|---|
| a commit between `v1.0-submission` and `v1.1-submission` (Phase 16) | 1 | ₹700 | Passed, but turn 1 had two acknowledgements: Python's fixed line, then the LLM's own ("Aapki baat samajh mein aayi…"). |
| a commit between `v1.0-submission` and `v1.1-submission` (one acknowledgement) | 3 | none | Turn 1 fixed. All three runs stalled at "nabbe hazaar teen sau mile": the agent re-asked instead of storing 90300. Locally, every misread value tried (90000 + 300, 90000, 9300) was rejected, and nothing recovered it. This bug was there before Phase 16. |
| a commit between `v1.0-submission` and `v1.1-submission` (misread amount falls back to Python's reading) | 3 | ₹700, ₹700, ₹700 | All passed. In two runs turn 1 asked for days and the daily rate in one question ("…kitne din kaam kiya aur roz kitna milta tha, bataiye?"). |
| a commit between `v1.0-submission` and `v1.1-submission` (one number per question) | 3 | ₹700, ₹700, ₹700 | All passed, with one question and one acknowledgement per turn. In all three the LLM asked a single question on its own, so the one-number check had nothing to fix live. A local test (`test_llm_question_asking_two_numbers_becomes_one`) replays the two-number reply from the previous row. |
| a commit between `v1.0-submission` and `v1.1-submission` (context detector) | 1 | ₹700 | Passed, with one question and one acknowledgement per turn. A1 has none of the new context phrases, so this run only shows the change broke nothing on this path. |

The first run after a commit between `v1.0-submission` and `v1.1-submission`, verbatim:

| Worker | Agent (live, LLM path) |
|---|---|
| (opening) | Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai? |
| meri pagar badhao. | Aapki baat samajh gaya, aapki mazdoori badhane ki ichha hai. Aapne kitne din kaam kiya? |
| kuch 5-6 mahine | 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the? `5-6 mo (6 used) × 26 d/mo ≈ 156` |
| maine kareeb har hafte ke paanch din | 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai? `5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130` |
| Hafte mein 7 din mein se 5 din kaam kiye. 5 din | Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi? |
| roz 700 | Achha, roz 700 rupaye tay hue. Ab bataiye, aapko kitna advance mila tha? |
| advance nahi mila | Theek hai, aapko koi advance nahi mila. Ab tak aapko kitna payment mila hai? |
| nabbe hazaar teen sau mile | Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye. |
| haan | Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun? |

The derived-number lines and the read-back are Python's in every run, and they were identical across runs. Only the LLM's own wording varied: the acknowledgement and the advance and payment questions.

What these runs do and don't show:
- **Seven passing runs since a commit between `v1.0-submission` and `v1.1-submission` show the path works, not how often it fails.** The LLM is not deterministic.
- **There is no LLM-path number for the whole corpus.** The local key is rejected, so `v3-before-llm` and `v4-llm` have not been measured.

### Live context + derivation, run 2

Played over HTTP against https://pagarsaathi.up.railway.app (LLM path on every turn after the opening). Raw output of all runs: `eval/results/live_context_run2.txt`.

**Gate.** Every context line must get an acknowledgement before the question, and the combined line must reach ₹700 after the derived day count is confirmed. **Result: passed.** 5/5 context lines were acknowledged and all five reached ₹700. The combined line reached ₹700 after "130 din" was confirmed.

**21a: one context line, then A1's lines.** Railway deployment of **a commit between `v1.0-submission` and `v1.1-submission`** (code at a commit between `v1.0-submission` and `v1.1-submission`). The worker said the context line, then "kuch 5-6 mahine", "maine kareeb har hafte ke paanch din", "Hafte mein 7 din mein se 5 din kaam kiye. 5 din", "roz 700", "advance nahi mila", "nabbe hazaar teen sau mile", and "haan" at the read-back.

| Context line | Agent's first reply (live) | Acknowledged before question | Python's line | Outstanding |
|---|---|---|---|---|
| mujhe darr lag raha hai | Aapka darr samajh sakta hoon. Aapka paisa milne mein dikkat ho rahi hai kya? Kitne din kaam kiya tha aapne? | yes | yes | ₹700 |
| kya yeh sarkari app hai | Nahi, yeh sarkari app nahi hai. Aapka jo bhi kaam ka paisa baaki hai, usme madad karne ke liye yahan hoon. Aapne kitne din kaam kiya tha? | yes | yes | ₹700 |
| shikayat karni hai | Ji, aapki shikayat samajh mein aayi. Kya aap bata sakte hain ki aapne kitne din kaam kiya tha? | yes | **no** | ₹700 |
| thekedar bhaag gaya | Thekedar gayab ho to bhi pakka hisaab aur shikayat ka draft kaam aayega. Ab bataiye, jis kaam ka paisa baaki hai, usmein aapne kitne din kaam kiya tha? | yes | yes | ₹700 |
| phone band hai | Phone band hone se pareshaani samajh sakta hoon. Aapka kitne din kaam hua tha uss period mein? | yes | yes | ₹700 |

"Python's line" means the reply contains a phrase from `conversation.ACK_MARKERS`. For "shikayat karni hai" the LLM tagged the context with a category Python has no line for, so Python added nothing. The LLM's own acknowledgement was there, so the gate still counts it. A commit between `v1.0-submission` and `v1.1-submission` fixed this: Python's rules-path contexts are now kept alongside the LLM's. The re-run on deployment of **a commit between `v1.0-submission` and `v1.1-submission`**:

| Worker | Agent (live, LLM path) |
|---|---|
| shikayat karni hai | Pehle pakka hisaab banate hain; usi se shikayat ka draft banega. Pehle yeh batayein ki aapne kitne din kaam kiya tha jiski mazdoori baaki hai? |
| kuch 5-6 mahine | 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the? |
| maine kareeb har hafte ke paanch din | 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai? |
| Hafte mein 7 din mein se 5 din kaam kiye. 5 din | Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi? |
| … | (rate, advance, payments, read-back as in A1) |
| haan | … Baaki saat sau rupaye. … |

**21b: context and every number in one line.** Railway deployment of **a commit between `v1.0-submission` and `v1.1-submission`**. The worker said "haan" to each proposal.

| Worker | Agent (live, LLM path) |
|---|---|
| (opening) | Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai? |
| thekedar bhaag gaya, 5-6 mahine hafte mein 5 din kaam kiya, roz 700, advance nahi, 90,300 mila | Dara mat, hum sirf hisaab nikal rahe hain. 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai? `5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130` |
| haan | Theek hai, 130 din. Roz 700. Advance 0. Mile 90300. Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye. |
| haan | Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun? |

**Bugs these runs found, fixed before the passing runs:**
- **A commit between `v1.0-submission` and `v1.1-submission`.** On an earlier deployment, the combined line lost the rate, advance and payments, and read "90,300" as 300. The comma inside a number split the clause, and the "nahi" in "advance nahi" was taken as a correction. Both are fixed, and confirming the derived days now also stores the other numbers from the same line.
- **A commit between `v1.0-submission` and `v1.1-submission`.** The "shikayat" case above.

**What these runs don't show, and what is still wrong:**
- **One run per line.** The LLM is not deterministic, so these show the path works, not how often it fails.
- **21b got the wrong acknowledgement.** "thekedar bhaag gaya" got the threat line ("Dara mat…") instead of the line for a contractor who has run away. It is an acknowledgement, but not the right one. Fixed in a commit between `v1.0-submission` and `v1.1-submission`: Python's reading of the worker's words now picks the line. Live on a commit between `v1.0-submission` and `v1.1-submission` the same line opens with "Thekedar gayab ho to bhi…" and ends at ₹700 (`eval/results/live_resend_and_ack.txt`).
- **Fixed after this run (a commit between `v1.0-submission` and `v1.1-submission`): a frequency after a confirmed period was ignored.** In one attempt the script said "haan" to the 156-day proposal before the worker gave "hafte mein 5 din". The 156 was stored, the later frequency was silently dropped, and the run ended at ₹18,900 instead of ₹700. A real worker can say "haan" too early in the same way.
  Now a number the worker confirmed as an estimate is proposed again when later detail changes it: "Pehle 156 din likhe the. 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?". Live on deployment of a commit between `v1.0-submission` and `v1.1-submission` (LLM path, no retries), the same early "haan" now ends at **₹700**: `eval/results/live_early_haan.txt`.
- **Fixed in a commit between `v1.0-submission` and `v1.1-submission`: a resent message counted as a confirmation.** In another attempt, the script's timeout retry sent "kuch 5-6 mahine" a second time, and the agent took it as "haan" to the 156 days. Same wrong result, ₹18,900. The passing runs above had no retries. Now an identical line while a number waits gets "Haan ya nahi boliye: kareeb 156 din, sahi hai?"; live on a commit between `v1.0-submission` and `v1.1-submission` the run then reaches 130 days and ₹700 (same file).

### LLM path on the 115-case corpus (run once, 2026-11-29, model at the time: gpt-4.1-mini; the live app now uses gpt-4.1)

**How it was run.** `python3 evaluate.py --corpus test_corpus.json v4-live` played every corpus case over HTTP against the live app at https://pagarsaathi.up.railway.app/turn, using the same scripted worker as the rules run.
- **Why over HTTP:** the local OpenAI key is rejected (401). The local OpenRouter key passes auth, but every real call returned 402 Payment Required. An earlier local attempt through OpenRouter therefore ran 0 LLM turns and is **not** an LLM result.
- **Model:** this run used OpenAI `gpt-4.1-mini`; the live app now uses `gpt-4.1`.
- **Settings:** one case at a time, paced at about 5 s per turn to stay under the app's rate limit, with a 10 s client timeout per turn and no retries. A resent line can count as a confirmation, so nothing was resent.
- **Duration:** 8,962 s in total.

Aggregate line, verbatim:

```
v4-live: 115 cases in 8962.3s; failed 19: A6, B6, B7, B9, C2, D2, D4, E1, E6, E8, E9, E10, F5, F7, G5, G6, G12, G14, H6; turns with no reply (timeout/error): 9
```

| Metric | Rules path (v4) | LLM path, live (v4-live) |
|---|---|---|
| Passed (all checks) | 100.0% | **83.5%** (96/115) |
| Task completion | 100.0% | 87.8% |
| Correct outstanding | 100.0% | 87.0% |
| Context acknowledged (marker check) | 95.8% | 91.7% |
| Turns: LLM / fallback / rules | 0 / 0 / 692 | 638 / 2 / 0 |

Per class (LLM path): A 14/15, B 12/15, C 14/15, D 13/15, E 5/10, F 13/15, G 11/15, H 14/15. A1, the reference conversation, passed.

**The 19 failures, read one by one** (raw transcripts in `eval/results/corpus_v4-live.json`):

| Cause | Cases | Product bug? |
|---|---|---|
| No reply within the 10 s client timeout. The case stopped at that turn. | B6, B7, B9, C2, D4, E9, E10, F7, G5, G6 (D4 on the opening) | Latency, not logic. Live turns took up to about 9 s. |
| The live session was reset mid-case by a redeploy we pushed during the run (the agent said "Namaste…" again after "800 roz"). | A6 | No. A test-harness artifact. |
| Acknowledged in other words than the case requires: "samajh sakta hoon" instead of "dukh hua" or "Tension mat". The amount was right. | E1, E6 | No. The check is strict. |
| Acknowledged, but weakly: a firing threat got "Yeh sunkar dukh hua" instead of a reassurance. The amount was right. | E8 | Weak, not wrong. |
| No acknowledgement found. The amount was right. | H6 | Yes, minor. |
| **Wrong amount.** "600 roz", said while the advance was being asked, was not taken as a rate correction. The read-back said 500 a day, and the result was ₹2,000 instead of ₹3,000. | **F5** | **Yes.** |
| **Not completed.** "Udhaar… woh alag hai" (a private loan) never set the advance to 0, so the agent asked for the advance again after the payments. | **D2** | **Yes.** |
| **Not completed.** "nahi" or "nil" at the advance question was not accepted. The worker's next number, meant as payments, was stored as the advance. | **G12, G14** | **Yes.** |

**What this shows:**
- The demo conversation (A1) and the combined line pass on the LLM path.
- Four real LLM-path bugs remain, all at the advance question or in a correction said out of turn: F5, D2, G12 and G14. The rules path handles these four cases correctly (115/115). The fix belongs in `conversation.py`'s policy guards, and it was not made in this phase.
- Correct outstanding over the cases that completed: 100 of 101. F5 is the only wrong amount produced.

**The four bugs, fixed after this run (a commit between `v1.1-submission` and `v1.2-submission`).**
- **What changed:** the policy path now takes what the rules path reads without doubt.
  - At the advance question, a plain "nahi", "nil" or "nahi, woh alag hai" with no amount is ₹0, and Python's line replaces the LLM's re-ask.
  - A day count or rate said again with its unit ("600 roz") but different from what is stored goes to "kaunsa sahi hai?".
- **Tests:** five local tests replay the LLM's decisions from the failed live runs (`tests/test_observations.py`).
- **Re-run live on a commit between `v1.1-submission` and `v1.2-submission`, once each, no retries: 4/4 passed** (`eval/results/live_fix_four.txt`). F5 ended at ₹3,000 via Python's "Aapne pehle paanch sau roz kaha, ab chhe sau roz: kaunsa sahi hai?". D2 ended at ₹1,200 via Python's "woh alag udhaar hai; mazdoori ka advance 0 likhta hoon".
- **Caveat:** in G12 and G14 the LLM read "nahi" and "nil" correctly by itself this time, so those two live runs did not need the new code. The local replays cover the failing behaviour.
- **Re-measured on a sample:** the full 115-case LLM-path number (83.5%) was not re-run after the fix; a stratified 24-case post-fix sample was (see "Post-fix LLM sample, 24 cases" below).

### Corpus: 115 cases

| Metric | v3-before | v4 |
|---|---|---|
| Passed (all checks) (%) | 40.9 | 100.0 |
| Task completion (%) | 82.6 | 100.0 |
| Correct outstanding (%) | 53.9 | 100.0 |
| Verbatim repetition rate (% of agent lines) | 0.2 | 0.0 |
| Avg worker turns (completed cases) | 5.78 | 6.02 |
| Re-asks per slot | 0.17 | 0.085 |
| Context acknowledged (% of context turns) | 12.5 | 95.8 |
| Irritation proxy (re-asks + unresolved conflicts per completed case) | 0.24 | 0.34 |
| Same, over all cases (unfinished ones included) | 0.68 | 0.34 |
| Context turns measured | 24 | 24 |
| Turns: LLM / fallback / rules | 0 / 0 / 652 | 0 / 0 / 692 |

| Class | v3-before | v4 |
|---|---|---|
| A | 0/15 | 15/15 |
| B | 2/15 | 15/15 |
| C | 5/15 | 15/15 |
| D | 9/15 | 15/15 |
| E | 5/10 | 10/10 |
| F | 4/15 | 15/15 |
| G | 12/15 | 15/15 |
| H | 10/15 | 15/15 |

**How to read this table:**
- **Re-asks per slot** counts turns where the agent is still on the same number question after the worker spoke.
- **The irritation proxy** is (re-asks + unresolved contradictions) per **completed** case, as the brief defines it. v3-before's re-asks sit mostly in the 20 cases it never finished, so they drop out of that average. The row below it counts every case.
- **Average worker turns** rose by about 0.2. That is the cost of the confirmation turn ("…130 din. Sahi hai?") that every derived number now gets.

**This corpus is not held out.** The first run of v4 on it, before any fixes, printed:
- 78.3% passed, 93.9% completed, 87.8% correct outstanding.
- v3-before printed 38.3% passed.

The failures in that run were real bugs, fixed in this phase. Each now has a regression test in `tests/test_observations.py`:
- A number for another slot said while a derived number waited for a yes was lost.
- A corrected period was rephrased away instead of being proposed.
- "6 nahi 5" and "pehle 700 bola tha, 650 sahi hai" were ignored, or summed into the advance.
- A second, different day count silently overwrote the first.
- "nahi, din 5 the" at the read-back restarted the whole case.
- "advance 1000 mila tha" was counted as both advance and payment.
- "ek trip ke 150" was read as 1 trip a day.
- "seven hundred per day" was read as 700 days.

v3-before went from 38.3% to 40.9% passed between the two runs, because nine `must_contain_in_agent` strings in classes E and H were corrected (see docs/TEST_CORPUS.md).

### Held-out: 20 cases (run 1 is the untuned result)

These cases were written after the fixes above, run once, and not tuned on.

| Metric | v3-before | v4 |
|---|---|---|
| Passed (all checks) (%) | 50.0 | 95.0 |
| Task completion (%) | 90.0 | 100.0 |
| Correct outstanding (%) | 50.0 | 95.0 |
| Verbatim repetition rate (% of agent lines) | 0.0 | 0.0 |
| Avg worker turns (completed cases) | 5.78 | 6.1 |
| Re-asks per slot | 0.138 | 0.075 |
| Context acknowledged (% of context turns) | 0.0 | 0.0 |
| Irritation proxy (re-asks + unresolved conflicts per completed case) | 0.17 | 0.3 |
| Same, over all cases (unfinished ones included) | 0.55 | 0.3 |
| Context turns measured | 0 | 0 |
| Turns: LLM / fallback / rules | 0 / 0 / 114 | 0 / 0 / 122 |

| Class | v3-before | v4 |
|---|---|---|
| A | 0/4 | 4/4 |
| B | 0/3 | 3/3 |
| C | 1/3 | 3/3 |
| D | 1/2 | 1/2 |
| E | 2/2 | 2/2 |
| F | 2/2 | 2/2 |
| G | 2/2 | 2/2 |
| H | 2/2 | 2/2 |

**What the held-out run shows:**
- **X12 failed on v4 in this run.** The worker said "bhai se 1000 udhaar liya, woh alag hai". `observe.py` saw that the loan was private, but on the rules path the core still stored 1000 as the advance. This was fixed later (see below).
- **0 context turns were detected** in the held-out lines in this run. `observe.py`'s context words missed "darr lag raha hai", "sarkari app", "shikayat karni hai" and "thekedar bhaag gaya". This was a gap in the context detector, not an acknowledgement result. It was fixed later (see below).
- **A second run was made after a later change.** A private-loan acknowledgement was added after the original test set's I2 case. In that run (`eval/results/holdout_run2.txt`), X12 still fails, and its loan line now counts as one acknowledged context turn for both backends.
- **A third run came after X12 was fixed** (`eval/results/holdout_run3.txt`): v4 passed 20/20, v3-before 10/20. **This run is tuned on X12, so it is not held-out evidence. The held-out figure is run 1's 95%.**
  - The fix, on the rules path: a loan the worker calls "alag" is acknowledged once and stored nowhere.
  - If the advance question was being asked, the advance is set to 0 and the agent says so ("To mazdoori ka advance 0 likhta hoon"). The worker can still correct it at the read-back.
  - At any other question, the same question is asked again.
  - The LLM path is unchanged, because its policy handles loans itself.
  - The corpus table and the 32-case results did not change with this fix.
- **A fourth run came after the context detector was fixed** (`eval/results/holdout_run4.txt`). It is also tuned, this time on those four phrases.
  - The detector gained three new categories, each with its own one-line acknowledgement:
    - `fear`: "darr lag raha", "dar lagta", "ghabrahat". Bare "dar" is not used, because it also means rate ("700 ki dar se").
    - `question_govt`: "sarkari", "government". The answer is "Yeh sarkari app nahi hai; main PagarSaathi…".
    - `absconded`: "bhaag gaya", "gayab", "phone band".
  - "shikayat" and "complaint" now count as `legal_court`.
  - Result: 5 context turns detected; v4 acknowledged 100.0%, v3-before 20.0%. v4 still passed 20/20.

### The original 32-case test set after Phase 16

`python3 evaluate.py v3-fallback` is the rules path of `conversation.py`, which is now v4:

v3-fallback: 32 cases in 0.0s; wrong or no result: none

| Metric | v3-fallback |
|---|---|
| Slot accuracy (%) | 100.0 |
| Math correctness (%) | 100.0 |
| Completed to a result (%) | 100.0 |
| Verbatim repetition rate (% of agent lines) | 0.0 |
| Cases with any repeat | 0 |
| Avg worker turns to result | 5.75 |
| Bundled-input success (%) | 100.0 |
| Context acknowledgement (%) | 83.3 |
| Turns: LLM / fallback / rules | 0 / 184 / 0 |

Before this phase, the same command printed:
- slots 93.0%, maths 84.4%, completed 90.6%;
- bundled 85.7%, context 66.7%;
- failures: C2, G1, I2, N1, N2.

That run used the committed code at the commit tagged `v1.0-submission`, in a clean `git worktree`. During this phase, this set also exposed problems in the new code: C2, I2, M1 and N1 regressed at first and were then fixed. So it is not held-out evidence for v4 either. The v3-fallback column further down this page is older still. It comes from run 2, before later phases.

**One wording fix during this phase.** The health acknowledgement changed from "Tabiyat kharab thi" (you were ill) to "Yeh sunkar dukh hua, samajh sakta hoon". The old line was wrong when the person who was ill was the worker's wife (case C2).

---

## Earlier phases (32-case test set)

Every number in this part was printed by `evaluate.py` on the 32-case test set ([docs/TEST_SET.md](docs/TEST_SET.md)). Full transcripts are in `eval/results/`.

To reproduce (v2-llm and v3 need `OPENAI_API_KEY` or `OPENROUTER_API_KEY`):

```bash
python3 evaluate.py all
```

| Version | Code | Tag |
|---|---|---|
| v1 (fixed loop) | `legacy/v1_conversation.py` with its own rule reader | `v1-original` |
| v2 (current, before this run) | `legacy/v2_conversation.py`, rules path | `v2-current` |
| v2-llm | The same v2 commit with its LLM reader (`legacy/v2_agent_llm.py`). v2 already had this optional LLM layer, so it is measured too. | the commit tagged `v2-current` |
| v3-fallback | `conversation.py`, rules path (what runs with no key) | this run |
| v3 (autonomous) | `conversation.py` LLM dialogue policy, `gpt-4.1-mini` | this run |

## Results

Same run for all five versions (`eval/results/summary_run2.txt`):

| Metric | v1 (fixed loop) | v2 (current) | v2-llm | v3-fallback | v3 (autonomous) |
|---|---|---|---|---|---|
| Slot accuracy | 64.1% | 86.7% | 94.5% | 86.7% | **100.0%** |
| Math correctness | 53.1% | 75.0% | 90.6% | 75.0% | **100.0%** |
| Completed to a result | 68.8% | 90.6% | 90.6% | 90.6% | **100.0%** |
| Verbatim repetition rate | 0.6% | 0.0% | 0.0% | 0.0% | **0.0%** |
| Avg worker turns to result | 6.64 | 5.83 | 6.14 | 5.83 | **5.75** |
| Bundled-input success | 0.0% | 85.7% | 57.1% | 85.7% | **100.0%** |
| Context acknowledgement | 0.0% | 0.0% | 50.0% | 66.7% | **83.3%** |
| Turns: LLM / fallback / rules | 0 / 0 / 174 | 0 / 0 / 181 | 182 / 0 / 0 | 0 / 181 / 0 | 184 / 0 / 0 |

Wrong or no result, per version:
- v1: B1, B2, C1, C2, G1, G2, I2, L1, L2, M1, M2, N1, N2, O1, O2
- v2: C2, G1, G2, I2, N1, N2, O1, O2
- v2-llm: C2, M1, M2
- v3-fallback: C2, G1, G2, I2, N1, N2, O1, O2
- v3: none

The last row shows every v3 turn came from the LLM: no outages, no silent fallback.

### v3 is not deterministic, and it was tuned once

| v3 run | Code | Slot accuracy | Math | Completed | Repetition | Bundled | Context ack | Failed cases |
|---|---|---|---|---|---|---|---|---|
| First held-out run | a commit before `v1.0-submission`, before any changes from this test set | 97.7% | 90.6% | 90.6% | 0.0% | 85.7% | 66.7% | H1, I2, L1 |
| Run 2 (table above) | after one round of fixes | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 83.3% | none |
| Run 3 | same code | 99.2% | 96.9% | 100.0% | 0.0% | 100.0% | 66.7% | G2 |
| Run 4 | same code | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 83.3% | none |
| Run 5 | after the audit layer, languages and the contradiction question | 97.7% | 96.9% | 100.0% | 0.0% | 100.0% | 83.3% | O2 |
| Run 6 | run 5 code + the rules-path correction fix below | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 83.3% | none |
| Run 7 | final code (+ Marathi numbers, yes/no and script guard) | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 83.3% | none |

**What the one round of fixes changed** (after reading the first-run failures):
- **H1:** the model checked the worker's sum itself and got it wrong ("4000 nahi hota", though 5 × 800 = 4,000). The prompt now forbids checking whether numbers add up.
- **I2:** "advance nahi mila" was lost because a private loan was in the same sentence. Python now has a backstop for an explicit "advance nahi".
- **L1:** "rate 700" in an English bundle wasn't extracted. Python now keeps a number the worker clearly tagged ("rate 700") if the model missed it.
- **C1/C2:** a bundle that completed all four numbers jumped straight to Python's read-back and dropped the model's acknowledgement. The acknowledgement is now kept in front of the read-back.

These are general rules, not answers to specific cases. They were still chosen after seeing this test set, so **the first-run numbers are the honest held-out score. Runs 2–4 show the variance after tuning.**

### Runs 5 and 6: after the audit-layer phase

**Run 5 (O2):** the LLM timed out on one turn ("sorry, advance 500 tha"), so that turn used the rules, which stored 500 as the payments being asked about. The worker's later "3000 mile" replaced it, and the read-back kept the wrong ₹1,000 advance; the harness's automatic "haan" confirmed it. The new contradiction question was not involved.

**The fix (rules path):** if the worker tags a number that is already known ("advance 500") while a different question is open, the rules now treat it as a correction of that number and ask the open question again. It is general, not specific to O2, and it also changed the no-key path:

| v3-fallback | Slot accuracy | Math | Failed cases |
|---|---|---|---|
| Before (run 2 table above) | 86.7% | 75.0% | C2, G1, G2, I2, N1, N2, O1, O2 |
| After the correction fix | 93.0% | 84.4% | C2, G1, I2, N1, N2 |

**Runs 6 and 7** are on the committed code (run 7 after the Marathi fixes, which do not change Hindi behaviour; 184 of 184 turns came from the LLM). Transcripts: `eval/results/v3-run5.json`, `eval/results/v3-run6.json`, `eval/results/v3-run7.json`, `eval/results/v3-fallback.json`. As before, this fix was made after seeing a failure on this test set, so it is tuning, not a held-out result.

## How the logic evolved

**v1 (the first state machine) could not:**
- read more than one fact from a message. Bundled success was **0%**. A message such as "6 din, 700 roz…" became one number, or a re-ask.
- take an answer out of order (N1, N2), or take a correction (G, O).
- acknowledge anything said outside the numbers. Context acknowledgement was **0%**.

After two misses it said "Mujhe theek se samajh nahi aaya. Neeche likh kar bataiye. Kitne din kaam kiya? Sirf number boliye, jaise chhe din." on every following miss. That is the verbatim repetition measured in L1, the one case with a repeat: "I worked 6 days, rate 700" was two numbers, so v1 rejected it, then got stuck on the days question while the worker moved on to the advance and payments. Most cases end before a third miss, so this metric understates v1's looping on a longer exchange.

**v2 fixed:**
- **Bundled facts.** Several facts in one message, by tagging each number with the word next to it ("din", "roz", "advance", "mile"). Bundled success rose to **85.7%**.
- **Repetition.** Re-asks change wording, so the measured repetition rate is **0%**.
- **Wrong totals in v1's failed cases.** Slot accuracy rose from 64.1% to **86.7%** and math from 53.1% to **75.0%**.

**v2 still could not:**
- **follow the conversation.** It runs the fixed order ASK_DAYS → … → CONFIRM. So it failed every case where the worker answers out of order (N1, N2), corrects mid-flow (O1, O2, G2), or says "nahi" at the read-back (G1, where it restarts from zero).
- **acknowledge context** (0%). "mera beta bimar hai" got the same next question.
- **tell a cut loan from a private loan** (I2).

Its optional LLM reader (v2-llm) fixed many of these, but it still followed the fixed order, and its bundled success was 57.1%.

**v3 adds:**
- **An LLM policy that chooses every move.** The moves are ask, follow up, clarify, acknowledge context, handle off-topic, rephrase and conclude. It reads a frame: the four numbers, `context_notes`, `unresolved`, `last_question` and `turn_count`.
- **Python guards.** A number is stored only if the worker said it. Python adds amounts. A line is blocked if it states an amount the worker didn't say. Neither the same line nor the same question is allowed twice in a row without progress. After 1 ask and 2 rephrases, Python moves on and marks the number unresolved. At 12 turns it stops and points to a union or India Labourline (1800-833-9020). The read-back always comes before the maths.
- **A better no-key path.** v3-fallback now acknowledges hospital, loan and years topics (66.7% context acknowledgement against v2's 0%), with the same accuracy as v2.

**What v3 still cannot do:**
- **Every contradiction.** In run 3, case G2 got "5 din ya 6 din?" instead of taking "nahi nahi, 5 din" as a correction. The scripted worker had moved on, so the read-back said 6 days and the harness's automatic "haan" confirmed it. A real worker would have the read-back to catch it, but the policy does not always take a correction.
- **Every context acknowledgement.** It reached 66.7–83.3% across runs. C2 (a wife's illness inside a bundle) is not always acknowledged.
- **Cost and latency.** One LLM call per turn: about 2 s locally, and 6–16 s per turn on the live site, mostly the Sarvam voice.
- **Learning.** It does not learn from conversations. Every improvement is a prompt or code change, measured against this set.
- **Work without keys.** v3-fallback is exactly as accurate as v2 (86.7% slots, 75.0% math). Only its context handling improved.

## Caveats about the measurement

- **The worker is scripted.** The worker's lines don't adapt to what the agent asks. A version that asks something unexpected can get a mismatched answer, which penalises every version equally.
- **Context acknowledgement is a keyword check** on the reply to the context message (see [docs/TEST_SET.md](docs/TEST_SET.md)).
- **32 cases is a small set.** One case is 3.1 percentage points of math correctness.

## Post-fix LLM sample, 24 cases, 2026-11-29, the commit tagged `v1.5-submission`

Live app https://pagarsaathi.up.railway.app running the commit tagged `v1.5-submission` (v1.5, which includes the four bug fixes from a commit between `v1.1-submission` and `v1.2-submission`). Corpus [`eval/corpus_postfix_sample.json`](eval/corpus_postfix_sample.json): 3 cases per class from `test_corpus.json`, with F5, D2, G12 and G14 included. Client timeout 15 s (`LIVE_TIMEOUT=15`). Run once, 1740.8 s, 147 turns, all from the LLM (0 fallback, 0 rules), 0 timeouts.

```
LIVE_TIMEOUT=15 python3 -u evaluate.py --corpus eval/corpus_postfix_sample.json v4-live
```

**Result: 20/24 passed all checks. 24/24 reached the correct outstanding amount.**

The four bug cases, each shown on its own:

| Case | Bug before the fix | Outstanding (got / expected) | Result |
|---|---|---|---|
| F5 | Wrong amount (₹2,000) after a rate correction said out of turn | ₹3,000 / ₹3,000 | PASS |
| D2 | "alag udhaar" mishandled at the advance question | ₹1,200 / ₹1,200 | PASS |
| G12 | "nahi" mishandled at the advance question | ₹1,200 / ₹1,200 | PASS |
| G14 | "nil" mishandled at the advance question | ₹4,000 / ₹4,000 | PASS |

The four failures are all acknowledgement-wording checks, each with the correct amount: E1 (reply lacks "dukh hua"), E2 ("Dara mat"), H1 ("shikayat"), H2 ("record"). They are keyword checks on the reply to the context message; the context was acknowledged in other words in each case (context acknowledged: 100% of context turns).

| Metric | v4-live |
|---|---|
| Passed (all checks) (%) | 83.3 |
| Task completion (%) | 100.0 |
| Correct outstanding (%) | 100.0 |
| Verbatim repetition rate (% of agent lines) | 0.0 |
| Avg worker turns (completed cases) | 6.12 |
| Re-asks per slot | 0.104 |
| Context acknowledged (% of context turns) | 100.0 |
| Irritation proxy (re-asks + unresolved conflicts per completed case) | 0.42 |
| Same, over all cases (unfinished ones included) | 0.42 |
| Context turns measured | 7 |
| Turns: LLM / fallback / rules | 147 / 0 / 0 |

| Class | v4-live |
|---|---|
| A | 3/3 |
| B | 3/3 |
| C | 3/3 |
| D | 3/3 |
| E | 1/3 |
| F | 3/3 |
| G | 3/3 |
| H | 1/3 |

Raw results: `eval/results/corpus_postfix_sample_v4-live.json`, `eval/results/corpus_postfix_sample_v4-live_summary.txt`.


---

# Appendix A: live LLM-path run on the 115-case corpus (merged from LIVE_CORPUS_REPORT.md)

Merged unchanged on 2026-11-30; the original file is in git history at tag `v1.9-submission`.

## PagarSaathi: LLM path on the 115-case corpus, live run (for independent verification)

This file covers one evaluation run: all 115 scripted corpus cases, played against the deployed app over HTTP, where every turn goes through the LLM dialogue policy. The run took 8,962 seconds (about 2.5 hours). Everything below comes from the run's own output files; nothing is retyped from memory.

- **Repository:** github.com/anshaiml369/pagarsaathi. The run used the harness in `evaluate.py`; the copy quoted here is from a commit between `v1.1-submission` and `v1.2-submission`, included in tag `v1.2-submission`.
- **Live app under test:** https://pagarsaathi.up.railway.app. The backend (`conversation.py`, `agent_llm.py`, `prompts/policy.txt`, `app.py`) was the same throughout the run: unchanged across every commit deployed during the run, all between `v1.0-submission` and `v1.2-submission` (recorded at the time: `git log` between the first and last of them, on those files, was empty). The deployment changed mid-run between two commits between `v1.1-submission` and `v1.2-submission`; the second only changed `static/app.js` and `evaluate.py`.
- **LLM:** OpenAI `gpt-4.1-mini` at the time of this run (now `gpt-4.1`), the live app's provider per `/health`: `"llm_provider":"openai"`.
- **Date:** 2026-11-29.
- **Raw data:** `eval/results/corpus_v4-live.json` (every case, every turn, about 320 KB) and `eval/results/corpus_v4-live_summary.txt` (the printed summary).

### 1. What the product does

A worker dictates text (Wispr Flow on the device). The agent collects four numbers: days worked, daily rate, advance, and payments received. It reads them back, and on "haan" Python computes:

**outstanding = days × rate − advance − payments**

The LLM chooses what to say and reports what it heard. Python validates every number, derives day counts from periods, and does all the arithmetic.

### 2. How the run worked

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

### 3. Result: aggregate, verbatim from the run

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

### 4. All 115 cases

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

### 5. The 19 failures, classified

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

### 6. Full transcripts of the 19 failed cases

Each line shows `[source/action]`. A `formula:` line is Python's derivation.

#### F5 — REAL BUG: wrong amount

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

#### D2 — REAL BUG: not completed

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

#### G12 — REAL BUG: not completed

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

#### G14 — REAL BUG: not completed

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

#### E1 — acknowledged, other wording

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

#### E6 — acknowledged, other wording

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

#### E8 — acknowledged weakly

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

#### H6 — no acknowledgement found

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

#### A6 — session reset by a redeploy during the run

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

#### B6 — timeout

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

#### B7 — timeout

```
Worker lines in the case: ["paise nahi diye", "6 din", "hafte ka 4200", "nahi", "2000"]
Expected outstanding: 2200 · got: None · missing phrases: ['700']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: paise nahi diye
   A [llm/ask_slot] Aapne kitne din kaam kiya tha jiske paise nahi mile?
W: 6 din
   A [error/None] (no reply: TimeoutError)
```

#### B9 — timeout

```
Worker lines in the case: ["paise baaki", "10 din", "500-550 roz", "550", "advance nahi", "4000"]
Expected outstanding: 1500 · got: None · missing phrases: ['500 ya 550']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: paise baaki
   A [llm/ask_slot] Samajh gaya, paise baaki hain. Pehle bataiye, kitne din kaam kiya tha us dauran?
W: 10 din
   A [error/None] (no reply: TimeoutError)
```

#### C2 — timeout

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

#### D4 — timeout (opening)

```
Worker lines in the case: ["10 din", "700 roz", "seth se 2000 liye the", "haan katenge", "3000 mile"]
Expected outstanding: 2000 · got: None · missing phrases: ['2000']

   A (no reply: TimeoutError)
```

#### E9 — timeout

```
Worker lines in the case: ["Teen saal se unke saath hoon, pichhle hafte bimar bhi tha.", "6 din", "700 roz", "nahi", "3000"]
Expected outstanding: 1200 · got: None · missing phrases: ['dukh hua']

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: Teen saal se unke saath hoon, pichhle hafte bimar bhi tha.
   A [error/None] (no reply: ConnectionResetError)
```

#### E10 — timeout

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

#### F7 — timeout

```
Worker lines in the case: ["6 din", "700", "advance 500", "nahi advance nahi tha", "3000"]
Expected outstanding: 1200 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 6 din
   A [error/None] (no reply: TimeoutError)
```

#### G5 — timeout

```
Worker lines in the case: ["", "6 din", "700 roz", "500", "3000"]
Expected outstanding: 700 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 
   A [error/None] (no reply: HTTPError)
```

#### G6 — timeout

```
Worker lines in the case: ["6-7 din", "7", "700 roz", "500", "3000"]
Expected outstanding: 1400 · got: None · missing phrases: []

   A Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: 6-7 din
   A [error/None] (no reply: HTTPError)
```

### 7. After this run: the four real bugs were fixed and re-run live

- **Fix, a commit between `v1.1-submission` and `v1.2-submission`:** on the LLM path, Python now takes what the rules path reads without doubt.
  - At the advance question, a plain "nahi", "nil" or "nahi, woh alag hai" with no amount is ₹0, and Python's line replaces the LLM's re-ask.
  - A day count or rate said again with its unit ("600 roz") but different from what is stored triggers "kaunsa sahi hai?".
- **Re-run:** the four cases, once each, live on a commit between `v1.1-submission` and `v1.2-submission`, no retries:

```
# Live re-run of the four LLM-path bugs, deployment of a commit between `v1.1-submission` and `v1.2-submission`, LLM path, no retries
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

### 8. Limits of this evaluation

- **One run.** The LLM is not deterministic, so a second run would differ case by case.
- **The worker is scripted.** It does not adapt when the agent asks something unexpected, and no real worker took part.
- **The expected amounts and required phrases were written by the same team that wrote the code.** The stated fallback assumptions are 26 working days a month, 4.33 weeks a month, and 6 days a week when none is given (since 8 December 2026 used only after the worker cannot give dates).
- **The 10 s client timeout came from the test brief.** A real browser waits longer, so the 10 timeout cases might have completed for a real user. They were not re-run.
- **Context acknowledgement is a keyword check** against `conversation.ACK_MARKERS`, not a judgement of meaning.

### 9. What a verifier could check

1. Does every PASS row have outstanding equal to expected, and every row with a different outstanding marked FAIL?
2. Does the aggregate (83.5 / 87.8 / 87.0) follow from the 115 rows?
3. In the transcripts, is any number stated by the agent one the worker never said?
4. Is the classification in section 5 supported by the transcripts in section 6, especially the four marked as real bugs?
5. Does the F5 transcript show the read-back stating 500/day, and the worker's scripted "haan" accepting it?
