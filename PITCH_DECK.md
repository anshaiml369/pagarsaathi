# PagarSaathi: pitch deck (7 slides)

Every number on a slide carries a label: **[SOURCED]** (with its source), **[UNVERIFIED]** or **[TARGET]**. Numbers from our own live runs are marked [SOURCED: EVALUATION.md]. The earlier 11-slide version is in git history.

Live app: **https://pagarsaathi.up.railway.app**

---

## Slide 1: What and who

**PagarSaathi: a worker speaks with Wispr Flow, and gets back what the contractor still owes them, plus a message to send.**

For daily-wage workers paid by word of mouth, and for the union or legal-aid volunteer sitting next to them.

*Bolo, hisaab pao.*

---

## Slide 2: The problem

**Wages are agreed by word of mouth, paid "something", and nobody writes down the gap.**

In a survey of 950 rescued bonded labourers, more than half had not been paid **[SOURCED: NCCEBL survey, via The Quint]**.

---

## Slide 3: The next 90 seconds are the live demo

**What you will see next is the live app, not a video.**

The worker says one sentence with a context line and every number in it, in the way people talk:

> "thekedar bhaag gaya, 5-6 mahine hafte mein 5 din kaam kiya, roz 700, advance nahi, 90,300 mila" **[SOURCED: the worker line used in the live run, EVALUATION.md]**

The agent acknowledges the worker, works out 130 days, and asks "Sahi hai?". Then it reads everything back and ends at **₹700 owed** **[SOURCED: live run on deployment 0c71d09, EVALUATION.md]**.

---

## Slide 4: How it works

| Voice in | Observations | Python derivation | Message out |
|---|---|---|---|
| Wispr Flow on the phone or Mac. The app has no mic code. | The LLM (or rules, without a key) tags what was said, e.g. "5-6 months", "5 days a week", "700 a day" **[SOURCED: the live run's inputs]**. | `derive.py` multiplies, states the assumption, and asks the worker to confirm. `wage_math.py` computes what is owed. | A sealed case with a hash fingerprint, a WhatsApp message, a complaint draft. |

Every agent line shows its source: `Text: LLM` or `Text: Rules`, plus the voice used.

---

## Slide 5: The hardest decision

**We don't let the LLM do arithmetic.**

- The model only describes what the worker said. Python turns "5-6 mahine, hafte mein 5 din" into 130 days **[SOURCED: derive.py formula, shown in the app's debug view]**, says the assumption out loud, and waits for "haan".
- That makes a wrong total a code bug we can test, not a model mood. Our scripted corpus passes 115 of 115 cases **[SOURCED: EVALUATION.md, our own scripted cases, not real workers]**.

---

## Slide 6: What we cut, and why

- **No guaranteed payment.** We write the claim. We can't make the contractor pay.
- **No contractor-side app.** Contractor payroll apps already exist. The worker's side is the gap.
- **No eKYC.** Identity checks add friction and data risk before trust exists.
- **One extra confirmation question.** We accept one extra confirmation question per case. It is the price of the derivation, and it is why the number is right.
- **Not instant.** Each turn makes one LLM call, measured at about 1–5 seconds live **[SOURCED: our live runs, text only]**.

---

## Slide 7: The ask

**An introduction to one workers' union or legal-aid group for a pilot.**

- Free for the worker, always **[TARGET]**.
- A 4-week pilot with 20 workers and one partner **[TARGET]**.
- India Labourline, 1800 1800 999, for help beyond the hisaab **[SOURCED: The Leaflet, The Mooknayak; see README]**.

Try it: **https://pagarsaathi.up.railway.app** · backup demo: `/?mode=scripted`
