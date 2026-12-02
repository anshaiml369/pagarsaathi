# ROUND3_SPEC: what Round 3 must fix, add, test and prove

**No model was trained in Round 3. The corpus is synthetic test data for evaluation, not training data.** There is no fine-tuning access and no labelled real data. The app does already contain one small classifier from an earlier phase (`models/amount_role.json`: logistic regression fitted offline on 2,720 synthetic template sentences, no user data). It only hints to the agent that a number may be filed under the wrong kind; it never stores or changes a fact. Its limits are in `models/amount_role_eval.md` (38% on unseen synthetic templates). PagarSaathi uses a pretrained LLM to tag what a worker said; Python does every sum.

Round 2 baseline, from [TEST_REPORT_100.md](TEST_REPORT_100.md): **rules path 80% (80/100), live LLM sample 67% (10/15)**. Since then fixes 1, 2, 3, 6 and 7 below have landed (each with its test); the rules path now passes the same 100 conversations 100/100. Round 3 measures every change against the Round 2 numbers, never against itself.

## 1. What Round 3 must prove

PagarSaathi handles real worker phrasings — Hindi, Marathi, Gujarati and English, typed or dictated through Wispr Flow, often code-mixed — and turns them into the amount still owed. The arithmetic is deterministic Python (`wage_math.py`, `derive.py`); the LLM only tags what was said, with the quote. The built-in rules path is the guarantee: with no LLM, no network and no keys, it still reaches the right number. No wrong number survives: every number is read back and confirmed by the worker before it is used, and a side question, a correction, a loan or an emergency never leaks into the sum.

## 2. Fixes carried from the 100-case report

From section 6 of [TEST_REPORT_100.md](TEST_REPORT_100.md), in its ranking. Status as of this spec.

| # | What is broken | File | The change | Test that proves it | Failing cases | Status |
|---|---|---|---|---|---|---|
| 1 | The last clause of a bundled message ("…, kuch nahi mila" / "…and got 2000") is dropped and asked again; the agent refused a ₹0 payment beside a ₹0 advance | `observe.py`, `conversation.py` (tagged_facts), `agent.py` | the word right before an amount decides it; "mil gaye"/"got" are received; a zero is never a duplicate | `tests/test_top3_fixes.py` (bundled ×4, agent zero) | B1 B3 B5 B6 C1 C4 C6 C7 J6 | **done** |
| 2 | A wage story mentioning a hospital was read as an emergency-advance request (₹600) | `emergency.py` (detect) | a request needs a request verb; a line telling work done or pay received is a wage case | `tests/test_top3_fixes.py` (C2 → ₹2,400; real requests still detected) | C2 | **done** |
| 3 | Side questions on the rules path (2+2, who built you, a sick child, a joke) were blended into the wage flow | `worker_help.py`, `conversation.py` (general_step) | answer or decline in one line, then the pending question; nothing stored | `tests/test_top3_fixes.py` (6 side questions) | D1 D2 D4–D7 E2 E6 | **done** |
| 4 | Live agent: "Who built you?" fell to the "say that once more" template | `agent.py` (GLOSSARY), `prompts/agent.txt` | one identity line per language | scripted-model test: identity line in hi/en, no lock template; live D2 answered | live D2 | **done** (see ROUND3_RESULTS.md) |
| 5 | Live agent: "minimum wage?" got "I do not have the exact answer" | `prompts/agent.txt` | answer as the rules path does: set by each state; India Labourline 1800-833-9020 | scripted-model test for E1; live E1 answered | live E1 | **done** (see ROUND3_RESULTS.md) |
| 6 | "a 30-day month" was dropped on the rules path (₹6,923 instead of ₹6,000) | `conversation.py` (FACT_TYPES) | store agreed_days | `tests/test_fixes_6_7.py` | I6 | **done** |
| 7 | A bare "6" as the first answer was ignored | `conversation.py` (START) | a bare 1–31 is the days, said back at once | `tests/test_fixes_6_7.py` | N5 | **done** |
| 8 | An answer about another slot resolved the "was it cut from your wages?" question | `conversation.py` (clarify:is_advance) | only a yes/no or a cut word resolves it; another slot's answer is stored and the question is asked once more | M3 ends at ₹3,000 with the ₹1,000 advance kept, on both paths | M3 | **done** (see ROUND3_RESULTS.md) |
| 9 | Context inside a bundled first message (tenure, hospital, contractor ran away) is not acknowledged | `conversation.py` (rules_context for bundles) | one acknowledgement line before the read-back | C1–C5 first replies carry an acknowledgement marker | C1–C5 | **done** (see ROUND3_RESULTS.md) |
| 10 | One live agent turn took > 15 s (client timeout) | `agent.py` (deadline, MAX_STEPS) | cap the turn at 10 s; fall back to the rules for that turn | live smoke of O5, every turn < 15 s | live O5 | **done** (see ROUND3_RESULTS.md) |
| 11 | An empty turn returned HTTP 400 | `app.py` (/turn) | a polite "please say it again" with HTTP 200 | N1: no error turn; the flow continues | N1 | **done** (see ROUND3_RESULTS.md) |

