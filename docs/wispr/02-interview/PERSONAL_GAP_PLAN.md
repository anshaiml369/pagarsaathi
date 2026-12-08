# Personal gap plan: 5–13 December

A plan to remove ways to lose, not a promise to win. Two hours a day at most. Each item has a time cost and a done-when line.

## 1. Five things to do cold by 12 December

| # | Be able to | Read | Ten-minute drill | Done when |
|---|---|---|---|---|
| 1 | Explain the request flow from the text board to the sealed case | `app.py` `run_turn()` and `respond()`; `conversation.py` `calculate()`; `audit.py` `seal()` | Draw the path on paper with no file open: board → `/turn` → `run_turn` → `step` or `agent.turn` → `calculate` → `respond` → `seal`. Then check it against the code. | You draw it in under 2 minutes and every name matches the code. |
| 2 | Explain one function line by line | `wage_math.py` `calculate_wages()` (line 57) | Read it aloud, then close the file and explain each line and why `outstanding` never goes below 0. | You get through it with no file open and no line skipped. |
| 3 | Say the field-test numbers from memory | `DOCS/FIELD_TEST_LOG.md` | Say: workers tested, places, how many got the right number, the two phrasings that broke, the fix for each. | The eight rows are filled from the videos and you match them word for word. Until then the sentence is "eight testers, contract workers and domestic staff, at three sites in December, all on video". |
| 4 | Say the Wispr Flow sentence | `README.md` (the paragraph starting "Wispr Flow is the primary demo input path") | Say it three times into the phone and play it back. | It's under 20 seconds and says "Flow types on the device; the app receives text; no API". |
| 5 | Say the scaling sentence | `SCALING.md` §5 | Say it, then answer "what would a lakh a day cost?" with both numbers (₹9.4 lakh as built, ₹4.8 lakh with the levers). | Both numbers and the word "assumed" come out unprompted. |

## 2. Three things not to claim

| Don't claim | Say instead |
|---|---|
| Depth in DSA or frontend | "I'm not deep on frontend or algorithms. I go deep on product, voice systems and testing, and I can explain every line of the wage maths." |
| Access to the Wispr API | "I didn't use a Wispr API. Flow runs on the device and types into my page; my app only receives text." |
| Training or fine-tuning | "Nothing is trained. The model tags what the worker said; Python does the sums; the 1,000 cases are a test set, not training data." |

## 3. The calendar

Each day: read for 30 minutes, practise aloud for 15 minutes, then one build-or-record slot (the only slot that touches the product). Total under 2 hours. No late nights.

| Date | Read (30 min) | Practise aloud (15 min) | Build or record (≤ 60 min) |
|---|---|---|---|
| Sat 5 Dec | `wage_math.py` `calculate_wages()` | Cold item 2 | Fill `DOCS/FIELD_TEST_LOG.md` with whatever today's site visits gave (rows only, no names) |
| Sun 6 Dec | `audit.py` `case_record()` and `seal()` | The hash: what it proves and what it doesn't | Field visit: 3–5 workers, with consent; log each row the same evening |
| Mon 7 Dec | `conversation.py` `calculate()` and `step()` | Cold item 1, on paper | Field visit or NGO call; log rows |
| Tue 8 Dec | `agent_llm.py` `decide()` and `TIMEOUT_S` | "What happens when the AI is slow?" | Run `python3 scripts/add_field_phrasings.py --from-log docs/FIELD_TEST_LOG.md` and note the new score |
| Wed 9 Dec | `app.py` `run_turn()` and `respond()` | **RSVP deadline: submit the form first** | Mock 1 (English), recorded; write 3 fixes |
| Thu 10 Dec | `docs/wispr/01-hackathon/FINALE_DECISION_GUIDE.md` §2–3 | The five questions, 20-second versions | Record the 90-second demo once as the backup video |
| Fri 11 Dec | `DOCS/JUDGE_QA.md` | Mock 2 (Hindi or Hinglish), recorded | Fix the one thing Mock 2 exposed, in the script, not the product |
| Sat 12 Dec | The guide, §4 and §7 only | The demo, once, then stop | **Empty. No building.** Pack: laptop, charger, phone, hotspot |
| Sun 13 Dec | Nothing new | The opening and closing lines, once | Finale |

## 4. Five files, one function each

| File | Its job | The function | Claude will ask |
|---|---|---|---|
| `wage_math.py` | All the arithmetic | `calculate_wages()` | "Why is `outstanding` clamped at zero, and where does overtime enter?" |
| `audit.py` | The tamper-evident record | `seal()` | "If one comma in the transcript changes, what happens to the hash, and why does that not prove the facts?" |
| `conversation.py` | The built-in rules and the states | `calculate()` | "What has to be true before this runs, and who said yes?" |
| `agent_llm.py` | The AI call with a deadline | `decide()` | "What happens at 8 seconds, and what does the worker see?" |
| `app.py` | The web routes | `run_turn()` | "Where does a turn go if the AI is off, and where is the input source recorded?" |

Time: 30 minutes per file, on the calendar above. Done when you answer Claude's question for that file without opening it.

## 5. Two mock interviews

| Mock | When | How | Then fix |
|---|---|---|---|
| 1, English | 9 Dec, 60 min | The questions in `DOCS/JUDGE_QA.md` (there are 13; answer the 10 you rate most likely), under 90 seconds each, recorded on the phone | After listening: mark every answer that missed one of the three sentences in the guide's §5, or said something from its §6 "don't say" list. Fix those three, nothing else. |
| 2, Hindi or Hinglish | 11 Dec, 60 min | The same 10 questions, in the language you'd use with a worker | The same review. Also note any English word you'd struggle to explain in Hindi. |

Rule: fix after each mock, not before. A mock you prepared for doesn't show you anything.

## 6. The rest rule

**12 December, after 6 pm: no reading, no practice, sleep.** A tired founder loses more points than an unprepared one. The finale may run 24 hours (press release, see `docs/wispr/04-reference/GO_NO_GO_REPORT.md`, local only §6).
