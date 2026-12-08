Repository: github.com/anshaiml369/pagarsaathi (branch main, tag v1.2-submission)
Live app: https://pagarsaathi.up.railway.app
Testing report generated: 2026-11-29, code under test: a commit between `v1.1-submission` and `v1.2-submission`

# PagarSaathi: testing report

> **Superseded reports were merged into this file on 2026-11-30. Earlier per-phase reports are in git history at tag `v1.9-submission`.**
> Merged here: `NIGHT_REPORT.md` (Appendix: night report, phases 27–32) and the live results of the v1.9 verification report (section 11).
> Merged elsewhere: `LIVE_CORPUS_REPORT.md` → EVALUATION.md Appendix A; `DESIGN.md` → ARCHITECTURE.md "Visual design spec".

This report is for independent checking. It covers every test run on PagarSaathi and gives the commands to reproduce each one. Raw outputs are pasted as the tools printed them.

- **Repository:** github.com/anshaiml369/pagarsaathi, branch `main`
- **Code under test:** the commit tagged `v1.1-submission`
- **Live app:** https://pagarsaathi.up.railway.app, deployed from `main` by Railway
- **Report generated:** 2026-11-29

## 0. What the product does, so the tests make sense

A daily-wage worker speaks with Wispr Flow (speech-to-text on the device); the app receives text. The agent asks for four numbers: days worked, daily rate, advance taken, and payments received. It then reads them back, and on "haan" Python calculates:

**outstanding = days × rate − advance − payments**

Workers rarely give a day count. They say "kuch 5-6 mahine, hafte mein 5 din". The LLM, or the built-in rules when there is no key, only tags these phrases as *observations*. Python (`derive.py`) turns them into a number:

**6 months × 4.33 weeks × 5 days ≈ 130 days**

It says the assumption out loud and asks the worker to confirm. (Since 8 December 2026 this is a fallback assumption: the app first asks for the dates and the months and counts them on the calendar; 4.33 weeks is used only after two "pata nahi". This report describes the runs before that change.) The LLM never does arithmetic.

**The reference case (A1):**
- 5-6 months, 5 days a week, ₹700 a day, no advance, ₹90,300 received.
- 130 × 700 = 91,000; 91,000 − 0 − 90,300 = **₹700 outstanding**.

## 1. How to reproduce

```bash
git clone https://github.com/anshaiml369/pagarsaathi && cd pagarsaathi
pip3 install -r requirements.txt -r requirements-dev.txt
python3 -m pytest                                   # unit tests
python3 evaluate.py --corpus test_corpus.json       # 115-case corpus, rules path
python3 evaluate.py --corpus test_corpus_holdout.json
python3 evaluate.py                                 # original 32-case set
python3 evaluate.py --corpus test_corpus.json v4-live   # LLM path, over HTTP to the live app (~2.5 h, paced)
curl -s https://pagarsaathi.up.railway.app/health   # live keys present?
```

- None of these commands needs an API key. The corpus and the 32-case set run on the rules path, without an LLM.
- The live conversations in section 6 were sent over HTTP to `POST /turn` on the live app, where the LLM path is active.

## 2. Unit tests

```
......................                                                   [100%]
171 passed in 1.26s
```

Tests per file:

```
  32 tests/test_audit_and_more.py
  28 tests/test_conversation.py
  17 tests/test_derive.py
  43 tests/test_llm_path.py
  40 tests/test_observations.py
  11 tests/test_wage_math.py
```

## 3. Scripted corpus: 115 cases, 8 classes

`test_corpus.json`, described in `TEST_CORPUS.md`.

**The classes:**
- A: period, not a day count
- B: rate period
- C: deductions and non-cash pay
- D: advance ambiguity
- E: context and emotion
- F: corrections
- G: number formats
- H: dispute and legal

**How it is run.** Each case is a scripted worker. A case passes only if all three hold:
1. the outstanding amount equals the expected amount, which was worked out by hand from the worker's words;
2. the required phrases appear in the agent's lines;
3. no agent line repeats either of the two before it.

**Backends compared.** `v3-before` is the code before the derivation layer, frozen in `legacy/v3_current.py`. `v4` is the current code.

Raw output:

