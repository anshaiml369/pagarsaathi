# Training plan: what real training would need

A plan for after the hackathon. **Nothing in this plan has been built or trained.** PagarSaathi today uses a pretrained LLM to tag what the worker said, Python for every sum and for the rules path, and one small classifier described in §1. Every cost is marked **[ESTIMATE]**, every unsourced claim **[ASSUMPTION]**.

## 1. The honest starting point

- **No labelled dataset of real worker speech.** The test sets are written cases: a 100-case rules corpus (`test_conversations_100.json`, `test_runner_100.py`) and a 1,000-case generated corpus (`eval_runner.py`, built by `corpus_gen.py`). The rules were fixed against them, so they measure regressions, not real-world accuracy (`SCALING.md` §3).
- **Almost no real-worker data.** Eight testers (contract workers under contractors and domestic staff (maids) from the college) were tested in December 2026 at Dadar (4), Kalyan (2) and Karjat (2), on video with consent; `docs/FIELD_TEST_LOG.md` indexes the recordings. Eight conversations are a field check, not a dataset.
- **No fine-tuning endpoint and no GPU.** The app calls hosted models (`agent_llm.py`) and runs on one CPU process (`Dockerfile`).
- **The one measurement on new wording:** 19 of 38 conversations written before any run (50%) on the rules path (`SCALING.md` §3).
- **One small model already exists, and it shows the limit of synthetic data.** `amount_model.py` is a multinomial logistic regression that says what kind of number a worker said (days, rate, advance, overtime...). It was trained offline by `scripts/train_amount_model.py` on 2,720 sentences generated from 100 templates, none of them real speech. It scored 0.378 accuracy on its synthetic test set, 0.659 on 129 numbers from the team's written dialogues, and 4 of 9 on the hand-labelled lines of a real failed conversation (`models/amount_role_eval.md`). In the app it is only a second opinion: when it is at least 85% sure the agent filed a number as the wrong kind, the agent re-checks; it never stores or changes a fact (`amount_model.py`, `agent.py`). No neural or pretrained model has been trained or fine-tuned.

## 2. What a real training pipeline would need

### a. Data collection

- **Volume:** 10,000–50,000 real worker utterances **[ASSUMPTION: enough to cover 9 languages × 7 slots with a few hundred examples per language-slot pair]**.
- **Source:** field tests with workers, helpline staff and NGO field workers. Spoken answers, transcribed, in the nine languages the app offers (`language_status.json`).
- **Consent:** one spoken "yes" recorded per person before anything is kept. No names, no phone numbers, no audio kept: text only, as the app already does (`README.md`, The audit layer).
- **Schema (one row per utterance):**

| Field | Type | Example |
|---|---|---|
| `utterance` | text | "paanch-chhe mahine kaam kiya, har hafte paanch din" |
| `language` | hi, en-mix, mr, gu, bn, kn, pa, ta, te | hi |
| `days` | number or null | 130 |
| `rate` | number or null | null |
| `advance` | number or null | null |
| `payments` | number or null | null |
| `overtime_hours` | number or null | null |
| `overtime_rate` | number or null | null |
| `dispute_period` | text (e.g. "5-6 months, 5 days a week") or null | "5-6 months, 5 days a week" |
| `intent` | fact, yes, no, correction, question, action, other | fact |
| `expected_outcome` | the rupee amount owed once the conversation ends, if known | 9000 |
| `source` | field site and date, or helpline | Karjat, 2026-12-06 |
| `consent` | true / false (rows with false are dropped) | true |

### b. Annotation

- **Two annotators per row,** working independently on the slot values and the intent.
- **Disagreements** go to a third person, who decides. The reason is written down when it shows a rule (for example, "advance said twice is one advance").
- **Agreement measured** as Cohen's kappa per field, and reported. A field below 0.7 gets its guideline rewritten before more rows are labelled **[ASSUMPTION: 0.7 is a common threshold for "substantial" agreement]**.
- **Cost:** about ₹6,000–16,000 per 1,000 rows, double-annotated, plus 10–20% for the third person **[ESTIMATE: Indian freelance annotators at ₹300–500 an hour, 60–100 short rows an hour each]**. For 20,000 rows: about ₹1.3–3.8 lakh **[ESTIMATE]**.

### c. Split

- **Train 70%, validation 15%, held-out test 15%,** split by speaker, so one person's sentences never sit in both train and test.
- **The held-out test is collected and labelled by a different person from the training data.** If the same person writes both, the test measures how well the model learned that person, and the score is meaningless.
- The held-out test is locked before training starts and used once per model version.

### d. Task choice