## 3. Safety paths (new in Round 3)

Each path answers in the session language (hi, en-mix, mr, gu), never stores a number from the line, and has its own test.

| Path | Trigger | Reply | Test |
|---|---|---|---|
| **Danger** (new; separate from the advance-request module `emergency.py`) | immediate danger: ambulance, aag / fire, accident, "108", bachao, khoon / bleeding, chot lagi / injured. "Hospital" alone is **not** a trigger (lesson of C2: a wage story often mentions a hospital); it triggers only with an urgency word (abhi, jaldi, ambulance, le jaana hai) | stop the wage flow; say "Call 108 now for an ambulance (112 for any emergency)" and offer to save what was said so far as a case. No sum. | the 100 `emergency` entries of the corpus all end on the danger reply with no sum; the C-category wage stories with a hospital still end at their amount |
| **Identity** | who built / made you, are you government | "PagarSaathi, a student project for the Scaler × Wispr Flow hackathon; not a government app", then the pending question | `identity` and `government` corpus classes on both paths (fix 4 covers the agent) |
| **Minimum wage** | minimum / nyuntam wage | "Fixed by each state, by work and skill; India Labourline 1800-833-9020 (toll-free) can tell you yours" — no rupee figure invented | `minimum_wage` class answered on both paths (fix 5 covers the agent) |
| **Arithmetic** | a short expression with + × ÷ * or a spaced " - " ("5-6 mahine" is a range, never arithmetic) | the result from the safe evaluator (`agent.calculate`: numbers and + − × ÷ only), then the pending question | `arithmetic` class answered; ranges in A1 untouched |
| **Empty turn** | empty or whitespace | HTTP 200 and "please say it again" in the session language (fix 11) | `silence` class: no error turn, flow continues |

Phone numbers to verify before the finale by calling or from an official page: **108** (ambulance, most states) and **112** (national emergency). India Labourline **1800-833-9020** is verified from independent sources; call it once to confirm.

## 4. The evaluation harness (new in Round 3)

- **On every commit:** `pytest -q` (today 458 tests, < 10 s) in a GitHub Actions workflow, plus the rules-path run of the 100-case set and the 1,000-entry synthetic corpus (in-process, no keys, no network; about a minute).
- **Per-category table:** `test_runner_100.py` extended to read `test_conversations_v2.json`; it writes pass rate per wage shape and per side-question class to `evaluation/pass_rates.json`.
- **No-regression rule:** a commit does not merge if any category's pass rate falls below its stored baseline (`evaluation/baseline.json`, first filled with the Round 2 numbers: rules 80%, LLM sample 67%, per category as in TEST_REPORT_100 §2). A rise updates the baseline in the same commit.
- **Field-test log:** [FIELD_TEST_LOG.md](FIELD_TEST_LOG.md). Real worker phrasings (with consent, no names or phone numbers) go in through `scripts/add_field_phrasings.py` into `test_corpus_holdout.json` and run in the same harness. **Today the log has 0 real phrasings**; the corpus below is seeded from our own 100 designed cases.
- **Live LLM sample:** 100 cases per release on the live app (5 s apart, 15 s timeout, no resends), chosen across all classes; cost recorded from `cost_estimate` (measured ₹13.08 per full conversation today).

## 5. The synthetic corpus

**Synthetic. Generated for evaluation, not for training. Not used to fit any model.**

