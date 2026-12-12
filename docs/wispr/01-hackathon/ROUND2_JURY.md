# PagarSaathi: Round 2 jury kit

Round 2 is a business pitch to a jury of seven, scored 25% each on four things: problem and market, competitive edge and adoption, technical depth, and risks. The demo is not scored. This kit has four parts: the 5-minute pitch, the likely questions from each judge, the one-page leave-behind, and eight sentences to memorise.

Labels: **[SOURCED]** a public source, with its URL; **[MEASURED]** our own runs or tests, with the file; **[TARGET]** a plan, not a result; **[FOUNDER]** a fact about the founder or a private record, not in the repo. Every number used here is traced in the "Where each number comes from" table at the end.

---

## Part 1 · The 5-minute pitch

About 700 words, so roughly five minutes at a normal pace. After each paragraph, *Scores:* names the criterion it is speaking to. Say the prose; skip the notes.

On the fifth of December I stood at Kabutar Khana in Dadar West with my phone camera running. Four workers tried PagarSaathi there that afternoon: contract workers paid in cash, by word of mouth. The video is on this phone. I am not going to quote you their amounts, because nobody wrote them down. That is the whole problem.

> *Scores: Problem.*

A daily-wage worker in India is paid by memory. The days, the rate, the advance on Tuesday, the part payment on Saturday. When he is short-paid there is no record, so there is no proof, and without proof there is no route to a labour office. 5.73 crore construction workers alone are registered with the state welfare boards, according to the Ministry of Labour. And since November 2025, the OSH Code makes the principal employer liable when a contractor does not pay, for sites with fifty or more contract workers. The law is ready. The worker's numbers are not.

> *Scores: Problem and market.*

PagarSaathi fixes the numbers. The worker speaks, in Hindi, Marathi, English or six other languages. A model only tags what he said: days, rate, advance, payments. Python does every rupee of the arithmetic. Then the app reads each number back, and nothing is calculated until he says yes. He gets four things: a WhatsApp message to the contractor with the exact amount, a complaint draft for the labour commissioner, the phone numbers of his district labour office and an NGO, and a case record sealed with a SHA-256 hash, so any later change shows.

> *Scores: Technical depth.*

Three things make this hard to copy. Every rupee is computed in Python, never by a model. Every legal citation is retrieved from 200 sections taken from official India Code PDFs, not generated. And the rules path, with no model, no key and no network, finishes 100 of 100 test conversations and 1,000 of 1,000 in our larger set.

> *Scores: Technical depth and competitive edge.*

The worker never pays. The organisations that already fight for him do. A union or NGO pays per case it runs with workers; our working figure is ₹5 a case, not yet agreed with anyone [TARGET]. A chartered accountant who has to check a wage record pays for a verification seat, and an ethical contractor pays for proof that his sites are compliant. I have not priced those two yet; the pilot sets them [TARGET].

> *Scores: Problem and market.*

Others are near this space. PagarBook has more than ten million downloads, and it is good. But it is the employer's ledger; it does not leave the site with the worker. WorkerSaathi, on lablab.ai's public hackathon pages, is a voice-first legal-aid navigator. I have not used it, so I will not describe its flow. HakDaar was in the cohort, but I found no public page to check. Here is the difference: they help a worker petition, and we help him build the record a petition needs.

> *Scores: Competitive edge and adoption.*

Eight people tested it: four at Dadar West and two at Shivaji Park in Kalyan on the fifth, and two near Universal University in Karjat on the eighth. They were contract workers and domestic staff, not students, recorded on video with consent. Two failures taught me the most. A real Hinglish complaint, a monthly wage of ₹2,000, was read as ₹2,000 a day, so the app showed ₹24,000 earned instead of ₹1,200; now it asks how many days were worked and never converts a rate silently. And long, bundled sentences lost their last clause, the one that said "nothing paid"; now it keeps the last clause.