```
v3-before: 115 cases in 0.1s; failed 68: A1, A2, A3, A4, A5, A6, A7, A8, A9, A10, A11, A12, A13, A14, A15, B1, B2, B3, B4, B6, B7, B8, B9, B10, B12, B13, B14, B15, C1, C2, C3, C5, C6, C8, C10, C11, C13, C14, D1, D2, D3, D4, D8, D11, E2, E4, E5, E6, E8, F1, F2, F3, F4, F5, F6, F7, F8, F10, F11, F15, G13, G14, G15, H1, H2, H5, H6, H14; HARD FAIL: A1
v4: 115 cases in 0.1s; failed 0: none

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
```

### The reference conversation (A1), both backends, verbatim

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

## 4. Held-out set: 20 cases

`test_corpus_holdout.json`, cases X1–X20, written in new wording **after** the corpus fixes.

- **Run 1 (untuned, the honest held-out number):** v4 passed **95.0%**. 19 of 20 passed; X12 failed because a private loan was counted as an advance. File: `eval/results/holdout_run1.txt`.
- **Later runs are no longer held out.** Code was changed after seeing failures on this set: the X12 fix, and new context phrases taken from X13, X14, X19 and X20.

Current run:

```
v3-before: 20 cases in 0.0s; failed 10: X1, X2, X3, X4, X5, X6, X7, X8, X9, X12
v4: 20 cases in 0.0s; failed 0: none

| Metric | v3-before | v4 |
|---|---|---|
| Passed (all checks) (%) | 50.0 | 100.0 |
| Task completion (%) | 90.0 | 100.0 |
| Correct outstanding (%) | 50.0 | 100.0 |
| Verbatim repetition rate (% of agent lines) | 0.0 | 0.0 |
| Avg worker turns (completed cases) | 5.78 | 6.1 |
| Re-asks per slot | 0.138 | 0.075 |
| Context acknowledged (% of context turns) | 20.0 | 100.0 |
| Irritation proxy (re-asks + unresolved conflicts per completed case) | 0.17 | 0.3 |
| Same, over all cases (unfinished ones included) | 0.55 | 0.3 |
| Context turns measured | 5 | 5 |
| Turns: LLM / fallback / rules | 0 / 0 / 114 | 0 / 0 / 122 |

| Class | v3-before | v4 |
|---|---|---|
| A | 0/4 | 4/4 |
| B | 0/3 | 3/3 |
| C | 1/3 | 3/3 |
| D | 1/2 | 2/2 |
| E | 2/2 | 2/2 |
| F | 2/2 | 2/2 |
| G | 2/2 | 2/2 |
| H | 2/2 | 2/2 |
```

## 5. Original 32-case set

This compares the three older versions (v1 state machine, v2, and v3 with no keys), on the rules or fallback path.

```
v1: 32 cases in 0.0s; wrong or no result: B1, B2, C1, C2, G1, G2, I2, L1, L2, M1, M2, N1, N2, O1, O2
v2: 32 cases in 0.0s; wrong or no result: C2, G1, G2, I2, N1, N2, O1, O2
v3-fallback: 32 cases in 0.0s; wrong or no result: none

| Metric | v1 | v2 | v3-fallback |
|---|---|---|---|
| Slot accuracy (%) | 64.1 | 86.7 | 100.0 |
| Math correctness (%) | 53.1 | 75.0 | 100.0 |
| Completed to a result (%) | 68.8 | 90.6 | 100.0 |
| Verbatim repetition rate (% of agent lines) | 0.6 | 0.0 | 0.0 |
| Cases with any repeat | 1 | 0 | 0 |
| Avg worker turns to result | 6.64 | 5.83 | 5.75 |
| Bundled-input success (%) | 0.0 | 85.7 | 100.0 |
| Context acknowledgement (%) | 0.0 | 0.0 | 83.3 |
| Turns: LLM / fallback / rules | 0 / 0 / 174 | 0 / 0 / 181 | 0 / 184 / 0 |
```

## 6. Live tests on the deployed app (LLM path)

These were sent over HTTP to https://pagarsaathi.up.railway.app/turn.
- `[llm/...]` means an LLM wrote that line's text. `[rules]` means Python wrote it. Each label also gives the agent's action.
- A `formula:` line is Python's derivation for the proposed number.
- The worker "haan" turns are scripted.
- Timings in brackets are seconds per turn, from the client.