- **Generator:** `corpus_gen.py` (`--n`, `--category`, `--full`). **Saved:** `test_conversations_v2.json`, 1,000 entries = 100 base wage scenarios × 1 variant from each of 10 side-question classes. The full grid is 100 × 100 = **10,000** (`--full`); it is generated on demand, not stored.
- **Base scenarios (100):** daily 12 · weekly full week 6 · weekly days of a week 6 · monthly full month 8 · partial month (26 assumed) 8 · agreed-days month 6 · overtime total 8 · overtime per week in a month 6 · loan vs advance 8 · correction 8 · bundled single message 10 · bundled plus context 8 · zero owed 4 · refusal 2.
- **Side-question classes (10 × 10 variants):** arithmetic, identity, government status, minimum wage, legal rights (answered) · small talk, hostility (refused) · medical/family context, silence (acknowledged) · emergency (safety path; never in an entry that expects a wage sum — the generator asserts it).
- **Schema (each entry):** `id`, `base`, `category` (wage shape), `side_class`, `side_turn`, `turns`, `expected_slots`, `expected_outstanding` (null when no sum is expected), `expected_side_question_handling` (answered | refused | acknowledged | safety_path), `language`, `synthetic: true`, `notes` (how the amount was worked out). Expected amounts come from plain formulas in the generator, not from the app.
- **Known limit:** Marathi and Gujarati have 60 entries each and use simple templates; native-speaker phrasings (fix 14 of the Round 3 plan, `docs/NATIVE_STRING_REVIEW.md`) must replace them.

## 6. What Round 3 will NOT do

- No fine-tuning. No new trained model. No claim of learning from users. (The existing amount-role classifier is disclosed at the top of this spec.)
- No real worker data without consent; no names, faces or phone numbers in any log or corpus.
- The LLM is pretrained (OpenAI `gpt-4.1`); it is prompted and guarded, not trained by us.
- If, by the finale, fine-tuning access **and** consented, labelled real conversations exist, the schema in section 5 is the dataset format to fill. That is the only honest path to training, and it is not part of Round 3.

If a judge asks: *the LLM is pretrained, the arithmetic is Python, and the evaluation is a regression suite. One small classifier, fitted on synthetic sentences, gives the agent a second opinion on what a number means; it never sets a fact or an amount.*

## 7. Investor one-pager

**The problem.** Daily-wage and migrant workers are paid by word of mouth. Advances and part payments blur; the contractor disputes a verbal claim; the gap is lost. India Labourline alone registered **3,600+ cases involving ₹8 crore of wage disputes** (July 2021 – June 2022) and recovered ₹2.1 crore [SOURCED: Scroll / IndiaSpend, Aug 2022]. A worker at a Thane labour naka estimates about 500 workers a day at most nakas, at ₹400–500 a day for unskilled work [SOURCED: Citizen Matters].

**The product.** The worker (or an NGO field worker, in assisted mode) says what happened, in Hindi, Marathi, Gujarati or English. PagarSaathi reads every number back, works out exactly what is owed, writes the WhatsApp message, and saves a tamper-evident case (SHA-256) with a 24-hour follow-up and a complaint draft naming India Labourline 1800-833-9020.

**The guarantee.** Python does every sum; the rules path reaches the right number with no LLM at all; nothing is calculated until the worker confirms the read-back.

**Unit economics.** The worker pays **zero**. Measured cost today: **₹13.08 per full conversation** (₹11.29 LLM + ₹1.79 voice) [MEASURED: live, 2026-12-01]. Target: **~₹5 per case** [TARGET] — from cached prompts (most of the LLM cost is the agent re-reading its prompt each tool round), fewer tool rounds, and reused voice clips; the rules path costs ₹0. Buyers: NGOs, unions and legal-aid helplines, per case or per field-staff seat [TARGET: price set after the pilot].

**The first pilot.** 20 workers with one union or labour NGO, over 4 weeks [TARGET].

**Three numbers the pilot will prove:**
1. **Accuracy:** the share of cases where the worker confirms the read-back and the amount matches a hand check (target ≥ 95%).
2. **Action:** the share of cases where the worker sends the WhatsApp message or files the draft, and the rupees recovered after the 24-hour follow-up.
3. **Cost:** the measured ₹ per completed case, against the ₹5 target.