> *Scores: Competitive edge and adoption (proof of demand).*

Here are the risks, before you ask. One: no model has been trained; the training plan is written, the data is not collected. Two: off-script, the AI conversation can repeat itself; it sits behind a switch, a Python guard now replaces any repeated line, and the rules path is the fallback. Three: nine languages are verified, not twenty-two; Bhashini is the planned route. Four: the last click is the worker's. WhatsApp has no consumer API, so we open the message and he presses send.

> *Scores: Risks and challenges.*

My ask is one pilot: twenty workers, one union, four weeks [TARGET]. We measure four things: did he finish without help, did the number feel right, did he send the message, and was he paid. The prize money funds model and voice credit for that pilot, transcribing the field videos into test cases, and a native-speaker review of the five unreviewed languages.

> *Scores: all four.*

A worker at Kabutar Khana should not need a notebook to be paid what he earned. Thank you.

> *Scores: Problem.*

---

## Part 2 · What each judge is likely to ask

These are the ground to cover, not a script: three likely questions per judge, with first-person points for each answer, 120 words at most. Answer in your own words.

### Vaishak Prashanth, VP, Nexus Venture Partners

**1. What is the market size, and how do you reach the first thousand users?**
5.73 crore construction workers are registered with state welfare boards (PIB, January 2025), and that is only one sector. I don't sell to them one by one. Unions, NGOs and helplines already meet them every day: India Labourline alone handled 3,600+ wage cases in a year. One union with field staff is a few hundred workers. The first thousand comes from three or four partners, starting with a four-week pilot of twenty workers [TARGET].

**2. Why now?**
The labour codes took effect on 21 November 2025. The old acts are repealed and the OSH Code puts liability on the principal employer. Voice models now work in Indian languages at about ₹2 a turn. Two years ago neither was true.

**3. What does success look like in a year?**
Partners paying per case, and a measured share of sent messages that ended in payment. I don't have that number yet. The pilot is how I get it [TARGET].

### Dhruv Jain, AI Investor, PeakXV

**1. Why won't this become a feature inside WorkerSaathi or PagarBook?**
A chat window is easy to add. The hard parts aren't chat. First, a deterministic engine that turns "kuch 5-6 mahine, hafte mein paanch din" into a confirmed number, with 100/100 and 1,000/1,000 on the rules path and no model. Second, a law corpus of 200 sections from India Code, with the acts repealed in 2025 excluded. And PagarBook is the employer's ledger. It can't be the worker's evidence against the employer without changing whose side it is on.

**2. Where exactly is the AI?**
It reads and tags what the worker said. It never adds, never cites from memory, and never decides the amount. If it fails, the rules finish the same turn.

**3. What would you train?**
A small extraction model, once there are 10,000+ real consented utterances. Today there are none transcribed. I won't pretend otherwise.

### Gajendra Jangid, Co-founder, Cars24

**1. What are the unit economics?**
- Today, one full voice conversation with the AI costs ₹13.08 (₹11.29 model, ₹1.79 voice; measured on the live site, 1 December).
- The rules path costs no model money; only the voice is left, about ₹1.80.
- With rules first and caching, the projection is about ₹4.80 a conversation (SCALING.md).
- My target price is ₹5 a case, paid by a union or NGO [TARGET]. At today's ₹13 that price loses money. Routing by rules first is what makes it work, and that routing is not built yet.

**2. Why does the CA pay?**
They have to check a wage record anyway. A sealed, itemised case with the law section attached saves them reconstruction time. That price is not set [TARGET].

**3. What's the CAC?**
Close to zero per worker, because the union brings them. The real cost is partner sales. I haven't measured it.

### Kaushik Srinivasan, AI Investor, Together Fund