**Mic behaviour on live:** no mic is shown. The app has no microphone or recording code, and `stt` is `false` by design. The input is a text box captioned "Wispr Flow se bolein (Mac: Fn do baar · iPhone: keyboard mein mic)". Verified on 2026-11-29 (`screenshots/phase27_live_input_390.jpg`).

**Health at the time of testing:**

```
{"key_set":true,"llm":true,"llm_provider":"openai","missing":[],"mode":"live","status":"ok","stt":false,"voice":true}
```

### 6a. Five context lines, then the A1 numbers (deployment of a commit between `v1.0-submission` and `v1.1-submission`), and the "shikayat" re-run (deployment of a commit between `v1.0-submission` and `v1.1-submission`)

**Gate:** each context line is acknowledged before the next question, and the run reaches ₹700. **Result:** 5/5 acknowledged, and 5/5 reached ₹700.

```
# Live context + derivation, run 2 (raw output of the test script; LLM path on https://pagarsaathi.up.railway.app)

## 21a: five context lines, Railway deployment of a commit between `v1.0-submission` and `v1.1-submission` (code = a commit between `v1.0-submission` and `v1.1-submission`)
=== 'mujhe darr lag raha hai'  first-reply: statement before question=True, ack marker=True; outstanding=700
W: (opening)
   A [rules/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: mujhe darr lag raha hai
   A [llm/acknowledge_context] Aapka darr samajh sakta hoon. Aapka paisa milne mein dikkat ho rahi hai kya? Kitne din kaam kiya tha aapne?
W: kuch 5-6 mahine
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: maine kareeb har hafte ke paanch din
   A [llm/confirm_derived] 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: Hafte mein 7 din mein se 5 din kaam kiye. 5 din
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700
   A [llm/ask_slot] 700 rupaye rozana the, samajh gaya. Ab bataiye, aapko kitna advance mila tha?
W: advance nahi mila
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab tak aapko kitna payment mila hai?
W: nabbe hazaar teen sau mile
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
=== 'kya yeh sarkari app hai'  first-reply: statement before question=True, ack marker=True; outstanding=700
W: (opening)
   A [rules/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: kya yeh sarkari app hai
   A [llm/acknowledge_context] Nahi, yeh sarkari app nahi hai. Aapka jo bhi kaam ka paisa baaki hai, usme madad karne ke liye yahan hoon. Aapne kitne din kaam kiya tha?
W: kuch 5-6 mahine
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: maine kareeb har hafte ke paanch din
   A [llm/confirm_derived] 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: Hafte mein 7 din mein se 5 din kaam kiye. 5 din
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700
   A [llm/ask_slot] Achha, roz 700 rupaye the. Ab aapne kitna advance ya pehle paise liye the?
W: advance nahi mila
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab tak aapko kitne paise mile hain kaam ke liye?
W: nabbe hazaar teen sau mile
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
=== 'shikayat karni hai'  first-reply: statement before question=True, ack marker=False; outstanding=700
W: (opening)
   A [rules/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: shikayat karni hai
   A [llm/follow_up] Ji, aapki shikayat samajh mein aayi. Kya aap bata sakte hain ki aapne kitne din kaam kiya tha?
W: kuch 5-6 mahine
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: maine kareeb har hafte ke paanch din
   A [llm/confirm_derived] 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: Hafte mein 7 din mein se 5 din kaam kiye. 5 din
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700
   A [llm/ask_slot] Achha, roz 700 rupaye the. Ab bataiye, aapko kitna advance mila tha?
W: advance nahi mila
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab bataiye, aapko ab tak kitna payment mila hai?
W: nabbe hazaar teen sau mile
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
=== 'thekedar bhaag gaya'  first-reply: statement before question=True, ack marker=True; outstanding=700
W: (opening)
   A [rules/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: thekedar bhaag gaya
   A [llm/acknowledge_context] Thekedar gayab ho to bhi pakka hisaab aur shikayat ka draft kaam aayega. Ab bataiye, jis kaam ka paisa baaki hai, usmein aapne kitne din kaam kiya tha?
W: kuch 5-6 mahine
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: maine kareeb har hafte ke paanch din
   A [llm/confirm_derived] 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: Hafte mein 7 din mein se 5 din kaam kiye. 5 din
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700
   A [llm/ask_slot] Roz 700 rupaye the, samajh gaya. Ab bataiye, aapko kitna advance mila tha ya nahi mila?
W: advance nahi mila
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab bataiye, ab tak kitna payment mila hai?
W: nabbe hazaar teen sau mile
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
=== 'phone band hai'  first-reply: statement before question=True, ack marker=True; outstanding=700
W: (opening)
   A [rules/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: phone band hai
   A [llm/handle_off_topic] Phone band hone se pareshaani samajh sakta hoon. Aapka kitne din kaam hua tha uss period mein?
W: kuch 5-6 mahine
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: maine kareeb har hafte ke paanch din
   A [llm/confirm_derived] 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: Hafte mein 7 din mein se 5 din kaam kiye. 5 din
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700
   A [llm/ask_slot] Achha, roz 700 rupaye the. Ab bataiye, aapko kitna advance mila tha?
W: advance nahi mila
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab mujhe bataiye, aapko kitna payment mila hai ab tak?
W: nabbe hazaar teen sau mile
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?

## 21a re-run: 'shikayat karni hai', Railway deployment of a commit between `v1.0-submission` and `v1.1-submission`
=== 'shikayat karni hai'  first-reply: statement before question=True, ack marker=True; outstanding=700
W: (opening)
   A [rules/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: shikayat karni hai
   A [llm/follow_up] Pehle pakka hisaab banate hain; usi se shikayat ka draft banega. Pehle yeh batayein ki aapne kitne din kaam kiya tha jiski mazdoori baaki hai?
W: kuch 5-6 mahine
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: maine kareeb har hafte ke paanch din
   A [llm/confirm_derived] 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: Hafte mein 7 din mein se 5 din kaam kiye. 5 din
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700
   A [llm/ask_slot] Roz 700 rupaye the, samajh gaya. Aapko kitna advance mila tha kaam ke dauran ya pehle?
W: advance nahi mila
   A [llm/ask_slot] Advance nahi mila, samajh gaya. Ab tak aapko kitna payment mila hai poore kaam ke liye?
W: nabbe hazaar teen sau mile
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?

## 21b: context + derivation in one line, Railway deployment of a commit between `v1.0-submission` and `v1.1-submission`
=== 'thekedar bhaag gaya, 5-6 mahine hafte mein 5 din kaam kiya, roz 700, advance nahi, 90,300 mila'  first-reply: statement before question=True, ack marker=True; outstanding=700
W: (opening)
   A [rules/None] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: thekedar bhaag gaya, 5-6 mahine hafte mein 5 din kaam kiya, roz 700, advance nahi, 90,300 mila
   A [llm/confirm_derived] Dara mat, hum sirf hisaab nikal rahe hain. 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: haan
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz 700. Advance 0. Mile 90300. Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
```

