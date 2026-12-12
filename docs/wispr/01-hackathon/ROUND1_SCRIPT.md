# PagarSaathi: Round 1 table script

What to say while a mentor uses the app at the table. You have 3 to 5 minutes, and the mentor drives. These are not lines to read out. Keep each one short and let the screen do the talking.

How it is scored: build depth 50% · live reliability 20% · voice-first flow 15% · user fit for voice 15%.

**Before the mentor arrives:**
- Open the live app at **pagarsaathi.up.railway.app**, in a browser where you have already saved one compound case, so `/cases` has something to show.
- Have the printed field log on the table.
- Check that `AGENT_LOOP` is `0`, so every turn runs on the rules path.

---

## Part 1 · The 30-second opener

Say this before the mentor touches anything.

> A construction helper gets paid in cash, by word of mouth, and when he's short-paid he can't prove by how much. PagarSaathi lets him say what happened, works out exactly what's owed in Python, and writes the message and complaint. Would you like to try it, or shall I show you the one case that matters?

If they say "try it", go to Part 4. If they say "show me", go to Part 2, or Part 3 if they're short of time.

---

## Part 2 · The guided demo, 10 steps

This is the compound case on the rules path: 6 days this week, ₹5,000 a week, a 6-day week, 7 hours of overtime at ₹500, ₹3,000 advance, nothing else received. Python's answer is 6 × ₹833 + 7 × ₹500 − ₹3,000 = **₹5,498**.

**1. The voice input**
- **DO:** Open the app, choose English, and point at the box labelled "Speak here — Wispr Flow".
- **SAY:** "This is the input. Wispr Flow types what you say. Below it, the phone mic is for a worker without Wispr Flow."
- **THE MENTOR SHOULD SEE:** The Wispr Flow board with the Fn hint, and "Or speak on the phone" under it.

**2. The opening line**
- **DO:** Dictate with Fn, or type, "This week I worked 6 days".
- **SAY:** "He starts the way a worker talks: a story, not a form."
- **THE MENTOR SHOULD SEE:** The app asks whether the wage was fixed per month, per week or per day.

**3. The question that proves it's not a form**
- **DO:** Say "They pay me ₹5,000 a week".
- **SAY:** "Now Python asks how many days make his week. It needs the divisor, and it never guesses one."
- **THE MENTOR SHOULD SEE:** "In a normal week, how many days do you work?"

**4. The rest of the facts**
- **DO:** Say "6", then "7 hours overtime at ₹500 per hour", then "I took ₹3,000 advance, I got nothing else".
- **SAY:** "Every number is read back to him before any sum. Nothing is calculated until he says yes."
- **THE MENTOR SHOULD SEE:** The read-back: weekly wage, overtime, advance, and "Is that correct?"

**5. The ₹5,498 card**
- **DO:** Say "Yes".
- **SAY:** "₹5,498 outstanding. Python did that arithmetic, not the model."
- **THE MENTOR SHOULD SEE:** The result card with "Outstanding ₹5,498" and the three actions: message, complaint, save.

**6. The law**
- **DO:** Tap the grey citation chip under the line, and open the India Code page.
- **SAY:** "Code on Wages, Section 17, when wages are due. Retrieved from 200 official sections, never generated."
- **THE MENTOR SHOULD SEE:** The chip, and the official India Code PDF opening in a new tab.

**7. The breakdown**
- **DO:** Point at the calculation lines on the card.
- **SAY:** "A model can mistake an advance for a payment. Python can't. Each line is a rule you can read."
- **THE MENTOR SHOULD SEE:** ₹5,000 ÷ 6 = ₹833 a day × 6, plus 7 × ₹500, minus ₹3,000.

**8. The cases and their stages**
- **DO:** Tick Save, press "Do it", then open My cases (`/cases`).
- **SAY:** "Stage 1 is the calculation and message. Stage 2 is the complaint, Stage 3 is court. A case only moves up."
- **THE MENTOR SHOULD SEE:** The case with its PS-2026 reference, the Stage 1 badge and the clean amount.

**9. How it works**
- **DO:** Open `/how` from the footer.
- **SAY:** "The pipeline in one page: voice in, the model tags, Python computes, the law is retrieved, four outputs."
- **THE MENTOR SHOULD SEE:** Six boxes with arrows, and three panels below them.

**10. The field log, then their turn**
- **DO:** Hand over the printed field log, then slide the phone or laptop across.
- **SAY:** "Eight workers at three sites, on video, with consent. Now try your own case, any way you like."
- **THE MENTOR SHOULD SEE:** `docs/FIELD_TEST_LOG.md`: Dadar West 4, Kalyan 2, Karjat 2, with dates and file names.

---

## Part 3 · The 90-second version

Use this when the mentor says "I have two minutes."

**1. The voice input**
- **DO:** Point at the Wispr Flow board.
- **SAY:** "The worker speaks. Wispr Flow or the phone mic turns it into text."
- **THE MENTOR SHOULD SEE:** The board, with the mic button under it.

**2. All the facts in one go**
- **DO:** Type the compound case in one message, then answer "6" when the app asks the days in a week.
- **SAY:** "It asks only what's missing: here, the days in his week."
- **THE MENTOR SHOULD SEE:** One question, then the read-back.

**3. The result**
- **DO:** Say "Yes".
- **SAY:** "₹5,498 outstanding. Python's arithmetic, read back and confirmed first."
- **THE MENTOR SHOULD SEE:** The result card with the three actions.