**1. How are you using Wispr Flow?**
Two ways, and I'll be exact. I built the product with Wispr Flow, and in the demo it's the input: you dictate, and the app receives text. But a worker at Dadar doesn't have Wispr Flow on his phone. So the runtime speech-to-text for the worker's own microphone is Sarvam. The Wispr Flow API wasn't required for this. The Wispr team confirmed that to me in writing [FOUNDER: bring that email]. Wispr Flow fits best in assisted mode, where a union volunteer dictates on the worker's behalf.

**2. Why Sarvam and not one provider?**
Sarvam covers Indian-language speech on a cheap phone, with no install. If it fails, recorded clips and the browser voice take over.

**3. What did voice change in the design?**
The read-back. Speech mishears, so every number is spoken back and confirmed before any sum.

### Suhas Motwani, Co-founder, The Product Folks

**1. What did the eight workers actually say?**
There's no verbatim quote in the log, and I won't make one up. Nobody wrote their words down; they're on the videos, not yet transcribed. What I can say is what broke. A real Hinglish complaint about a monthly wage was read as a daily one, and long sentences lost the "nothing was paid" at the end. Both are fixed, and now the app asks how many days were actually worked.

**2. Who is the user: the worker, or the union?**
The worker uses it; the union pays. Assisted mode exists because many workers won't type or install anything.

**3. What would make a worker come back?**
An open case. Twenty-four hours later the app asks what the contractor said, and "kal dega" becomes a dated reminder.

### Kiran Bangalore, Partner General Manager, Microsoft

**1. What breaks at a million users?**
Three things, honestly:
- It runs as one process, with open conversations in memory. They need a shared store such as Redis.
- Cases are in one SQLite file with no backup. That needs Postgres.
- Model cost: about ₹9.4 lakh a day at one lakh users if nothing changes (SCALING.md).

The scale story is the rules path. It's plain Python with no per-use fee, so the model is called only when the rules can't place what was said. None of that routing is built yet.

**2. How do you know the numbers are right?**
1,285 automated tests. The rules path passes 100/100 and 1,000/1,000. On 38 new phrasings it got 19 the first time, and I report that too.

**3. What about privacy?**
No accounts and no analytics. Only a hash of the voice recording is kept. Delete removes the case.

### Amar Srivastava, CEO Online BU and Group CPO, Scaler

**1. Why should Scaler back this?**
I'm nineteen [FOUNDER] and I built this alone. I took it to three sites and eight workers, on video. The part I'm proudest of isn't the AI. It's the rules path: it works with no model, every claim is labelled sourced, measured or target, and the failures are published next to the wins. That's how I engineer.

**2. What did you learn that you didn't expect?**
Workers don't give four tidy numbers. They tell a story with a hospital stay and a loan in it, and the software has to keep the story and still get the sum right.

**3. What would you do with six more months?**
Run the pilot, transcribe the field videos into test cases, put the rules first in the routing, and get native review for five languages.

---

## Part 3 · The one-page leave-behind

This is page 1 of `ROUND2_JURY.pdf`.

**PagarSaathi: a worker speaks, Python works out what the contractor owes, and the worker gets a message, a complaint draft, contacts and a sealed record.**

- **Problem:** daily-wage workers are paid by word of mouth, so a short payment leaves no record, no proof and no route.
- **Edge:** we build the worker's own record. Every rupee is computed in Python and every legal citation is retrieved from India Code.
- **Depth:** the model only tags words. The rules path finishes 100/100 test conversations with no model, and each case is sealed with SHA-256.
- **Risks:** no trained model yet; nine of twenty-two languages; the AI conversation is off by default behind a switch; the worker makes the last WhatsApp click.

| Figure | Value | Label |
|---|---|---|
| Construction workers registered with state welfare boards | 5.73 crore | [SOURCED] PIB, January 2025 |
| Field testers | 8 testers, 3 sites | [MEASURED] docs/FIELD_TEST_LOG.md |
| Rules path, no model | 100/100 | [MEASURED] test_runner_100.py |
| Price per case to a union or NGO | ₹5 | [TARGET] |

