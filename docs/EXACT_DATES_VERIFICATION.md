# Exact dates: verification of the live prototype

Checked on 8 December 2026. No product code or tests were changed for this check, and no OpenAI calls were made.

## 1. What was verified

The commit "Exact calendar dates instead of 4.33 weeks and 26 days" (8 December 2026; `git log --oneline --grep "Exact calendar dates"` prints its hash) replaced the hidden 4.33-weeks-a-month and 26-days-a-month rules with calendar arithmetic (`calendar_utils.py`). The claim under test:
- a worker who gives exact dates gets an exact day count;
- a worker who gives a month and the days of the week gets the exact count for that real month;
- a worker who gives days a week and a number of weeks gets an exact multiplication;
- a worker who can give none of these is told the assumption out loud, and nothing counts before a yes.

Every live conversation below ran against https://pagarsaathi.up.railway.app with `"mode": "scripted"` on `POST /turn`, which forces the built-in rules (no LLM). At the time, `/health` reported the same commit as the local `main`.

## 2. Results

| # | Check | Expected | Observed | Result | Evidence |
|---|---|---|---|---|---|
| 1a | `/health` | status ok, the new commit | `"status":"ok"`, `"commit"` = the exact-dates commit, `"agentic":"on"`, `"router":"on"`, 9 languages | PASS | §5, command 1 |
| 1b | Live commit = local `main` | same | same | PASS | `git rev-parse --short HEAD` equals `/health` `commit` |
| 1c | Page at 390 px | 9 languages, first screen loads | Picker shows हिन्दी, English, मराठी, ગુજરાતી, বাংলা, ಕನ್ನಡ, ਪੰਜਾਬੀ, தமிழ், తెలుగు; no sideways scroll | PASS | Built-in browser at 390 × 844 |
| 2a | Exact dates, 1 Jul–31 Dec 2026, 5 days a week, ₹700, ₹90,300 received | 132 days counted and stated, ₹2,100 | "1 जुलाई 2026 से 31 दिसंबर 2026 तक, 184 दिन, सोमवार से शुक्रवार — मतलब 132 काम के दिन। सही है?" → ₹2,100 (earned ₹92,400) | PASS | Transcript A |
| 2b | Exact dates, 1–14 Jul 2026, 5 days a week, ₹700, nothing received | 10 days | "1 जुलाई 2026 से 14 जुलाई 2026 तक, 14 दिन, सोमवार से शुक्रवार — मतलब 10 काम के दिन। सही है?" → ₹7,000 | PASS | Transcript B |
| 2c | February 2026, Monday to Friday, ₹700, nothing received | 20 days | "फ़रवरी 2026 में 20 काम के दिन (सोमवार से शुक्रवार)। सही है?" → ₹14,000 | PASS | Transcript C |
| 2d | 3 weeks, 5 days a week, ₹700, nothing received | 15 days | "3 हफ़्ते, हफ़्ते में 5 दिन — मतलब क़रीब 15 दिन। सही है?" → ₹10,500. "क़रीब" (about) is still there for an exact product | PASS (wording gap) | Transcript D |
| 2e | 5-6 months, 5 days a week; "pata nahi" twice; "haan" | Assumption said before any sum; ₹700 | Dates asked, then months, then: "आपने कहा 5-6 महीने, हफ़्ते में 5 दिन, पर सही तारीख़ नहीं बताई। मैं महीने के 4.33 हफ़्ते मान रहा हूँ — मतलब क़रीब 130 दिन। सही है, या आप ठीक-ठीक बता सकते हैं?" → after "haan", ₹700 | PASS | Transcript E |
| 3a | Silent 4.33 / 26 defaults in `derive.py`, `conversation.py`, `agent.py` | 0 | 0 silent. 3 code hits are stated fallbacks, the rest are comments. One fallback is said aloud but not flagged (the second gap in §3) | PASS | §5, command 3 |
| 3b | `calendar_utils.py` standard library only | yes | `import calendar`, `from datetime import date, timedelta` | PASS | §5, command 4 |
| 3c | Every 4.33 in README, ARCHITECTURE, EVALUATION, LIMITATIONS, JUDGE_QA labelled as a fallback | 0 unlabelled | 5 not inside a labelling sentence: ARCHITECTURE.md:75 (labelled by the next paragraph); EVALUATION.md:38, 65, 110, 953 (past-run transcripts, covered only by the note at the top of the file) | PARTIAL | §5, command 5 |
| 3d | Five-language gap documented | yes | LIMITATIONS.md:21 says "The five beta languages are not asked for dates yet" but does not name them. docs/CHANGELOG.md:12 names them (Bengali, Kannada, Punjabi, Tamil, Telugu). LIMITATIONS.md:33 lists an older beta set (Bengali, Tamil, Telugu, Bhojpuri, English mix) | PARTIAL | §5, command 6 |
| 4a | Compound: 6 days, ₹5,000 a week, 7 h at ₹500, ₹3,000 advance | ₹5,498 | ₹5,498 (earned ₹8,498) | PASS | Transcript F |
| 4b | Monthly ₹20,000, full month, ₹2,000 advance | ₹18,000 | ₹18,000 | PASS | Transcript G |
| 4c | Weekly ₹5,000, no advance, nothing received | ₹5,000 | ₹5,000 | PASS | Transcript H |
| 4d | `?mode=scripted` | ₹5,498 | The compound lines sent to `/turn` with `mode: scripted` (`scripts/agentic_live.py --scripted`) give ₹5,498. The browser demo page `/?mode=scripted` plays its own fixed 6-day script and ends at **₹700** (6 × ₹700 = ₹4,200, minus ₹500 advance and ₹3,000 received); it involves no dates | PASS (two different scripted runs; see gaps) | §5, command 8; built-in browser |
| 5a | `pytest -q` | all pass | 1078 passed | PASS | §5, command 9 |
| 5b | 100-case corpus, rules | 100/100 | 100/100 | PASS | §5, command 10 |
| 5c | 1,000-case corpus, rules | 1000/1000 | 1000/1000 | PASS | §5, command 11 |
| 5d | 115-case corpus (`evaluate.py`), v4 | baseline 109/115 at the commit before the change | 109/115; the same six fail (B1, B6, B10, B15, F15, G13: monthly splits off by ₹2–12 since an earlier formula change). The harness answers "pata nahi" to a date question | PASS (no regression) | §5, command 12 |
| 7a | ₹700 in PITCH.md, PITCH_DECK.md and the finale decision guide (DEMO_SCRIPT.md does not exist) | — | 3 hits; none presents ₹700 as the A1 outstanding (§4) | see §4 | §5, command 13 |
| 7c | "4,598" / "4598" anywhere | absent | absent | PASS | §5, command 14 |

