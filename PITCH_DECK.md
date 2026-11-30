# PagarSaathi: pitch deck (10 slides)

Every number on a slide carries a label: **[SOURCED]** (with its source), **[UNVERIFIED]** or **[TARGET]**. Numbers from our own live runs are marked [SOURCED: EVALUATION.md]. Earlier versions are in git history. A PDF of this deck is `PITCH_DECK.pdf`.

Live app: **https://pagarsaathi.up.railway.app**

---

## Slide 1: What and who

**PagarSaathi: a worker speaks with Wispr Flow, and gets back what the contractor still owes them, plus a message to send.**

For daily-wage workers paid by word of mouth, and for the union or legal-aid volunteer sitting next to them.

*Bolo, hisaab pao.*

---

## Slide 2: Problem and solution

**Who has the problem.** A daily-wage worker, on a building site, loading trucks or doing domestic work, agrees a daily rate by word of mouth. At the end of the week the contractor pays "something", minus an advance given earlier. Nobody writes down the gap. In a survey of 950 rescued bonded labourers, more than half had not been paid **[SOURCED: NCCEBL survey, via The Quint]**.

**Why it stays unsolved.** The worker remembers "kuch 5-6 mahine, hafte mein paanch din", not a clean day count, and cannot do the sum under pressure **[SOURCED: the A1 worker line, EVALUATION.md]**. Formal routes such as the SAMADHAN portal start with paperwork the worker does not have.

**How the product solves it.** The worker speaks in their own language through Wispr Flow. The agent asks one question at a time, turns loose phrases into numbers, says each assumption out loud ("matlab kareeb 130 din. Sahi hai?"), and reads everything back **[SOURCED: live A1 run, EVALUATION.md]**. Python works out what is owed. The case is sealed with a hash, and the worker gets a WhatsApp message to send, or a complaint draft for a union volunteer or the labour office.

---

## Slide 3: Who it is for, and how many

**User group:** construction and other daily-wage workers paid in cash by a contractor, who speak one of the languages the app offers (see the dependencies slide) and own a phone. The second user is the union or legal-aid volunteer helping them.

**How many:** about 5.7 crore workers are registered with the state Building and Other Construction Workers welfare boards **[SOURCED: Ministry of Labour BoCW Monitoring Committee, 30 September 2024, via ThePrint]**. That is construction alone, and only those registered.

**First pilot:** 20 workers with one union or legal-aid partner, over 4 weeks **[TARGET]**.

---

## Slide 4: The next 90 seconds are the live demo

**What you will see next is the live app, not a video.**

The worker chooses English on the first screen and says four short lines, the way people talk, with Wispr Flow:

> "This week I worked 6 days." · "They pay me ₹5,000 a week." · "I also did 7 hours of overtime at ₹500 per hour." · "I took ₹3,000 advance. I got nothing else." **[SOURCED: live run on deployment of a commit between `v1.7-submission` and `v1.9-submission`, evidence/night/n4_live_compound.json]**

The agent turns ₹5,000 a week into ₹833 a day (6 working days, said back to the worker), reads every number back, and Python ends at **₹5,498 owed** (6 × ₹833 + 7 × ₹500 − ₹3,000) **[SOURCED: live run on deployment of a commit between `v1.7-submission` and `v1.9-submission`, evidence/night/n4_live_compound.json]**.

Then three independent actions, ticked together, one Do it: a WhatsApp message, a complaint draft, and saving the case. The saved case gets a reference ID, listed on /cases with its own page, and the message, the draft and the saved case carry the same sha256 hash **[SOURCED: reference PS-2026-0005, live run on deployment of a commit between `v1.7-submission` and `v1.9-submission`]**.

---

## Slide 5: How it works