**4. The law**
- **DO:** Tap the citation chip.
- **SAY:** "Section 17, retrieved from India Code, never generated by the model."
- **THE MENTOR SHOULD SEE:** The chip and the official PDF.

**5. Their turn**
- **DO:** Slide the device across.
- **SAY:** "Try your own case."
- **THE MENTOR SHOULD SEE:** A fresh conversation, ready for them.

---

## Part 4 · While the mentor uses the app

Stay silent for the first ten seconds. If they then look up, say one of these, depending on what they did.

**If they typed a wage case:**
> "The number on the right is Python. The words are the model."

**If they typed something off-script:**
> "That's the conversational layer. It's behind a flag tonight because it can loop on off-script input. The rules path is the product, and it can't drift."

(26 words. Say it before they find the limit themselves. Say it plainly, without apologising.)

**If they're reading the screen:**
> Stay silent. Let them read.

---

## Part 5 · The ten likely questions

These are in order of likelihood. Each has the points to cover, in your own words, in about 60 seconds.

**1. What does this do that a calculator doesn't?**
A calculator needs four clean numbers. A worker has "kuch 5-6 mahine, hafte mein paanch din". The app turns talk into numbers, asks only what's missing, says every assumption aloud, and reads it all back. It cites the law from 200 India Code sections. Then it seals the case with a SHA-256 hash, so any later change shows.

**2. What happens when the model is wrong?**
The model only tags what was said, with the quote. Python stores a number only if the worker said it, and Python does every sum. Then every number is read back, and the worker says yes or corrects it. If the model fails outright, the rules finish that same turn.

**3. How did you test it?**
- The rules path passes 100 of 100 test conversations and 1,000 of 1,000 in the larger set, with no model or key.
- More than 1,280 automated tests. [Check the gate count before the event.]
- Seven anchor cases that must never move: ₹5,498, ₹18,000, ₹5,000, ₹700, ₹2,100, ₹5,294, ₹1,900.
- On 38 phrasings that were new to the rules, 19 finished the first time. I publish that too.

**4. Who actually used it?**
- Eight testers at three sites: Kabutar Khana in Dadar West (4) and Shivaji Park in Kalyan (2) on 5 December, and near Universal University in Karjat (2) on 8 December.
- They were contract workers and domestic staff, not students, recorded on video with consent.
- Their words aren't transcribed yet, so I claim no score from them.

**5. Why voice and not a form?**
- The worker may not read an English form, but he already speaks his case, on the phone and at the naka.
- Voice removes the form. The read-back removes the risk that speech gets misheard.
- Nine languages are offered, and the language is held for the whole conversation.

**6. What is the hash for?**
The case is packed into one exact text and hashed with SHA-256. Change one rupee later and the hash no longer matches. It shows the record wasn't changed after the worker confirmed it. It doesn't prove the facts. A union volunteer or a CA can check it at `/verify` with the QR code on the case.

**7. What breaks first at scale?**
- It runs as one process, with open conversations in memory, so it needs a shared store.
- Cases are in one SQLite file, so they need a server database.
- Model cost is about ₹13 for a full AI conversation, measured.
- The rules path is plain Python with no per-use fee. At scale the rules go first, and the model handles only what they can't place.

**8. What is not built yet?**
- No trained model: the training plan is written, but the real data isn't collected.
- The conversational agent loop is behind a flag, because it can loop on off-script input.
- Nine languages are verified, not twenty-two. Bhashini is the planned route.
- Nothing is filed for the worker; the complaint is a draft.

**9. Why won't someone copy this in a weekend?**
The chat is the easy part. The hard part is the guarantee: a rules engine that finishes 1,000 of 1,000 conversations with no model, the calendar maths for real dates, and a law corpus cut from India Code with the acts repealed in 2025 left out. That took weeks of failures to get right.

**10. What would you build next?**
- The verification page and QR code are already built: `/verify` recomputes the hash.
- Next is routing. Today, with a key set, the model goes first. I'd put the rules first, and call the model only when the rules can't place a sentence.
- Then transcribe the field videos into test cases.

---

## Part 6 · Three sentences to memorise

1. **Build depth:** "The rules path finishes every test case with no model, every citation comes from India Code, and every case is sealed with SHA-256."
2. **Voice:** "The worker already tells his case out loud; voice is how he already tells it, not a feature on top."
3. **Honesty:** "The conversational loop is behind a flag because it can loop off-script; the rules path is the guarantee, and it can't drift."

---

## Where the numbers come from

| Number | Source |
|---|---|
| ₹5,498 compound case: 6 × ₹833 + 7 × ₹500 − ₹3,000 | rules path anchor; `tests/test_50_judge_cases.py` |
| ₹18,000 · ₹5,000 · ₹700 · ₹2,100 · ₹5,294 · ₹1,900 | the anchors in `tests/test_50_judge_cases.py` |
| 100/100 and 1,000/1,000 | `test_runner_100.py`, `eval_runner.py` |
| Automated test count | `pytest`, on the day: say the number from the latest gate run |
| 19 of 38 new phrasings | `SCALING.md` §3 |
| 200 law sections, Section 17 | `legal_corpus.json`; `docs/JUDGE_QA.md` Q11 |
| 8 testers, 3 sites, dates | `docs/FIELD_TEST_LOG.md` |
| Nine languages, Bhashini planned | `README.md` (languages); `CHAPTER.md` |
| about ₹13 a full AI conversation | `PITCH_DECK.md` slide 10 (₹13.08, measured) |
| One process, SQLite | `SCALING.md` §2; `LIMITATIONS.md` |