**Competition, in one line:** they help a worker petition; we help him build the record a petition needs.

**The ask, in one line:** one pilot with one union, twenty workers, four weeks [TARGET].

**Links:**
- Live: pagarsaathi.up.railway.app
- Code: github.com/anshaiml369/pagarsaathi

---

## Part 4 · Eight sentences to memorise

Each is under 25 words.

1. **Problem:** A daily-wage worker is paid by memory, so when he is short-paid there is no record, no proof and no route.
2. **Problem risk:** The law already makes the principal employer liable; what the worker lacks is the number.
3. **Edge:** They help a worker petition; we help him build the record a petition needs.
4. **Edge risk:** PagarBook is the employer's ledger; it cannot become the worker's evidence without changing sides.
5. **Depth:** The model only tags words; Python computes every rupee, and the rules path passes 100 of 100 with no model.
6. **Depth risk:** No model is trained yet, and I will not claim one until real consented data exists.
7. **Market:** The worker never pays; a union pays about five rupees a case, a target we will test in one pilot.
8. **Scale risk:** At scale the rules go first and the model second, because the arithmetic never depended on the model.

---

## Where each number comes from

| Number | Source |
|---|---|
| 5.73 crore registered BoCW workers | [SOURCED] PIB, Ministry of Labour, January 2025: https://pib.gov.in/PressReleasePage.aspx?PRID=2092732 |
| OSH Code 2020 s.55(3), principal employer pays; 50+ contract workers | [SOURCED] India Code, via docs/JUDGE_QA.md Q13 |
| Labour codes in force, old acts repealed 21 Nov 2025 | [SOURCED] CHAPTER.md; docs/JUDGE_QA.md Q11 |
| 8 testers: Dadar West 4, Kalyan 2 (5 Dec); Karjat 2 (8 Dec) | [MEASURED] docs/FIELD_TEST_LOG.md |
| 100/100 and 1,000/1,000 on the rules path | [MEASURED] test_runner_100.py, eval_runner.py, 12 Dec 2026 |
| 1,285 automated tests | [MEASURED] pytest, 12 Dec 2026 |
| 200 law sections | [MEASURED] legal_corpus.json |
| 38 new phrasings, 19 finished first time | [MEASURED] SCALING.md §3 |
| ₹2,000 a month read as a day; ₹24,000 instead of ₹1,200 | [MEASURED] CHAPTER.md, "What happened on the ground" |
| ₹13.08 per conversation (₹11.29 model + ₹1.79 voice) | [MEASURED] PITCH_DECK.md slide 10; docs/JUDGE_QA.md Q2 |
| about ₹1.80 voice per conversation; ₹9.4 lakh a day at 1 lakh users | [MEASURED / LIST PRICE] SCALING.md §1–2 |
| about ₹4.80 a conversation with rules first and caching | [ASSUMED] SCALING.md §6 (₹4,825 for 1,000 users) |
| ₹5 a case | [TARGET] docs/JUDGE_QA.md Q2 |
| 20 workers, 1 partner, 4 weeks | [TARGET] docs/JUDGE_QA.md Q10; PITCH_DECK.md slide 10 |
| PagarBook 10 million+ downloads | CHAPTER.md, "Looking honestly at other tools" (no URL in the repo) |
| India Labourline 3,600+ cases, July 2021 – June 2022 | [SOURCED] PITCH_DECK.md slide 3 (Scroll / IndiaSpend, Aug 2022) |
| about ₹2 a turn for voice and model | [MEASURED] SCALING.md §1 (₹1.96 a turn) |
| 10,000+ utterances needed to train | CHAPTER.md, "Where the limits sit today" (10,000–50,000) |
| Founder aged nineteen; Wispr team's written note | [FOUNDER] not in the repo; bring the email |

Not used, because they have no source: a price for the CA seat, a price for contractor compliance, and any field-test pass rate.