### 6b. Early "haan" to the 156-day estimate, then the weekly frequency (deployment of a commit between `v1.0-submission` and `v1.1-submission`)

This tests the bug fixed in a commit between `v1.0-submission` and `v1.1-submission`. Before the fix, this run ended at ₹18,900.

```
W: (opening)
   A [rules] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: meri pagar badhao.
   A [llm/acknowledge_context] Pagar badhwane se pehle, jo baaki hai uska hisaab pakka karte hain. Abhi ke liye, bataiye ki kitne din kaam kiya hai jiski payment baaki hai?
W: kuch 5-6 mahine
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: haan
   A [llm/python_confirmed_derived] Theek hai, 156 din. Roz ki mazdoori kitni tay hui thi?
W: maine kareeb har hafte ke paanch din
   A [llm/confirm_derived] Pehle 156 din likhe the. 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: haan
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700
   A [llm/ask_slot] Achha, roz 700 rupaye the. Ab bataiye, aapko kitna advance mila tha?
W: advance nahi mila
   A [llm/ask_slot] Theek hai, aapko koi advance nahi mila. Ab bataiye, ab tak kitna payment mila hai?
W: nabbe hazaar teen sau mile
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
outstanding = 700
```

### 6c. A resent line while a number waits, and the combined line (deployment of a commit between `v1.0-submission` and `v1.1-submission`)