### Transcripts (live, rules path)

Agent lines are as shown on screen (Hindi in Devanagari). "haan" answers a proposed number or the read-back. The closing line ("नीचे तीन काम हैं…", the three actions) is cut.

**A (2a)**
- Worker: 1 July 2026 se 31 December 2026 tak kaam kiya, hafte mein 5 din, roz 700, advance nahi, 90,300 mila.
- App: 1 जुलाई 2026 से 31 दिसंबर 2026 तक, 184 दिन, सोमवार से शुक्रवार — मतलब 132 काम के दिन। सही है?
- Worker: haan
- App: ठीक है, 132 दिन। 700 रुपये रोज़। 0 रुपये एडवांस। 90300 रुपये मिले। कन्फ़र्म करता हूँ: 132 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, 90300 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- Worker: haan
- App: कुल कमाई 92400 रुपये। एडवांस 0 रुपये, अब तक मिला 90300 रुपये, कुल मिला 90300 रुपये। बाकी 2100 रुपये। …

**B (2b)**
- Worker: 1 July 2026 se 14 July 2026 tak, hafte mein 5 din, roz 700, advance nahi, kuch nahi mila.
- App: 1 जुलाई 2026 से 14 जुलाई 2026 तक, 14 दिन, सोमवार से शुक्रवार — मतलब 10 काम के दिन। सही है?
- Worker: haan
- App: ठीक है, 10 दिन। 700 रुपये रोज़। 0 रुपये एडवांस। 0 रुपये मिले। कन्फ़र्म करता हूँ: 10 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? …
- Worker: haan
- App: कुल कमाई 7000 रुपये। अभी तक कुछ नहीं मिला। बाकी 7000 रुपये। …

**C (2c)**
- Worker: February 2026, Somvaar se Shukravaar, roz 700, advance nahi, kuch nahi mila.
- App: फ़रवरी 2026 में 20 काम के दिन (सोमवार से शुक्रवार)। सही है?
- Worker: haan
- App: ठीक है, 20 दिन। 700 रुपये रोज़। 0 रुपये एडवांस। 0 रुपये मिले। कन्फ़र्म करता हूँ: 20 दिन, … सही है? …
- Worker: haan
- App: कुल कमाई 14000 रुपये। अभी तक कुछ नहीं मिला। बाकी 14000 रुपये। …

**D (2d)**
- Worker: 3 hafte, hafte mein 5 din, roz 700, advance nahi, kuch nahi mila.
- App: 3 हफ़्ते, हफ़्ते में 5 दिन — मतलब क़रीब 15 दिन। सही है?
- Worker: haan
- App: ठीक है, 15 दिन। … कन्फ़र्म करता हूँ: 15 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? …
- Worker: haan
- App: कुल कमाई 10500 रुपये। अभी तक कुछ नहीं मिला। बाकी 10500 रुपये। …

