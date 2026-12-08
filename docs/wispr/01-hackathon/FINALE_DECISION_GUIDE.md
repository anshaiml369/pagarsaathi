# Finale decision guide

Read this once. Then answer from the rules, not from memory. Every claim points to a file in this repo or a URL. **[UNVERIFIED]** marks a claim nobody has checked yet, with what would check it.

## 1. The one-sentence pitch

> "A worker who kept no record says what he remembers, in his own language; PagarSaathi works out exactly what he is owed and helps him ask for it."

(23 words. Source: `README.md`, first lines; the "no record" angle is the difference named in `docs/wispr/04-reference/GO_NO_GO_REPORT.md` §2, local only.)

## 2. The five questions

### Q1. How does the flow work end to end?

- **Framing that wins:** The worker speaks; Wispr Flow (or our phone-mic fallback) turns it into text, and the app only ever receives text. The model tags what was said; Python does every sum and reads it all back before calculating. Then the case is sealed with a SHA-256 hash and the worker picks what to do: a WhatsApp message, a complaint draft, or saving the case.
- **Name the limit first:** "The seal shows whether the record was changed later; it does not prove the facts." (`README.md`, The audit layer.)
- **Push-back:** *"So the LLM can still mishear a number?"* → "It can mishear, but it cannot change the sum without the worker hearing it: every number is read back and nothing is calculated until he says yes. A wrong number is caught at the read-back, not in the result." (`conversation.py` `calculate()`; `README.md`, "The read-back is mandatory".)

### Q2. How is this different from WorkerSaathi and HakDaar?

- **Framing that wins:** Most wage apps need the worker to keep a record from day one. We start after the pay was cut, from messy memory ("five or six months, five days a week"). We work out the number in Python, cite only sections we actually retrieved from India Code, and give a ladder from a WhatsApp message to a labour office to a court draft.
- **Name the limit first:** "I haven't run their apps, so I'll only compare what's on their public pages."
- **Push-back:** *"They also do voice and wages."* → "Then compare one thing: give both apps 'five or six months, five days a week, ₹700 a day, some advance' and see which one says 130 days aloud and asks the worker to confirm. Ours does, and it's in the test suite."
- **What we know about them:** WorkerSaathi: a lablab.ai build page describes a voice-first legal-aid navigator for informal workers built on AssemblyAI **[UNVERIFIED: open its lablab.ai page and confirm before naming it]**. HakDaar: no public page found on 5 December 2026 **[UNVERIFIED: ask the organisers or find its repo; until then do not describe it]**.

### Q3. Who pays, and what does it cost?

- **Framing that wins:** The worker never pays. The model we would test is an NGO, union or helpline paying per case it handles. One full voice conversation with the AI cost ₹13.08, and with the built-in rules only the speech costs anything (`DOCS/JUDGE_QA.md` Q2; `SCALING.md` §1).
- **Name the limit first:** "Nobody pays today, and no partner has agreed to a pilot." (`README.md`; `DOCS/JUDGE_QA.md` Q2 marks the ₹5-a-case figure as **[TARGET]**.)
- **Push-back:** *"₹13 a case is too much for an NGO."* → "The AI is about 80% of that bill, and the rules path does the same sum for no model cost. At scale the rules go first and the AI is called only when they can't place a sentence." (`SCALING.md` §1 and §4a; lever (a) is **[NOT BUILT]**.)

### Q4. Have you tested with real users?

- **Framing that wins:** "Tested heavily on cases, and with eight testers, contract workers under contractors and domestic staff from the college, at Dadar, Kalyan and Karjat in December." 871 automated tests pass. The 100-case and 1,000-case rules sets pass in full. A live AI run on 100 cases scored 69/100, and the failures are published (`DOCS/ROUND3_RESULTS.md`).
- **Name the limit first:** "Eight testers is a field check, not a study." `docs/FIELD_TEST_LOG.md` indexes the eight recordings by site and file; the words and amounts are in the videos only. Quote a result only once it is taken from a video into the log.
- **Push-back:** *"Eight testers proves nothing."* → "Agreed, it's a first check. Each worker's exact words go into the held-out test set with `scripts/add_field_phrasings.py`, and the score is reported whether it goes up or down. The first new-wording test scored 19 of 38, which is why we don't call 100/100 real-world accuracy." (`SCALING.md` §3.)

### Q5. What happens at lakhs of users?

