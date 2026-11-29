# Amount-role classifier: what was trained and how well it does

Produced by `python3 scripts/train_amount_model.py` (seed 7, about 10 s on a laptop CPU). The numbers below are copied from `models/amount_role_eval.json`, which that run writes.

## What it is
- **Task:** given one number in a worker's sentence, say what kind of number it is. There are 12 classes: advance, bonus, daily_rate, days_per_week, deduction, monthly_rate, overtime_days, overtime_hours, overtime_rate_per_hour, payment, regular_days, weekly_rate.
- **Features:** the words next to the number, character trigrams of those words, a 4-word window either side, and the size of the number.
- **Model:** multinomial logistic regression, scored at run time in plain Python from `models/amount_role.json`. The app needs no ML library to use it.
- **Role in the app:** a second opinion only. If the agent files a number as one kind and the model is at least 85% sure it is a different kind of the same sort (a rate type vs a rate type, a count vs a count), the tool result carries a hint and the agent re-checks. The model never stores or changes a fact.

## Data, stated honestly
| Set | Size | What it is |
|---|---|---|
| train | 2720 | **Synthetic.** Generated from 100 hand-written templates in Hinglish, Hindi, English, Marathi and Gujarati. Not real worker speech. |
| validation | 640 | Synthetic, from different templates than train. |
| test | 640 | Synthetic, from different templates than train and validation. The split is by template, so no test sentence pattern was seen in training. |
| corpus test | 129 | Numbers in the project's test dialogues (`test_corpus*.json`), labelled automatically by matching the case's expected values. Only 4 classes appear ({"daily_rate": 41, "payment": 33, "advance": 21, "regular_days": 34}). These are written by the team, **not field recordings**. Never used for training. |
| transcript test | 9 | The failed overtime conversation, labelled by hand. Never used for training. No template copies its wording; an earlier version did, which leaked, and those templates were removed. |
| approved | 0 | Reviewed examples from `data/amount_roles/approved.jsonl`. Empty: no user data has been trained on. |

Exact-sentence leakage between train and any test set: 0.

## Results (accuracy / macro-F1)
| Model | val F1 | synthetic test | corpus test | transcript (acc) |
|---|---|---|---|---|
| naive_bayes | 0.387 | 0.377 / 0.32 | 0.605 / 0.314 | 0.333 |
| logistic_regression | 0.46 | 0.378 / 0.321 | 0.659 / 0.335 | 0.444 |
| linear_svm | 0.522 | 0.369 / 0.314 | 0.659 / 0.335 | 0.444 |
| mlp_64 | 0.34 | 0.383 / 0.331 | 0.527 / 0.245 | 0.333 |

The small neural network (`mlp_64`, one hidden layer) does not beat the linear models on this data, so it is not used. No transformer or pretrained encoder was trained or used. Fine-tuning one needs real labelled data (see below), and the app would also need a model runtime it does not have today.

**Logistic regression on the transcript lines:**

| number | correct kind | model says |
|---|---|---|
| 4 | regular_days | regular_days |
| 2 | overtime_days | regular_days |
| 500 | overtime_rate_per_hour | overtime_hours |
| 7 | overtime_hours | overtime_hours |
| 3000 | advance | weekly_rate |
| 3000 | payment | payment |
| 500 | overtime_rate_per_hour | overtime_hours |
| 2 | overtime_days | overtime_days |
| 5000 | weekly_rate | advance |

**Calibration on the corpus:** 55 of the corpus predictions (43%) reach the 85% hint threshold, and 98% of those are right. That is why the model only speaks up at that confidence.

## Verdict
- The model works on the 4 kinds the corpus contains (about two-thirds right overall, and nearly always right when confident).
- It does **not** generalise well to unseen wording for the 12 kinds: about 38% on held-out synthetic templates.
- That is the expected result of training on about 100 templates. It is honest evidence that the agent's understanding comes from the LLM plus Python's checks, not from this model.

## What would make training meaningful
About 300 or more real, reviewed number mentions per kind, from real conversations (with consent), especially for overtime hours, hourly rates and weekly wages. The pipeline is ready for them:
1. Failures go to `eval/feedback/queue.jsonl` (no worker words).
2. A person reviews them and writes approved examples to `data/amount_roles/approved.jsonl`.
3. Re-run the training script and compare against this file before deploying.