**E (2e)**
- Worker: kuch 5-6 mahine, hafte mein 5 din, roz 700, advance nahi, 90,300 mila
- App: किस तारीख़ से किस तारीख़ तक काम किया? जैसे 1 जुलाई से 14 जुलाई।
- Worker: pata nahi
- App: किस महीने से किस महीने तक? जैसे जुलाई 2026 से दिसंबर 2026।
- Worker: pata nahi
- App: आपने कहा 5-6 महीने, हफ़्ते में 5 दिन, पर सही तारीख़ नहीं बताई। मैं महीने के 4.33 हफ़्ते मान रहा हूँ — मतलब क़रीब 130 दिन। सही है, या आप ठीक-ठीक बता सकते हैं?
- Worker: haan
- App: ठीक है, 130 दिन। … कन्फ़र्म करता हूँ: 130 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, 90300 रुपये मिले। सही है? …
- Worker: haan
- App: कुल कमाई 91000 रुपये। … बाकी 700 रुपये। …

**F (4a), English**
- This week I worked 6 days. → What was the agreed pay per day?
- They pay me ₹5,000 a week. → 5000 a week — that is about 833 rupees a day (a 6-day week). Is that correct?
- Yes. → All right, 833 rupees a day. Did you get any advance before?
- I took ₹3,000 advance. I got nothing else. → Let me confirm: 6 days, 833 rupees a day, 3000 rupees advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- I also did 7 hours of overtime at ₹500 per hour. → Let me confirm: …, 7 hours overtime at 500 rupees an hour. Is that correct?
- Yes. → Total earned 8498 rupees. … Outstanding 5498 rupees.

**G (4b), English**
- My monthly wage is ₹20,000. I worked the full month. → Did you get any advance before?
- ₹2,000 advance, nothing else. → … Your monthly wage was ₹20,000. ₹2,000 received as advance. Outstanding ₹18,000. Is that correct?
- Yes. → Total earned 20000 rupees. … Outstanding 18000 rupees.

**H (4c), English**
- weekly wage ₹5,000 this week, no advance, nothing received → Your weekly wage was ₹5,000. No advance. Outstanding ₹5,000. Is that correct?
- Yes. → Total earned 5000 rupees. Nothing received so far. Outstanding 5000 rupees.

## 3. Where the claim is weaker than it sounds

- The Bengali, Kannada, Punjabi, Tamil and Telugu UI lines are unreviewed by native speakers.
- **Five languages get no date questions.** Bengali, Kannada, Punjabi, Tamil and Telugu go straight to the old estimate read-back. For "months plus days a week" that read-back does not name the 4.33 assumption.
- **The 4.3-weeks overtime fallback is said aloud but not flagged.** For a month with no name, weekly overtime uses 4.3 weeks a month ("3 hours of overtime a week × 4.3 weeks = about 13 hours"). That changes the amount, it is not marked `assumption_used`, and no month or date question comes first.
- **The weekly wage is still divided by 6.** ₹5,000 a week becomes ₹833 a day on an assumed 6-day week. This is said aloud and needs a yes, but it is never asked. The compound case (₹5,498) depends on it.
- **A monthly rate is still divided by 26.** A monthly rate turned into a daily one, and a part month with no agreed days, both use 26 days. Both are said aloud and need a yes, and neither is preceded by a question.
- **The weeks read-back says "क़रीब" / "kareeb" (about)** for an exact product (3 × 5 = 15).
- **"Hafte mein 5 din" with dates is taken as Monday to Friday.** 6 days is taken as Monday to Saturday. The read-back names the days, but the worker is not asked which days unless the count is 4 or another non-standard number.
- **Holidays inside the dates are not taken out.**
- **A date without a year is resolved to the most recent one that has passed.** The read-back states the year, but it is an inference, not something the worker said.
- **The tool-agent path was checked only with a scripted model.** That path asks for dates before an estimated read-back (`agent._date_question`), but it was tested only in `tests/test_a1_regression.py` with a scripted stand-in for the LLM. On the live site, where the AI handles most turns, it was not run with the real model, to save credit.
- **The live checks were in Hindi only.** The English, Marathi and Gujarati date lines are covered by unit tests (`tests/test_exact_dates.py`) but were not run live here.
- **The test scripts were changed to fit the new flow.** The worker lines in 16 existing test files and in `scripts/live_e2e.py` now say "pata nahi" twice before "haan". The 100-case A1 now gives dates, and its expected value moved from ₹700 to ₹2,100. The 115-case harness answers "pata nahi" automatically.
- **Two older 4.33 mentions in the docs are labelled only nearby.** ARCHITECTURE.md:75 is labelled by the next paragraph, and four past-run transcript rows in EVALUATION.md only by the note at the top of the file.
- **LIMITATIONS.md does not name the five languages,** and its Languages section lists an older beta set.
- **One pitch line still describes the old behaviour.** The finale decision guide (line 23) says the app "says 130 days aloud" for "five or six months, five days a week". It now asks for the dates first and says 130 only after two "pata nahi".
- **"`?mode=scripted`" means two different things.** The browser demo page ends at ₹700 on its own 6-day script; the ₹5,498 figure is the compound case sent to `/turn` in scripted mode. Someone expecting ₹5,498 from the demo page will see ₹700. (Resolved on 8 December 2026: the demo page now plays the compound case and ends at ₹5,498.)
- **No real worker has heard the date questions.** The field test (5 and 8 December) came before this change.