This tests the bugs fixed in a commit between `v1.0-submission` and `v1.1-submission`:
- Before the fix, a resent "kuch 5-6 mahine" counted as a "haan" to 156 days.
- Before the fix, "thekedar bhaag gaya" got the threat line "Dara mat…".

```
# Live, deployment of a commit between `v1.0-submission` and `v1.1-submission`, LLM path, no retries. An earlier attempt timed out on the final 'haan' (network); this is the full re-run.
=== resent line
W: (opening)
   A [rules] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: meri pagar badhao.  (6.5s)
   A [llm/acknowledge_context] Pagar badhwane se pehle, jo baaki hai uska hisaab pakka karte hain. Abhi ke liye, bataiye ki kitne din kaam kiya hai jiski payment baaki hai?
W: kuch 5-6 mahine  (2.5s)
   A [llm/confirm_derived] 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?
   formula: 5-6 mo (6 used) × 26 d/mo ≈ 156
W: kuch 5-6 mahine  (3.0s)
   A [llm/confirm_derived] Haan ya nahi boliye: kareeb 156 din, sahi hai?
W: maine kareeb har hafte ke paanch din  (2.5s)
   A [llm/confirm_derived] 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: haan  (2.5s)
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi?
W: roz 700  (4.9s)
   A [llm/ask_slot] Achha, roz 700 rupaye. Ab bataiye, aapko advance mila tha ya nahi?
W: advance nahi mila  (5.4s)
   A [llm/ask_slot] Theek hai, advance nahi mila. Ab batayein, aapko ab tak kitne paise mile hain is kaam ke liye?
W: nabbe hazaar teen sau mile  (2.6s)
   A [llm/ask_slot] Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan  (2.5s)
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
outstanding = 700
=== combined 21b
W: (opening)
   A [rules] Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
W: thekedar bhaag gaya, 5-6 mahine hafte mein 5 din kaam kiya, roz 700, advance nahi, 90,300 mila  (9.4s)
   A [llm/confirm_derived] Thekedar gayab ho to bhi pakka hisaab aur shikayat ka draft kaam aayega. 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?
   formula: 5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130
W: haan  (7.4s)
   A [llm/python_confirmed_derived] Theek hai, 130 din. Roz 700. Advance 0. Mile 90300. Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? Overtime ya katauti thi to woh bhi bataiye.
W: haan  (2.2s)
   A [llm/None] Kul kamaai ikyaanave hazaar. Advance shunya, ab tak mila nabbe hazaar teen sau, kul mila nabbe hazaar teen sau. Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?
outstanding = 700
```

## 7. Summary table

| Test | Result |
|---|---|
| Unit tests | 171 passed |
| Corpus, v4 (rules path) | 115/115 (100%). v3-before: 40.9% |
| Corpus, v4, LLM path over the live app | 96/115 (83.5%). 10 timeouts, 1 redeploy artifact, 4 wording checks, 4 real bugs (F5 wrong amount; D2, G12, G14 at the advance question) |
| Post-fix sample, v4, LLM path over the live app, 24 cases (3 per class) | 20/24; 24/24 correct outstanding; F5, D2, G12, G14 pass; 4 wording checks missed |
| The four LLM-path bugs, re-run live after the fix (a commit between `v1.1-submission` and `v1.2-submission`) | 4/4 pass (F5 ₹3,000, D2 ₹1,200, G12 ₹1,200, G14 ₹4,000) |
| Held-out, first untuned run | 19/20 (95%) |
| Held-out, current (tuned) | 20/20 |
| Original 32-case set, v3-fallback | 32/32 correct results |
| Live: 5 context lines | 5/5 acknowledged, 5/5 reach ₹700 |
| Live: combined context + numbers line | ₹700 after confirming the derived 130 days |
| Live: early "haan", then frequency | ₹700 (was ₹18,900 before the fix) |
| Live: resent line | Re-asks yes/no and does not confirm; ₹700 |

## 8. Known limits: what these tests do NOT show