- **Framing that wins:** "The rules path is the guarantee at any scale. At lakhs of users we shift work from the AI to the rules and to cached retrieval, not the other way round." (`SCALING.md` §5.)
- **Name the limit first:** "Today it's one process with one SQLite file, so it could not serve a lakh a day. Conversations must move to a shared store and cases to a server database first." (`SCALING.md` §2, **[NOT BUILT]**.)
- **Push-back:** *"What would a lakh a day cost?"* → "About ₹9.4 lakh a day as built, and about ₹4.8 lakh with rules first and caching. The 50% rules share in that estimate is an assumption that only a field test can confirm." (`SCALING.md` §2 and §6.)

## 3. Four lengths for each question

Pick by the room: one line in a hallway, 20 seconds for a busy judge, 90 seconds at the round table, 3 minutes only if they ask to go deep.

### Q1. The flow
- **One line:** "He talks, Python does the sum, he confirms, we seal it."
- **20 seconds:** "The worker speaks through Wispr Flow, so we receive text. The model tags the numbers he said, Python computes, and we read every number back before any sum. He says yes, the case is sealed with a hash, and he chooses a message, a complaint or a save."
- **90 seconds:** The 20-second version, plus: the model's reply is JSON, and Python stores a number only if the worker actually said it (`README.md`, "What Python enforces"). If the model takes more than 8 seconds or fails, that turn runs on built-in rules (`agent_llm.py`, `TIMEOUT_S = 8`). Vague memory like "5–6 months, five days a week" becomes "about 130 days, correct?" Finish with the sealed case and the three actions.
- **3 minutes:** The 90-second version, plus the code path. `app.py` `run_turn()` → `conversation.step()` (rules) or `agent.turn()` (AI) → `conversation.calculate()` calls `wage_math.calculate_wages()` → `app.py` `respond()` → `audit.seal()` makes the SHA-256. Then the ladder: if the contractor refuses, Stage Two gives the labour office for his district, India Labourline, an NGO and a formal complaint; Stage Three gives a court DRAFT (`ladder.py`).