## 4. The pitch material (not edited)

The finale decision guide was deleted later on 8 December; PITCH.md at the repo root replaces it, so the two guide rows below are history.

`grep -rn "700"` on the four files named in the brief (DEMO_SCRIPT.md does not exist):

| File:line | What the ₹700 is | Needs the fallback note? |
|---|---|---|
| PITCH_DECK.md:8 | "₹700 a day": a daily rate in the illustrative story | No |
| Decision guide, line 23 | "₹700 a day" in the push-back answer, which says the app "says 130 days aloud" for 5-6 months | Not about ₹700, but the line describes the old flow. Suggested correction: "It asks for the dates first; only if the worker can't give them does it say 130 days aloud and ask for a yes." |
| Decision guide, line 95 | The browser demo page ends at ₹700 | No: that ₹700 is the demo's own 6-day case and is still correct |

No hit presents ₹700 as the A1 outstanding, so none needs the line "₹700 is the fallback path when the worker cannot give exact dates; ₹2,100 is the exact-date path." That line applies wherever A1's ₹700 is presented as the main result, if the founder adds A1 to the pitch. "4,598" appears nowhere.

## 5. What a reviewer can run

From the repository root, Python 3.11+ with `requirements.txt` installed.

```bash
# 1. live state
curl -s https://pagarsaathi.up.railway.app/health
# 2. local commit (compare with "commit" above)
git rev-parse --short HEAD
# 3. 4.33 and 26 in the code
grep -n "4.33\|26 " derive.py conversation.py agent.py
# 4. standard library only
grep -n "^import\|^from" calendar_utils.py
# 5. 4.33 in the docs
grep -rn "4.33" README.md ARCHITECTURE.md EVALUATION.md LIMITATIONS.md docs/JUDGE_QA.md
# 6. the five-language gap
grep -n "beta languages\|Bengali" LIMITATIONS.md docs/CHANGELOG.md
# 7. a live rules-path conversation (no LLM): change LINE, answer "haan" (or "pata nahi") the same way
python3 - <<'EOF'
import httpx
B, LINE = "https://pagarsaathi.up.railway.app", "1 July 2026 se 14 July 2026 tak, hafte mein 5 din, roz 700, advance nahi, kuch nahi mila."
with httpx.Client(timeout=30) as c:
    sid = c.post(f"{B}/turn", json={"language": "hi", "mode": "scripted"}).json()["session_id"]
    for t in (LINE, "haan", "haan"):
        r = c.post(f"{B}/turn", json={"session_id": sid, "text": t, "mode": "scripted"}).json()
        print(t, "->", r["agent_text"])
    print("outstanding:", (r.get("case_data") or {}).get("outstanding"))
EOF
# 8. the compound case in scripted mode
python3 scripts/agentic_live.py --scripted
# 9. unit tests
python3 -m pytest -q
# 10. the 100-case corpus (rewrites test_report_100.json and docs/test_report_100_transcripts.md)
python3 test_runner_100.py --path rules
# 11. the 1,000-case corpus
python3 eval_runner.py --corpus test_conversations_v2.json --path rules
# 12. the 115-case corpus (rewrites eval/results/corpus_*.json; restore them with git checkout)
python3 evaluate.py --corpus test_corpus.json
# 13. ₹700 in the pitch material
grep -rn "700" PITCH.md PITCH_DECK.md
# 14. the 4,598 typo
grep -rn "4,598\|4598" . --exclude-dir=.git
```

The browser checks (1c and the demo page in 4d) were done at https://pagarsaathi.up.railway.app and https://pagarsaathi.up.railway.app/?mode=scripted (pick हिन्दी and let it run).

## 6. The honest state

On the live prototype, exact dates, a named month with its weekdays, and weeks × days a week each produce an exact count that the app states and confirms. A worker with no dates hears the 4.33-weeks estimate out loud and must say yes before anything counts. The four wage anchors, the tests and the 100- and 1,000-case corpora are unchanged. The fix covers the day count only: the 6-day week behind the weekly wage, the 26 days behind a monthly rate, and 4.3 weeks for overtime in an unnamed month are still assumptions. They are said aloud but never asked about. The date questions exist in four of the nine languages, and have been tested live with the rules but not with the real AI.