- **The rules path is the guarantee.** If the LLM fails or is absent, Python takes over and still completes the case to a correct outstanding. The LLM improves the experience; it does not carry the arithmetic.
- **The worker is scripted.** No real worker has used the app. The corpus answers do not adapt to unexpected questions.
- **LLM path on the full corpus: 83.5% (96/115), run once over the live app on 2026-11-29.** Of the 19 failures: 10 were client timeouts (no reply within 10 s), 1 was a session reset by a redeploy during the run, 4 were acknowledgement-wording checks (all with the right amount), and **4 are real LLM-path bugs**. F5 is a wrong amount (₹2,000 instead of ₹3,000) after a rate correction said out of turn. D2, G12 and G14 handle "alag udhaar", "nahi" and "nil" badly at the advance question. Of the 101 cases that completed, 100 had the correct outstanding. Details: EVALUATION.md, "LLM path on the 115-case corpus". **Fixed after that run in a commit between `v1.1-submission` and `v1.2-submission`.** The four cases were re-run live once each and all passed (`eval/results/live_fix_four.txt`). In G12 and G14 the LLM got it right by itself that time; local tests replay the original failures. The full 115-case LLM run was measured before the four bug fixes at 96/115. A post-fix stratified 24-case sample scored 20/24 on 2026-11-29. The rules path is 115/115 and is the guarantee.
- **One run per live scenario.** LLM output is not deterministic, so these runs show the path works, not how often it fails. The wording of LLM lines varies between runs. The derived numbers, the read-back and the result are Python's and did not vary.
- **The expected answers were written by the same team that wrote the code.** They follow stated fallback assumptions: 26 working days a month, 4.33 weeks a month, and 6 days a week when not stated.
- **Context acknowledgement on the corpus is 95.8%**, which is 23 of 24 context turns. It is measured by keyword markers, not by judging meaning.
- **Irritation proxy: one more question per completed case, on purpose.** v4 asks one more question per completed case (0.34 vs 0.24) because it confirms the derived number before calculating. It completes 100% of cases instead of 82.6% and gets the outstanding right 100% of the time instead of 53.9%. One extra confirmation is cheaper than a wrong ₹700. Counted over all cases, including unfinished ones, v4's irritation proxy is lower than v3-before's (0.34 vs 0.68).
- **The held-out set is small (20), and only run 1 is truly held out.**
- **One live attempt timed out.** On 2026-11-29 the final "haan" of a run timed out on the network. The run was repeated from the start instead of resending the line, because a resend could count as a confirmation. The repeat is the one in 6c.
- **Latency.** Live LLM turns took about 2–9 s each in these runs.

## 9. Questions a verifier could check

1. Does `derive.py` compute 130 from "5-6 months, 5 days/week" with the stated fallback assumption, when the worker cannot give dates? (6 × 4.33 × 5 = 129.9, rounded to 130.)
2. Is any amount stored that the worker never said? See `_valid_llm_observations` and `backstop` in `conversation.py`.
3. Do the live transcripts show Python's derived numbers being confirmed *before* they are used?
4. Does the corpus's expected outstanding amount match the worker's words, for a sample of cases in `test_corpus.json`?

## 10. Targeted fixes (v1.9)

Only the tests that touch the changed files were run for this change (no corpus or held-out run).

- **Language lock.** Hindi is held in Devanagari; the mismatch notice is its own field in the worker's script and is never spoken; a model reply that breaks the lock is re-prompted once, then replaced by a pre-written line. The WhatsApp message, the complaint draft, the status lines, the case pages and the UI strings follow the session language. Tests: `tests/test_language_lock.py` (a full session in hi, en, mr and gu, every agent line scanned; fails above 5% other-script letters, product names allowed), `tests/test_language_hold.py`.
- **Fix A, WhatsApp popup.** The wa.me link is built from the message box and opened with `window.open(url, '_blank')` on the same click. If the browser returns null, the page shows the message in a copy box and sets `window.location.href = url` in the same tick. `/actions` is sent with `keepalive`. Test: the live run below (Playwright `expect_popup`).
- **Fix B, helpline.** The old helpline number is removed from the repo; the only mention left is the required README sentence under "Helpline". The card, the complaint and the case page link India Labourline 1800-833-9020 (`tel:18008339020`, captioned "India Labourline (toll-free)" in the session language).
- **Fix C, hash in the draft.** The case is sealed (canonical JSON + sha256) when the worker confirms the numbers, and again after an edit. Every `/actions` call uses that seal, so the message, the draft and the saved row carry the same hash. Without save the draft ends with the "Unsaved draft" line. The draft is rendered from `templates/complaint.md`. Tests: `tests/test_complaint_draft.py` (i) without save: hash + unsaved line; (ii) all three: draft hash = saved hash; (iii) the draft matches the template line by line in all four languages; `tests/test_actions.py`.
- **A1 regression:** `tests/test_a1_regression.py` (130 days, ₹700).
- **Live evidence:** `evidence/v1.9_live_smoke.json` (English overtime conversation, all three actions, /cases, /case/<ref>, the complaint draft, the popup URL).