### Q2. The difference
- **One line:** "We start after the pay was cut, from memory, not from a diary."
- **20 seconds:** "Most of these apps need a record from day one. Ours rebuilds the sum from what the worker remembers, says its assumptions aloud, and only Python calculates."
- **90 seconds:** The 20-second version, plus the three things we can show: the derived-days read-back, citations limited to sections we retrieved (repealed acts are never cited as today's law, `RAG.md`), and the three-stage ladder with sourced contacts (`resources_corpus.json`).
- **3 minutes:** The 90-second version, plus the honest part: about 90 similar public repos exist (`docs/wispr/04-reference/GO_NO_GO_REPORT.md` §2, local only) and we haven't run them. Offer the one-sentence test from Q2's push-back.

### Q3. Who pays
- **One line:** "Never the worker; we'd test NGOs paying per case."
- **20 seconds:** "Free for the worker. We'd test NGOs and helplines paying per case. A full AI voice conversation cost ₹13.08; the rules path costs only the speech."
- **90 seconds:** The 20-second version, plus the cost split (AI about 80%) and the lever: rules first, AI only when needed (`SCALING.md`). Say plainly that nobody pays yet.
- **3 minutes:** The 90-second version, plus the projection table in `SCALING.md` §6 and its assumptions (50% rules share, 10% cache), each marked **[ASSUMED]**.

### Q4. Real users
- **One line:** "Eight testers, contract workers and domestic staff, at three sites in December, all on video."
- **20 seconds:** "871 tests, a published 100-case live run at 69/100, and eight testers, contract workers and domestic staff, at Dadar, Kalyan and Karjat in December, all on video."
- **90 seconds:** The 20-second version, plus 19 of 38 on new wording (`SCALING.md` §3), and what we fixed after the 100-case run (`DOCS/ROUND3_RESULTS.md`).
- **3 minutes:** The 90-second version, plus what happens to the field test: each worker's exact words go into the test set, and the score is reported whether it goes up or down. Then a longer pilot with an NGO.

### Q5. Scale
- **One line:** "Rules first, AI second; the sum never depends on the AI."
- **20 seconds:** "The arithmetic and the record never depend on the model. At scale the rules go first and the AI handles what they can't place."
- **90 seconds:** The 20-second version, plus the infrastructure gap (one process, SQLite) and the cost: ₹9.4 lakh a day as built, about ₹4.8 lakh with the levers.
- **3 minutes:** The 90-second version, plus the speech floor (about ₹1.8 lakh a day for a lakh users even with no AI) and why the 50% assumption is the biggest unknown (`SCALING.md` §6).

## 4. The 90-second demo

Laptop: MacBook with Wispr Flow running. Open https://pagarsaathi.up.railway.app in Chrome. Script source: `DOCS/RECORD.md`.

| Time | Do | Say |
|---|---|---|
| 0:00 | Click **English**. The greeting plays. | "A worker who kept no record." |
| 0:05 | **Fn double-tap #1** in the "Speak here — Wispr Flow" box: "This week I worked 6 days." Press **Continue**. | "I'm dictating with Wispr Flow; the app receives text." |
| 0:15 | **Fn double-tap #2:** "They pay me 5000 a week." Continue. It asks "about 833 a day, correct?" **Fn:** "Yes." Continue. | "It says its assumption aloud." |
| 0:30 | **Fn:** "I also did 7 hours of overtime at 500 per hour." Continue. **Fn:** "I took 3000 advance. I got nothing else." Continue. | — |
| 0:42 | The read-back appears. **Fn:** "Yes." Continue. | "Nothing is calculated until he says yes." |
| 0:48 | **The ₹5,498 card appears.** Point at the "Code on Wages 2019 §17" chip under the line; click it to open India Code. | "Python did every sum. The model only tagged." |
| 0:58 | Tick **Save the case**, click **Do it**. | "Sealed with a hash." |
| 1:05 | Click **Next step**. **Stage Two shows the labour commissioner** office, India Labourline and an NGO, each with a Call button. | "If the contractor refuses, here's where to go, with every contact from its official page." |
| 1:18 | Click **Yes, add to calendar**. **The calendar file downloads.** | "And a reminder next week." |
| 1:25 | Stop. | Closing line (§7). |

If anything stalls, open `/?mode=scripted` and say: "This is the same app on the built-in rules, no AI." It ends at ₹700 (`DOCS/RECORD.md`, "If it stutters").

## 5. Three sentences to say once each

1. **Repealed acts.** Say it when the citation chip opens: "Three of the four wage laws in our corpus — the 1936, 1948 and 1970 acts — were repealed on 21 November 2025, so we cite only the Code on Wages that replaced them." (`RAG.md`)
2. **Section 59.** Say it when someone asks "why would the contractor pay?": "Under Section 59 of the Code on Wages, once a claim is filed, the employer has to prove he paid." (`DOCS/JUDGE_QA.md` Q12)
3. **Field test.** Say it when asked about real users: "In December we tested with eight people, contract workers under contractors and domestic staff from the college, at Dadar, Kalyan and Karjat, each on video." Add results (X of 8 correct, the phrasings that failed, the fix for each) only once they are taken from the videos into `docs/FIELD_TEST_LOG.md`. Today none are, so say no number yet.

## 6. What not to say

| Question | Don't say | Because |
|---|---|---|
| Q1 flow | "The AI calculates the wage." | Python does (`wage_math.py`). |
| Q1 flow | "We use the Wispr Flow API." | No API is used; Flow types into the page on the device (`README.md`). |
| Q2 difference | Anything about HakDaar's features. | No public source found **[UNVERIFIED]**. |
| Q3 pays | "NGOs are paying" or "we have customers." | Nobody pays (`DOCS/JUDGE_QA.md` Q2). |
| Q4 users | Any result figure ("6 of 8 got it right") before it is taken from the videos into the log. | `docs/FIELD_TEST_LOG.md`: eight rows indexed by site and file; words and amounts are in the videos only. |
| Q4 users | "We trained it on worker data." | No model is trained; the corpus is evaluation data. |
| Q5 scale | "It handles 22 languages." | Nine are in the picker; 22 is planned via Bhashini, **[NOT BUILT]** (`README.md`). |
| any | "Court-ready means you can file it as is." | It is a DRAFT; a union organiser or legal-aid volunteer must review it (`ladder.py` `DRAFT_HEADER`). |
| any | "Nine languages, fully verified." | Five were checked on the built-in rules only, with no native-speaker review (`language_status.json`). |

## 7. The closing line

> "He doesn't need to read or write; he only needs to speak. Python does the sum, he confirms it, and he leaves with a number he can stand behind."

(29 words.)
