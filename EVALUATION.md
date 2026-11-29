# PagarSaathi: before and after, measured

## Phase 16: observations and derivation

Every number in this section was printed by `evaluate.py` and is pasted from `eval/results/corpus_summary.txt`, `eval/results/holdout_run1.txt` and `eval/results/summary_phase16_testset.txt`. Transcripts are in `eval/results/corpus_*.json` and `eval/results/corpus_holdout_*.json`. To reproduce:

```bash
python3 evaluate.py --corpus test_corpus.json
```

```bash
python3 evaluate.py --corpus test_corpus_holdout.json
```

**What is compared:**
- **v3-before** is `legacy/v3_current.py`, a snapshot of `conversation.py` at tag `v3-before-derivation` (b379e75).
- **v4** is `conversation.py` with `observe.py` and `derive.py`.

**Rules path only.** Both columns ran without an LLM. The OpenAI key in the local `.env` is rejected (`agent_llm.decide` returns `None`), so the `v3-before-llm` and `v4-llm` backends could not be measured on this machine. The live site's key works. To measure the LLM path:

```bash
python3 evaluate.py --corpus test_corpus.json v3-before-llm v4-llm
```

The corpus classes and the simulated worker are described in [TEST_CORPUS.md](TEST_CORPUS.md). It has 115 cases, because the brief's per-class counts add up to 115.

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
| 16116ae (Phase 16) | 1 | ₹700 | Passed, but turn 1 had two acknowledgements: Python's fixed line, then the LLM's own ("Aapki baat samajh mein aayi…"). |
| 9d2766b (one acknowledgement) | 3 | none | Turn 1 fixed. All three runs stalled at "nabbe hazaar teen sau mile": the agent re-asked instead of storing 90300. Locally, every misread value tried (90000 + 300, 90000, 9300) was rejected, and nothing recovered it. This bug was there before Phase 16. |
| 522ddd6 (misread amount falls back to Python's reading) | 3 | ₹700, ₹700, ₹700 | All passed. In two runs turn 1 asked for days and the daily rate in one question ("…kitne din kaam kiya aur roz kitna milta tha, bataiye?"). |
| 5673e1d (one number per question) | 3 | ₹700, ₹700, ₹700 | All passed, with one question and one acknowledgement per turn. In all three the LLM asked a single question on its own, so the one-number check had nothing to fix live. A local test (`test_llm_question_asking_two_numbers_becomes_one`) replays the two-number reply from the previous row. |
| 800bcac (context detector) | 1 | ₹700 | Passed, with one question and one acknowledgement per turn. A1 has none of the new context phrases, so this run only shows the change broke nothing on this path. |

The first run after 5673e1d, verbatim:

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
- **Seven passing runs since 522ddd6 show the path works, not how often it fails.** The LLM is not deterministic.
- **There is no LLM-path number for the whole corpus.** The local key is rejected, so `v3-before-llm` and `v4-llm` have not been measured.

### Live context + derivation, run 2

Played over HTTP against https://pagarsaathi.up.railway.app (LLM path on every turn after the opening). Raw output of all runs: `eval/results/live_context_run2.txt`.

**Gate.** Every context line must get an acknowledgement before the question, and the combined line must reach ₹700 after the derived day count is confirmed. **Result: passed.** 5/5 context lines were acknowledged and all five reached ₹700. The combined line reached ₹700 after "130 din" was confirmed.

**21a: one context line, then A1's lines.** Railway deployment **bd58b01** (code at 800bcac). The worker said the context line, then "kuch 5-6 mahine", "maine kareeb har hafte ke paanch din", "Hafte mein 7 din mein se 5 din kaam kiye. 5 din", "roz 700", "advance nahi mila", "nabbe hazaar teen sau mile", and "haan" at the read-back.

| Context line | Agent's first reply (live) | Acknowledged before question | Python's line | Outstanding |
|---|---|---|---|---|
| mujhe darr lag raha hai | Aapka darr samajh sakta hoon. Aapka paisa milne mein dikkat ho rahi hai kya? Kitne din kaam kiya tha aapne? | yes | yes | ₹700 |
| kya yeh sarkari app hai | Nahi, yeh sarkari app nahi hai. Aapka jo bhi kaam ka paisa baaki hai, usme madad karne ke liye yahan hoon. Aapne kitne din kaam kiya tha? | yes | yes | ₹700 |
| shikayat karni hai | Ji, aapki shikayat samajh mein aayi. Kya aap bata sakte hain ki aapne kitne din kaam kiya tha? | yes | **no** | ₹700 |
| thekedar bhaag gaya | Thekedar gayab ho to bhi pakka hisaab aur shikayat ka draft kaam aayega. Ab bataiye, jis kaam ka paisa baaki hai, usmein aapne kitne din kaam kiya tha? | yes | yes | ₹700 |
| phone band hai | Phone band hone se pareshaani samajh sakta hoon. Aapka kitne din kaam hua tha uss period mein? | yes | yes | ₹700 |

"Python's line" means the reply contains a phrase from `conversation.ACK_MARKERS`. For "shikayat karni hai" the LLM tagged the context with a category Python has no line for, so Python added nothing. The LLM's own acknowledgement was there, so the gate still counts it. Commit 0c71d09 fixed this: Python's rules-path contexts are now kept alongside the LLM's. The re-run on deployment **0c71d09**:

| Worker | Agent (live, LLM path) |
|---|---|
| shikayat karni hai | Pehle pakka hisaab banate hain; usi se shikayat ka draft banega. Pehle yeh batayein ki aapne kitne din kaam kiya tha jiski mazdoori baaki hai? |
| kuch 5-6 mahine | 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the? |
| maine kareeb har hafte ke paanch din | 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai? |
| Hafte mein 7 din mein se 5 din kaam kiye. 5 din | Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi? |
| … | (rate, advance, payments, read-back as in A1) |
| haan | … Baaki saat sau rupaye. … |

**21b: context and every number in one line.** Railway deployment **0c71d09**. The worker said "haan" to each proposal.

| Worker | Agent (live, LLM path) |
|---|---|
| (opening) | Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai? |
| thekedar bhaag gaya, 5-6 mahine hafte mein 5 din kaam kiya, roz 700, advance nahi, 90,300 mila | Dara mat, hum sirf hisaab nikal rahe hain. 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai? `5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130` |
| haan | Theek hai, 130 din. Roz 700. Advance 0. Mile 90300. Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye. |
| haan | Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun? |

**Bugs these runs found, fixed before the passing runs:**
- **4e7b2f3.** On an earlier deployment, the combined line lost the rate, advance and payments, and read "90,300" as 300. The comma inside a number split the clause, and the "nahi" in "advance nahi" was taken as a correction. Both are fixed, and confirming the derived days now also stores the other numbers from the same line.
- **0c71d09.** The "shikayat" case above.

**What these runs don't show, and what is still wrong:**
- **One run per line.** The LLM is not deterministic, so these show the path works, not how often it fails.
- **21b got the wrong acknowledgement.** "thekedar bhaag gaya" got the threat line ("Dara mat…") instead of the line for a contractor who has run away. It is an acknowledgement, but not the right one. Fixed in 3da99d7: Python's reading of the worker's words now picks the line. Live on 3da99d7 the same line opens with "Thekedar gayab ho to bhi…" and ends at ₹700 (`eval/results/live_resend_and_ack.txt`).
- **Fixed after this run (c5da304): a frequency after a confirmed period was ignored.** In one attempt the script said "haan" to the 156-day proposal before the worker gave "hafte mein 5 din". The 156 was stored, the later frequency was silently dropped, and the run ended at ₹18,900 instead of ₹700. A real worker can say "haan" too early in the same way.
  Now a number the worker confirmed as an estimate is proposed again when later detail changes it: "Pehle 156 din likhe the. 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?". Live on deployment 961c73a (LLM path, no retries), the same early "haan" now ends at **₹700**: `eval/results/live_early_haan.txt`.
- **Fixed in 3da99d7: a resent message counted as a confirmation.** In another attempt, the script's timeout retry sent "kuch 5-6 mahine" a second time, and the agent took it as "haan" to the 156 days. Same wrong result, ₹18,900. The passing runs above had no retries. Now an identical line while a number waits gets "Haan ya nahi boliye: kareeb 156 din, sahi hai?"; live on 3da99d7 the run then reaches 130 days and ₹700 (same file).

### LLM path on the 115-case corpus (run once, 2026-11-29, model=gpt-4.1-mini)

**How it was run.** `python3 evaluate.py --corpus test_corpus.json v4-live` played every corpus case over HTTP against the live app at https://pagarsaathi.up.railway.app/turn, using the same scripted worker as the rules run.
- **Why over HTTP:** the local OpenAI key is rejected (401). The local OpenRouter key passes auth, but every real call returned 402 Payment Required. An earlier local attempt through OpenRouter therefore ran 0 LLM turns and is **not** an LLM result.
- **Model:** the live app uses OpenAI `gpt-4.1-mini`.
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

**The four bugs, fixed after this run (7a60649).**
- **What changed:** the policy path now takes what the rules path reads without doubt.
  - At the advance question, a plain "nahi", "nil" or "nahi, woh alag hai" with no amount is ₹0, and Python's line replaces the LLM's re-ask.
  - A day count or rate said again with its unit ("600 roz") but different from what is stored goes to "kaunsa sahi hai?".
- **Tests:** five local tests replay the LLM's decisions from the failed live runs (`tests/test_observations.py`).
- **Re-run live on 7a60649, once each, no retries: 4/4 passed** (`eval/results/live_fix_four.txt`). F5 ended at ₹3,000 via Python's "Aapne pehle paanch sau roz kaha, ab chhe sau roz: kaunsa sahi hai?". D2 ended at ₹1,200 via Python's "woh alag udhaar hai; mazdoori ka advance 0 likhta hoon".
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

v3-before went from 38.3% to 40.9% passed between the two runs, because nine `must_contain_in_agent` strings in classes E and H were corrected (see TEST_CORPUS.md).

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

That run used the committed code at b379e75, in a clean `git worktree`. During this phase, this set also exposed problems in the new code: C2, I2, M1 and N1 regressed at first and were then fixed. So it is not held-out evidence for v4 either. The v3-fallback column further down this page is older still. It comes from run 2, before later phases.

**One wording fix during this phase.** The health acknowledgement changed from "Tabiyat kharab thi" (you were ill) to "Yeh sunkar dukh hua, samajh sakta hoon". The old line was wrong when the person who was ill was the worker's wife (case C2).

---

## Earlier phases (32-case test set)

Every number in this part was printed by `evaluate.py` on the 32-case test set ([TEST_SET.md](TEST_SET.md)). Full transcripts are in `eval/results/`.

To reproduce (v2-llm and v3 need `OPENAI_API_KEY` or `OPENROUTER_API_KEY`):

```bash
python3 evaluate.py all
```

| Version | Code | Tag |
|---|---|---|
| v1 (fixed loop) | `legacy/v1_conversation.py` with its own rule reader | `v1-original` = 64e9bef |
| v2 (current, before this run) | `legacy/v2_conversation.py`, rules path | `v2-current` = 6c0653a |
| v2-llm | The same v2 commit with its LLM reader (`legacy/v2_agent_llm.py`). v2 already had this optional LLM layer, so it is measured too. | 6c0653a |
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
| First held-out run | 665c7ba, before any changes from this test set | 97.7% | 90.6% | 90.6% | 0.0% | 85.7% | 66.7% | H1, I2, L1 |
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
- **Python guards.** A number is stored only if the worker said it. Python adds amounts. A line is blocked if it states an amount the worker didn't say. Neither the same line nor the same question is allowed twice in a row without progress. After 1 ask and 2 rephrases, Python moves on and marks the number unresolved. At 12 turns it stops and points to a union or India Labourline (1800 1800 999). The read-back always comes before the maths.
- **A better no-key path.** v3-fallback now acknowledges hospital, loan and years topics (66.7% context acknowledgement against v2's 0%), with the same accuracy as v2.

**What v3 still cannot do:**
- **Every contradiction.** In run 3, case G2 got "5 din ya 6 din?" instead of taking "nahi nahi, 5 din" as a correction. The scripted worker had moved on, so the read-back said 6 days and the harness's automatic "haan" confirmed it. A real worker would have the read-back to catch it, but the policy does not always take a correction.
- **Every context acknowledgement.** It reached 66.7–83.3% across runs. C2 (a wife's illness inside a bundle) is not always acknowledged.
- **Cost and latency.** One LLM call per turn: about 2 s locally, and 6–16 s per turn on the live site, mostly the Sarvam voice.
- **Learning.** It does not learn from conversations. Every improvement is a prompt or code change, measured against this set.
- **Work without keys.** v3-fallback is exactly as accurate as v2 (86.7% slots, 75.0% math). Only its context handling improved.

## Caveats about the measurement

- **The worker is scripted.** The worker's lines don't adapt to what the agent asks. A version that asks something unexpected can get a mismatched answer, which penalises every version equally.
- **Context acknowledgement is a keyword check** on the reply to the context message (see [TEST_SET.md](TEST_SET.md)).
- **32 cases is a small set.** One case is 3.1 percentage points of math correctness.

## Post-fix LLM sample, 24 cases, 2026-11-29, commit 6dac08a

Live app https://pagarsaathi.up.railway.app running commit 6dac08a (v1.5, which includes the four bug fixes from 7a60649). Corpus [`eval/corpus_postfix_sample.json`](eval/corpus_postfix_sample.json): 3 cases per class from `test_corpus.json`, with F5, D2, G12 and G14 included. Client timeout 15 s (`LIVE_TIMEOUT=15`). Run once, 1740.8 s, 147 turns, all from the LLM (0 fallback, 0 rules), 0 timeouts.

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