## 11. Live results after v1.9 (merged from the v1.9 verification report)

Played on https://pagarsaathi.up.railway.app with `scripts/smoke_actions.py` (Playwright, headless Chromium). Failures are listed with the passes.

| Run | Deployment | Result | Evidence |
|---|---|---|---|
| English overtime (4 days, ₹5,000/week, 7 h × ₹500, ₹3,000 advance + ₹3,000 received) | a commit between `v1.7-submission` and `v1.9-submission` | FAIL ×2: stuck at ASK_DAYS; language-lock re-prompts used up the agent's steps | `evidence/v1.9_live_overtime_attempt2.json` |
| same | a commit between `v1.7-submission` and `v1.9-submission` (lock re-prompt gets one bonus step) | ₹832, PS-2026-0003, all turns on the agent path | `evidence/v1.9_live_overtime_c761f7d.json` |
| On-camera compound (6 days, ₹5,000/week, 7 h × ₹500, ₹3,000 advance only) | a commit between `v1.7-submission` and `v1.9-submission` | FAIL: ₹2,498 (one ₹3,000 stored as advance and payment) | `evidence/night/n4_live_compound_attempt1_766fb11.json` |
| same, words "I took ₹3,000 advance. I got nothing else." | a commit between `v1.7-submission` and `v1.9-submission` (advance/payment guard in agent.py) | ₹5,498, PS-2026-0005, all three actions, WhatsApp popup opened, case hash d670c86aea05ecee on message and case page | `evidence/night/n4_live_compound.json` |
| A1 English, rules path, no save | a commit between `v1.7-submission` and `v1.9-submission` | ₹700; draft carries `Case hash: bbf62a6dc99ecc27` and the "Unsaved draft" line | `evidence/night/n4_unsaved_draft_live.txt` |

- The worker's words also changed between the two compound runs, so the ₹5,498 run does not isolate the guard; `tests/test_advance_only.py` does.
- The WhatsApp popup opened under Playwright `expect_popup()` on every run above that reached the checklist (`popup_blocked_by_automation=false`); only headless Chromium was tested.

## Appendix: night report, phases 27–32 (merged from NIGHT_REPORT.md)

Merged unchanged; it describes the build at a commit between `v1.1-submission` and `v1.2-submission` and is historical.

### Night report (Phases 27–32)

Live: https://pagarsaathi.up.railway.app · code under test: a commit between `v1.1-submission` and `v1.2-submission` · tag `v1.2-submission` (`v1.1-submission` kept)

| Phase | Result | Evidence |
|---|---|---|
| 27 No mic that looks broken | **PASS** | `screenshots/phase27_live_input_390.jpg`; README "How voice works" |
| 28 LLM path on the 115-case corpus | **PASS**: measured, 83.5% | EVALUATION.md "LLM path on the 115-case corpus"; `eval/results/corpus_v4-live_summary.txt` |
| 29 Irritation proxy reframed (docs only) | **PASS** | a commit between `v1.1-submission` and `v1.2-submission`: PITCH_DECK.md + TESTING_REPORT.md only |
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

**Fixed after this report (a commit between `v1.1-submission` and `v1.2-submission`):** the four LLM-path bugs F5, D2, G12 and G14. Re-run live, 4/4 pass (`eval/results/live_fix_four.txt`); 171 tests pass. The 115-case LLM-path number (83.5%) was not re-measured. `v1.2-submission` still points at a commit between `v1.1-submission` and `v1.2-submission`, before this fix.

**Still unresolved:** record the video and add its YouTube link to the README.