| Voice in | Observations | Python derivation | Message out |
|---|---|---|---|
| Wispr Flow on the phone or Mac. The app has no mic code. | The LLM (or rules, without a key) tags what was said, e.g. "5-6 months", "5 days a week", "700 a day" **[SOURCED: the live run's inputs]**. | `derive.py` multiplies, states the assumption, and asks the worker to confirm. `wage_math.py` computes what is owed. | A sealed case with a hash fingerprint, a WhatsApp message, a complaint draft. |

Every agent line shows its source: `Text: LLM` or `Text: Rules`, plus the voice used.

---

## Slide 6: The hardest decision

**We don't let the LLM do arithmetic.**

- The model only describes what the worker said. Python turns "5-6 mahine, hafte mein 5 din" into 130 days **[SOURCED: derive.py formula, shown in the app's debug view]**, says the assumption out loud, and waits for "haan".
- That makes a wrong total a code bug we can test, not a model mood. Our scripted corpus passes 115 of 115 cases on the rules path **[SOURCED: EVALUATION.md, our own scripted cases, not real workers]**, and 96 of 115 on the live LLM path, run once **[SOURCED: EVALUATION.md; most failures were client timeouts]**.

---

## Slide 7: What it depends on, and what happens if it gets costly or stops

| Dependency | What it does | If it gets costly or stops |
|---|---|---|
| **Wispr Flow** (on the worker's device) | Speech to text. The app never receives audio. | The worker or volunteer types the same words into the box. |
| **OpenAI or OpenRouter** (LLM) | Tags observations in what the worker said, and writes the conversational reply. | Each turn falls back to the built-in rules, which complete the case. |
| **Sarvam Bulbul** (voice out only) | The agent's spoken voice. Sarvam does not do our speech-to-text. | Recorded clips for the fixed lines, then the browser's own voice, then text on screen. |
| **Railway** (hosting) | Runs the live app from `main`. | `docker compose up` runs the same app on any machine. |

If Sarvam raises its price or goes down, the rules path still completes the case, and the case record is still hashed and stored. There is no worker audio to store: Wispr Flow turns speech into text on the device. The voice providers are an experience layer; the arithmetic and the case record do not depend on them.

<!-- lang-line -->Languages: Hindi, Marathi, Gujarati and English. Not offered, voice verified but the app's fixed lines are not translated: Bengali, Kannada, Punjabi, Tamil and Telugu. Not offered: Malayalam and Odia — no voice on the TTS model we use (Sarvam Bulbul `v4-flash`). The worker picks the language on the first screen; it is held for the whole session and changes only when the worker asks for another one.<!-- /lang-line -->

<!-- lang-note -->Translation note: the English, Gujarati, Marathi and Hindi UI strings were produced by the build and verified by a live conversation reaching the correct amount. A native-speaker review is planned before the finale.<!-- /lang-note -->

---

## Slide 8: Launch plan: how we reach the first users and grow

- **First: unions and legal-aid NGOs.** Their volunteers already sit with workers who are owed money. One partner, one cluster of sites, 20 workers **[TARGET]**.
- **Then measure, then fix.** How many cases end in a sent message, and how many of those get paid. Fix the top failure phrases and re-run the corpus after each fix.
- **Grow through the partner network.** More unions and NGOs, more clusters.
- **Then a 3PL or labour contractor** that wants clean wage records for its own workforce, as a paying buyer **[TARGET]**.

**Who pays:** the worker pays nothing, always **[TARGET]**. The buyer is the union, NGO or, later, the 3PL, at about ₹5 per case **[TARGET: not agreed with anyone]**.

---

## Slide 9: What we cut, and why

- **No guaranteed payment.** We write the claim. We can't make the contractor pay.
- **No contractor-side app.** Contractor payroll apps already exist. The worker's side is the gap.
- **No eKYC.** Identity checks add friction and data risk before trust exists.
- **One extra confirmation question.** We accept one extra confirmation question per case. It is the price of the derivation, and it is why the number is right.
- **Not instant.** Each turn makes one LLM call, measured at about 1–5 seconds live **[SOURCED: our live runs, text only]**.

---

## Slide 10: The ask

**An introduction to one workers' union or legal-aid group for a pilot.**

- Free for the worker, always **[TARGET]**.
- A 4-week pilot with 20 workers and one partner **[TARGET]**.
- India Labourline, 1800 1800 999, for help beyond the hisaab **[SOURCED: The Leaflet, The Mooknayak; see README]**.

Try it: **https://pagarsaathi.up.railway.app** · backup demo: `/?mode=scripted`

*Sources: BoCW count, ThePrint, https://theprint.in/india/labour-secretary-chairs-16th-meeting-of-building-and-other-construction-workers-monitoring-committee/2444545 · NCCEBL survey, The Quint · India Labourline, see README.*