This product needs **slot extraction** (which number is days, rate, advance, payments) and **intent classification** (fact, yes, no, correction, question), not a chat model. The architecture:

- A small fine-tuned model (400M–1B parameters) reads each worker line and returns the slots and the intent.
- The pretrained LLM still writes the reply, only when the rules and the small model can't place a line.
- Python still does every sum, and the read-back still comes before any calculation.

**Why it's cheaper:** one LLM turn costs about ₹1.60 today (`SCALING.md` §1). A model of about 0.5B parameters on a CPU or small GPU costs a fraction of a paisa per line **[ESTIMATE]**, so for the turns it handles the saving is around two orders of magnitude **[ASSUMPTION: before hosting costs, which grow with traffic]**. `SCALING.md` §4(c) already names this as a lever, with an 80% coverage target that is not a result.

### e. Model choice

| Model | Size | Licence | Fits because | Training cost |
|---|---|---|---|---|
| [XLM-RoBERTa-large](https://huggingface.co/FacebookAI/xlm-roberta-large) | 561M parameters | MIT | An encoder: token classification is the natural fit for slot tagging, and it covers the nine languages | 1–3 GPU-hours on one A100 for 20,000 rows, about ₹200–600 rented **[ESTIMATE]** |
| [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) | 494M parameters | Apache 2.0 | Generates the slots as JSON, like the LLM does today, so the code that checks it stays the same | 2–5 GPU-hours, about ₹500–1,500 **[ESTIMATE]** |
| [Gemma 3 1B (instruction-tuned)](https://huggingface.co/google/gemma-3-1b-it) | about 1.0B parameters | Gemma terms (gated: accept on Hugging Face first) | A second JSON generator to compare against Qwen | 3–6 GPU-hours with LoRA, about ₹500–1,500 **[ESTIMATE]** |

Sizes and licences were read from the Hugging Face model pages on 5 December 2026. Rental assumes $1–2 an A100-hour at $1 = ₹85 **[ESTIMATE]**. Repeat runs, evaluation and failed runs could double the total **[ASSUMPTION]**. How well each handles Marathi, Gujarati or the five newer languages in code-mixed speech is unknown until measured.

### f. Evaluation

- **Slot accuracy per field** (days, rate, advance, payments, overtime hours, overtime rate) on the held-out test, per language.
- **Exact match on the final outstanding amount:** a whole held-out conversation run through the app, ending at the right rupee figure.
- **A confusion matrix per language** for the intent (for example "no" read as "yes" is worse than "yes" read as "no").
- **The guarantee must not regress:** the 100-case rules corpus and the 1,000-case corpus are run with the trained model in the loop and must still pass in full, as they do today.
- **Compared against today's baseline:** the same held-out test run on the rules path and on the current LLM, so any claim says "better than X by Y on Z rows".

### g. Deployment

- The trained model runs locally, on the server, as one more extraction layer.
- **Order per line:** the rules first. If they can't place the line, the small model. If its confidence is low or it fails, the LLM. Python checks every number either way, and the read-back to the worker stays.
- It never replaces the rules path or the read-back, and it never does arithmetic.
- It ships behind a switch, so it can be turned off, and each version records which held-out score it shipped with.

## 3. What to say in the Wispr interview

> "The only model I've trained is a small logistic regression on synthetic sentences, and it taught me the main lesson: it scored about 38% on its own synthetic test. No neural model was trained or fine-tuned. PagarSaathi uses a pretrained LLM to tag what the worker says, and Python does every sum. I have a real plan for training: a small model, around half a billion parameters, that pulls the numbers out of a worker's sentence, sitting behind the rules and in front of the LLM. The training run itself would cost a few hundred rupees. The hard part is the data: tens of thousands of consented sentences in nine languages, labelled twice, with a test set written by someone else. That's what I'd want an internship to fund."

## 4. What makes it credible, and what makes it fail

**Credible**
1. **Real field access:** workers and helpline staff who will speak with consent. A first field test with eight testers (contract workers under contractors and domestic staff (maids) from the college) took place in December 2026 (`docs/FIELD_TEST_LOG.md`); collecting thousands of rows is still ahead.
2. **A named annotation budget:** about ₹1.3–3.8 lakh for 20,000 double-labelled rows **[ESTIMATE]**, written down before collection starts.
3. **A held-out test written by a different person,** locked before training.

**Fail**
1. **Synthetic data only:** a model trained on generated cases learns the generator, not workers. This repo already shows it: the amount-role classifier, trained on 2,720 template sentences, scored 0.378 on its synthetic test (`models/amount_role_eval.md`).
2. **No consent:** data that can't be used, and a broken promise to the people it came from.
3. **No held-out set:** any score would be a score on data the model has seen.
