# PagarSaathi

Note: files in this repo name tags, not commit hashes. The `v2.1-submission` tag points at the code submission; main may be one documentation commit ahead, and the code is identical.

**Bolo, hisaab pao.** PagarSaathi works out how much a daily-wage worker is still owed, and helps them ask for it.

- **Who it is for:** daily-wage workers (construction, loading, domestic and farm work) whose rate was agreed by word of mouth and never written down.
- **Voice:** the worker (or a helper) dictates with Wispr Flow into the board on the page, or taps the phone-mic button and speaks, in one of nine languages; the agent answers by voice in the same language.
- **The rule:** the LLM only tags what the worker said; Python does every sum, so the amount owed is never a guess.
- **Then:** the case is sealed with a sha256 hash, and the worker picks any of three actions: a WhatsApp payment request, a complaint draft for the labour office, or saving the case.

What PagarSaathi does not claim is in [`LIMITATIONS.md`](LIMITATIONS.md).

> **Live link (optional bonus):** https://pagarsaathi.up.railway.app — deployed from `main`. If it is ever unreachable, `docker compose up` reproduces the same app locally.
>
> **Open http://localhost:5050** after `docker compose up`. The port is 5050 (declared in docker-compose.yml), not 3000. It is not 5000 because macOS AirPlay Receiver already listens on port 5000.
>
> **Wispr Flow first.** The main page opens on the board "Speak here — Wispr Flow": Wispr Flow on the device (Mac: double-tap Fn; iPhone: the Wispr Flow keyboard) types the worker's words into it, and Continue sends them. Below it, the phone-mic button is the fallback for a phone without Wispr Flow: tap, speak, stop; the recording goes to Sarvam Saaras v4 speech-to-text (`POST /voice`, needs `SARVAM_API_KEY`). Either way the app receives text, and each turn records which path it came by.
>
> <!-- lang-line -->Languages: Hindi, Marathi, Gujarati, English, Bengali, Kannada, Punjabi, Tamil and Telugu. Not offered: Malayalam and Odia — no voice on the TTS model we use (Sarvam Bulbul `v4-flash`). The worker picks the language on the first screen; it is held for the whole session and changes only when the worker asks for another one.<!-- /lang-line -->
>
> <!-- lang-note -->Translation note: every fixed line was written by the build. Hindi, English, Marathi and Gujarati were verified by a live conversation reaching the correct amount. Bengali, Kannada, Punjabi, Tamil and Telugu were verified on the built-in rules (the ₹5,500 test case, typed in each script, no LLM); no live conversation has run in them yet. No native speaker has reviewed any of the nine yet.<!-- /lang-note -->

> **Live app: https://pagarsaathi.up.railway.app** · Backup demo: [`/?mode=scripted`](https://pagarsaathi.up.railway.app/?mode=scripted) · Pitch deck: [`PITCH_DECK.md`](PITCH_DECK.md) · Where each reply comes from: [`docs/PIPELINE.md`](docs/PIPELINE.md) · Demo video: [youtu.be/gl4-iW8rMZs](https://youtu.be/gl4-iW8rMZs) · Internal notes, demo script, Q&A and field log: [`docs/`](docs/)

## The problem

A daily-wage worker (construction, loading, domestic or farm work) agrees a daily rate by word of mouth. At the end of the week the contractor pays "something", minus an advance given earlier. Nothing is written down.

- The worker often can't say on the spot how much is still owed.
- Without a clear figure, a written request is hard to make.
- Formal routes exist, but they start with paperwork. The government's [SAMADHAN portal](https://samadhan.labour.gov.in) takes unpaid-wage claims, for example.

## The user

A daily-wage worker who speaks Hinglish or another offered language (see Languages), has a phone, and may not be comfortable typing or doing the sums under pressure. A union or NGO volunteer helping that worker is the second user.

## The solution: one flow

```
Worker taps and speaks (or uses Wispr Flow) → text → agent asks: days? rate? advance? paid so far?
→ agent reads all four back: "Sahi hai? Overtime ya katauti thi to woh bhi bataiye." → "Haan"
→ Python calculates and seals the case (sha256) → agent reads every line, then:
  "Message bhejun, escalate karun, ya sirf case save karun?"
     message  → preview → green "WhatsApp par bhejein" → card shows "Bheja gaya: <time>"
     escalate → a Hinglish complaint draft with the hash, for SAMADHAN or the labour office
     save     → the case stays on the card with its hash
→ 24 h after sending: "Pichhle case ke baare mein: thekedar ya manager ne kya kaha?"
```

- **Python does all the arithmetic** in [`wage_math.py`](wage_math.py):
  - `expected = days × rate + overtime_hours × overtime_rate − deductions` (overtime and deductions are optional, and only if the worker mentions them at the read-back)
  - `received = advance + payments`
  - `outstanding = max(0, expected − received)`
  - No model ever calculates.
- **The read-back is mandatory.** Nothing is calculated until the worker says "haan". "Nahi" starts the questions again.
- **Unclear answers** get the same question again in simpler words. After two misses the case is flagged *needs assistance*:
  - For advance or payments, the agent records zero, says so, and moves on. The worker can correct it at the read-back.
  - For days or the daily rate, it keeps asking, with a hint to get help, because those can't be guessed.
- **Nothing owed:** the agent says *"Hisaab ke hisaab se koi paisa baaki nahi hai"*, and no send button appears.
- **WhatsApp is a plain link** (`https://wa.me/?text=…`), with no WhatsApp API. The worker picks the contractor's chat and presses send.

## How the worker's voice gets in

Wispr Flow is the primary demo input path. The product receives text from Wispr Flow on the device — the Mac double-tap Fn, or the iPhone Wispr Flow keyboard. The microphone button is the fallback for a worker whose phone does not have Wispr Flow. Every turn records which path was used, and the case view shows it. This build was made by dictating every prompt through Wispr Flow.

**The fallback: the phone-mic button.** Tap and speak; 2 seconds of silence, or a second tap, ends the answer. The audio is turned into text by the language's provider in [`providers.py`](providers.py) (Sarvam Saaras v4 today). The recording is not kept; its sha256 is stored with the turn and sealed in the case record. A recording with no speech in it is never sent.

**The main way: Wispr Flow.** It is OS-level dictation on the device; it types into the board on the page:
- **Mac:** double-tap Fn.
- **iPhone:** the Wispr Flow keyboard.

The words land in the board and Continue sends them. This path gives the app text, so it needs no Wispr Flow API key and no speech-to-text service.

Setup steps are in [`docs/WISPR_FLOW_SETUP.md`](docs/WISPR_FLOW_SETUP.md).

**How voice works.**
- **Voice in** is Wispr Flow dictation on the device into the board, or the phone-mic button (Sarvam Saaras v4) as the fallback.
- **Voice out** is Sarvam, which speaks the agent's lines.
- **With no speech-to-text key, or a blocked microphone,** the page says so in the worker's language and links to `/?mode=text`. The button never pretends to listen.
- **Without `SARVAM_API_KEY`,** only voice out changes: recorded clips play, then the browser's own voice.

| Part | With keys | With no keys |
|---|---|---|
| Voice in | The "Bolo" button (Sarvam Saaras v4) or Wispr Flow | Wispr Flow, or typing at `/?mode=text`: the button needs `SARVAM_API_KEY` |
| Deciding what to say next | A tool-using LLM agent (OpenAI `gpt-4.1`, or OpenRouter) reads the whole conversation and chooses each move: ask, follow up, clarify, respond to what the worker volunteered (hospital, a loan, "3 saal"), answer an off-topic question, rephrase | Built-in Hinglish rules: digits, Roman, Devanagari, "nahi mila", plus answers for hospital, loan, years, "ek hafta" |
| Maths | `wage_math.py` (Python) | Same |
| Voice out | Sarvam Bulbul, a natural voice per language | Pre-recorded Sarvam clips for fixed lines, then the browser's own voice |

**Every line shows its source.** A small grey badge under each agent line reads, for example, `Text: LLM · Voice: Sarvam` or `Text: Rules · Voice: Recorded`. Worker lines read `Wispr Flow / typed`. The full pipeline, with the exact model and voice names, is in [`docs/PIPELINE.md`](docs/PIPELINE.md).

**The LLM decides the conversation, never the money.** Each turn it returns an action, the line to say, the numbers it heard and any new context, as JSON. Python stores a number only if the worker actually said it, adds multiple amounts, blocks any line that states an amount the worker did not say, never lets the same line repeat, moves on after one ask and two rephrases of a number, stops at 12 turns, and always runs the "Sahi hai?" read-back before the maths. If the LLM fails or takes over 8 seconds, that turn uses the built-in rules (this 8-second limit is the agent path's; the tool loop has its own, described above). The full contract and guards are in [`docs/PIPELINE.md`](docs/PIPELINE.md#the-dialogue-policy-llm-path).

### A real conversation (LLM path)

```
Agent:  Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?
Worker: Bhai thekedar ne poore paise nahi diye, kya karun?
Agent:  Chinta mat kijiye, main aapki madad karunga. Kitne din kaam kiya tha aapne?
Worker: Monday se Saturday tak kaam kiya
Agent:  Achha, aapne Monday se Saturday tak 6 din kaam kiya. Roz ki mazdoori kitni tay hui thi?
...
Worker: Nahi, rate 800 tha
Agent:  Theek hai, aapka roz ka rate 800 rupaye hai. Confirm karta hoon: chhe din, aath sau roz, ... Sahi hai?
```

### The tool loop (`AGENT_LOOP=1`)

With `AGENT_LOOP=1` set, typed and spoken turns go to a tool-using loop ([`agent_loop.py`](agent_loop.py)) instead of the agent path above. The model chooses one tool at a time: `ask`, `save_fact` (every fact in the message in one call), `calculate`, `search_law` (law sections, or contacts with the worker's district first), `send_whatsapp`, `draft_complaint`, `save_case` and `done`. Python still does every sum and writes every draft. It has at most 20 tool calls and 30 seconds per worker turn; a real-model run on 11 December 2026 averaged 5.4 s a turn (12.8 s at most). If no model answers (no key, no credit, network down), that session moves to the agent path and the rules, and is never sent a server error. `/?mode=scripted` and someone in danger never go through the loop. Unset `AGENT_LOOP` (or set it to `0`) to switch it off.

## How the agent decides what to ask

**Measured improvement** ([EVALUATION.md](EVALUATION.md), 32 held-out cases): slot accuracy **86.7% → 100.0%**, math correctness **75.0% → 100.0%**, context acknowledgement **0% → 83.3%** (v2 → v3, the same run). The first held-out v3 run, before one round of fixes, scored 97.7% slots and 90.6% math; repetition stayed at 0.0%. Architecture choice: [ARCHITECTURE.md](ARCHITECTURE.md).

There is no fixed question order. Each turn the LLM gets the **frame** (the four numbers, `context_notes`, `unresolved`, `last_question`, `turn_count`) and the whole conversation, and returns:

```json
{"action": "ask_slot | follow_up | clarify | acknowledge_context | handle_off_topic | rephrase | conclude",
 "target_slot": "days | rate | advance | payments | none",
 "agent_text": "...", "agent_text_hi": "...",
 "extracted": [{"slot": "rate", "value": 650, "confidence": "high"}],
 "context_delta": "4 days in hospital", "intent": "yes | no | other"}
```

| Action | Worker said | Agent replied |
|---|---|---|
| `ask_slot` | "roz ke 650 bole the" | "Rozana 650 rupaye the, samajh gaya. Kya aapko kaam ke dauran ya pehle koi advance mila tha?" |
| `follow_up` | "pichhle mahine ka baaki hai" | "Samajh gaya, pichhle mahine ka paisa baaki hai. Us mahine mein kitne din kaam kiya tha?" |
| `clarify` | "manager se 2000 ka loan liya tha" | "Samajh gaya. Kya woh 2000 rupaye aapki mazdoori mein se kaate gaye hain?" |
| `acknowledge_context` | "maine wahan 3 saal kaam kiya" | "Teen saal ka saath hai. Jis time ka paisa baaki hai, jaise pichhla hafta ya mahina, usme kitne din kaam kiya?" |
| `handle_off_topic` | "aap kaun ho waise?" | "Main PagarSaathi hoon, aapki madad ke liye. Ab bataye, aapko ab tak kitna payment mila hai?" |
| `rephrase` | "samjha nahi" | "Main aapki madad karna chahta hoon. Aapne kitne din kaam kiya tha? Sirf din ka number batayein, jaise 6 din." |
| `conclude` | "teen hazaar" (the last number) | "Aapko ab tak 3000 rupaye aur mile hain." + Python's read-back: "Confirm karta hoon: chhe din, saat sau roz, paanch sau advance, teen hazaar paid. Sahi hai?" |

These are real replies from live and evaluation runs, so the exact words vary from run to run.

**What Python enforces** (`conversation.step_policy`):
- A number is stored only if the worker said it, and Python adds multiple amounts.
- A line is blocked if it states an amount the worker didn't say.
- The same line, or the same question with nothing new, never comes twice in a row.
- Each number gets 1 ask and 2 rephrases, then Python moves on and marks it `unresolved`. Advance and payments are then assumed ₹0 and flagged.
- After 12 turns the agent stops and points to a union or India Labourline (1800-833-9020).
- The read-back always comes before the maths.

**Days come from the calendar, not from a rule of thumb.** Date arithmetic uses Python's calendar module — exact days between dates, exact weekdays in a month, exact weeks. The app asks for dates or months, never for arithmetic. When the worker cannot give dates, the app states the assumption out loud and asks for confirmation before calculating. For "5-6 mahine, hafte mein 5 din" it asks "Kis tareekh se kis tareekh tak kaam kiya?", then the months; "1 July 2026 se 31 December 2026" is 132 working days, Monday to Friday ([`calendar_utils.py`](calendar_utils.py), [`dates_talk.py`](dates_talk.py)). Only after two "pata nahi" does it say "Main mahine ke 4.33 hafte maan raha hoon — kareeb 130 din. Sahi hai, ya aap exact bata sakte hain?", and the 130 counts only after a yes.

Each `/turn` reply carries `action` and `policy_source` (`llm` or `fallback`).

## Run locally

You need Python 3.11.

```bash
pip3 install -r requirements.txt
```

```bash
python3 app.py
```

Open http://127.0.0.1:5050. No `.env` is needed.

**Saved cases (SQLite).** The path is `DB_PATH` (or the older `DATABASE_PATH`). Unset, it is `/data/pagarsaathi.db` when `/data` exists and is writable, else `./pagarsaathi.db`. On Railway, attach a volume mounted at **`/data`** (Service → Volumes) so saved cases and their reference IDs survive a redeploy; the live app runs this way. The dev server uses port 5050, not 5000, because macOS AirPlay Receiver already listens on port 5000.

## Run with Docker

```bash
docker compose up
```

Open http://localhost:5050. The container listens on 5000 and docker-compose.yml maps it to host port 5050, because macOS AirPlay Receiver holds port 5000. To use another host port: `HOST_PORT=8080 docker compose up`.

## The audit layer

A finished case is a **tamper-evident record** that a union volunteer or a labour officer can check. It is not legal evidence by itself: the hash shows whether the record was changed after it was made.

- **Sealed at the result.** When Python calculates, the case becomes one canonical JSON record: the slots, expected, received, outstanding, the full transcript with a timestamp on every turn, the language, `created_at`, `policy_source` (LLM or fallback) and `node_path` (the states the conversation went through). Its **sha256** is stored with it in `wage_cases` (`case_json`, `case_hash`) and is never overwritten.
- **The card shows the first 12 characters** of the hash. The caption is honest: a hash does not stop anyone editing the database, but any edit makes the hash stop matching, so the change can be detected. `GET /state` recomputes it (`hash_verified`).
- **Three choices, by voice:** "Message bhejun, escalate karun, ya sirf case save karun?" Python reads the choice words ("bhejo", "escalate", "sirf save") before the LLM.
- **Sent.** Tapping the WhatsApp button calls `POST /mark-sent`, which stores `sent_at`. The card shows "Bheja gaya: <time>".
- **Follow-up (the one loop).** The browser keeps the last case id (localStorage). If that case was sent more than 24 hours ago (`FOLLOWUP_AFTER_H`), the next visit opens with "what did the contractor say?". The reply goes into `followup_log`. "Kal dega", "parson", "agle hafte" set `commitment_date`, and the card shows a reminder chip. If the contractor refused ("mana kar diya", "he refused to pay"), the reply is logged as unpaid and the complaint draft comes back at once, with the case hash and India Labourline 1800-833-9020.
- **"Simulate 24h Follow-Up (Demo)".** A button on the result screen and on `/case/<ref>` opens that follow-up now, for a demo: saved case → "24 hours have passed — what did the contractor say?" → "he refused" → the draft. Nothing else changes; without the button, the 24-hour rule holds.
- **Escalate.** A Hinglish complaint draft with the days, rate, amounts, the send date, follow-ups and the full hash, addressed to the Labour Commissioner / SAMADHAN portal. It is text to copy. **Nothing is submitted for the worker; there is no complaint API.**
- **Share with a union or legal aid.** `GET /case/<id>/share` is one printable page (Print → PDF) with the case, the hash, the calculation, the transcript, follow-ups and the draft, plus a copy button.

## Field test
Eight testers across three sites — Kabutar Khana, Dadar West (4); Shivaji Park, Kalyan (2); near Universal University village, Karjat (2) — tested PagarSaathi in December 2026. The testers were contract workers under contractors and domestic staff from the college, not students. Every conversation was recorded on video with verbal consent. The videos and photos are on the founder's device and are not in this repository. The field log, docs/FIELD_TEST_LOG.md, indexes each recording by site and file name. Names and exact times were not recorded; the videos are the primary evidence.

- No result from the videos is claimed until it is written into the log.
- What is in this repo: the code, the tests, the written corpora, the field log. What is not in this repo: the recordings, the worker names, the phone numbers, any face or voice of a worker.
- Consent was taken verbally before each conversation. Workers can ask for their row to be removed, and it will be.

## Privacy

- **Unfinished conversations:** the numbers heard so far (no transcript, no hash) are kept as a draft for 7 days, shown only in the same browser, and removed when the case is confirmed or deleted.
- **Local SQLite only.** Finished cases are in one SQLite file on the server (`pagarsaathi.db`). There are no accounts, no analytics, no tracking scripts and no third-party logging of cases.
- **Outside calls, only with keys:** the worker's recording goes to Sarvam to be turned into text (PagarSaathi does not keep it, only its hash), the text goes to the LLM provider (OpenAI or OpenRouter) to decide the next line, and the agent's line goes to Sarvam to be spoken. The scripted demo sends no case data anywhere. The page itself loads two fonts from Google Fonts and the Motion animation library from jsDelivr; if either fails, it falls back to system fonts and no animation and still works.
- **The worker can delete the case.** Say "mera case delete karo" (or tap "Case delete"). The agent asks "Pakka case delete karun? Yeh wapas nahi aayega." and deletes only after a spoken "haan". The row is removed from SQLite (a hard `DELETE`, not a flag).
- On Railway the SQLite file lives on the service's disk. A redeploy without a volume starts a new file.

## Languages

The language sentence and the translation note at the top of this README are generated, not written: `generate_lang_line.py` builds both from [`language_status.json`](language_status.json).

- **The gate.** A language is offered only if (a) `verify_languages.py` got more than 2000 bytes of audio from the live `GET /voice-check/<code>`, (b) every fixed line, the read-back and the result are in that language's own script, and (c) one full live conversation reached ₹700 (`live_e2e`). [`languages.py`](languages.py) lists each speaker and its doc source.
- **Evidence, not a setting.** Nine languages verified end to end today: Hindi, English, Marathi, Gujarati, Bengali, Kannada, Punjabi, Tamil, Telugu. Sarvam supports 11; Malayalam and Odia have no speaker on Bulbul v4-flash. The production path to all 22 scheduled languages is Bhashini, the Government of India API — a registration step, not a rebuild. What "verified" means here: the voice check passed and a full case reached the right amount, in a live LLM conversation for the first four and on the built-in rules for the other five. Their lines were written by the build and have not been reviewed by native speakers. `GET /health` reports the counts (9 verified, 11 supported).
- **The spoken flow** has been run live with recorded clips in Hindi and English. Marathi and Gujarati were verified with text input; their speech-to-text has not been checked with a native speaker.
- **Towards all 22 scheduled languages.** The planned route is Bhashini (Government of India). It is **not connected**: `providers.py` has an empty slot for it. Adding it means registering, writing one adapter class, and translating and testing each language; the conversation and the maths stay as they are.

## The compliance view, and documents to take along

**`/compliance`** is a demo of the checking side, for a Chartered Accountant or a union organiser. Sign in with `ca@example.com` / `demo1234`. It lists sample cases and the cases saved **in the same browser**: wage, amount outstanding, hash, citations, actions and date. Each case opens with its calculation, transcript, citations and full hash, and an audit PDF. The password is public, so the page never shows any other worker's case. Real use would need real accounts and the worker's consent for each case.

**The business idea (a plan; nobody pays today).** The CA view is the B2B compliance layer. The worker never pays. Unions would pay per case, CAs for a verification seat, and ethical contractors for compliance protection. The same record serves all sides of the dispute.

From a saved case the worker can download:
- **The portfolio PDF**: case ID, hash, calculation, conversation, citations, actions, dates and the helpline, for a union volunteer to take to the labour office.
- **A complaint draft** for the Labour Commissioner's office. Complaint drafts are gated behind confirmation, citation, and seal. They are templates, not legal advice, and each one says so at the top.
- **A calendar file**, when the contractor has promised a date ("manager kal dega") or the worker asks to be reminded ("mujhe yaad dilana": a week later). It opens in the phone's own calendar.

## Three-stage escalation

Stage one: the worker sends a message, drafts a complaint, saves the case. Stage two: if the contractor refuses, the app retrieves the labour commissioner contact for the worker's district, an NGO, the helpline, and a formal complaint, and offers a follow-up calendar. Stage three: if stage two fails, a court-ready complaint template with the DRAFT header and a 30-day reminder. Every resource carries a source URL. No contact number is invented.

The stage ladder is a choice the worker makes, not an automatic escalation.

The app drafts the complaint and gives the worker the government portal link. It does not submit on the worker's behalf. Filing requires the worker's identity and consent, and no public API exists for that.

- **Where the resources come from:** [`resources_corpus.json`](resources_corpus.json), 15 entries opened on 5 December 2026: the Maharashtra Commissioner of Labour offices for Mumbai, Thane, Kalyan, Bhiwandi and Raigad (copied from the department's own contact page), India Labourline, the state grievance portal, e-Shram, the construction workers' welfare board, five NGOs and the state legal services authority. They sit in the same TF-IDF index as the law (`rag.retrieve(..., kinds=("law", "resource"))`).
- **Left out because the page did not load from our network that day:** SAMADHAN, the Chief Labour Commissioner's site and Jan Sahas. No labour court or claims authority per district could be verified, so Stage Three says "appropriate authority for [district] — see [the labour department's contact page]".
- **The 30-day reminder is an assumption,** marked "assumed" on screen and in the calendar file: no filing deadline was found in the sources.
- **By voice:** "aagey", "next step" or "contractor nahi de raha" opens Stage Two; "ab bhi nahi hua" or "court jaana hai" opens Stage Three, in all nine languages. The labour volunteer's view (`/compliance`) shows each case's stage and its history with times.

## The law behind an answer

Ask "overtime ka double milta hai kya?" and the reply names the section: "Code on Wages 2019, Section 14…", with a small chip that opens the official text on India Code.

- **200 sections** from five acts, cut from the official PDFs, each with a page link ([`legal_corpus.json`](legal_corpus.json)).
- **Only today's law is cited.** The Minimum Wages Act 1948, the Payment of Wages Act 1936 and the Contract Labour Act 1970 were repealed on 21 November 2025. They are in the corpus, marked repealed, and never quoted as current.
- **No invented sections.** Python says the cited sentence. Every reply is checked, and a sentence naming an act or section that was not retrieved is removed before the worker sees it.
- It is information, not legal advice, and no lawyer has reviewed the plain-language sentences. Details and limits: [`RAG.md`](RAG.md). Costs at scale: [`SCALING.md`](SCALING.md).

## Helpline

India Labourline: **1800-833-9020** (`tel:18008339020`). The number 1800 1800 999 is Aajeevika Bureau's own Labour Line, not India Labourline.

The result card, the complaint draft and the case page have a tap-to-call link captioned "India Labourline (toll-free)" (in the session language), plus the SAMADHAN portal. Only numbers we could source are used:
- **India Labourline 1800-833-9020** (`tel:18008339020`), a helpline for informal workers that helps recover unpaid wages ([The Leaflet](https://theleaflet.in/india-labourline-launched-a-new-national-labour-helpline-to-serve-indias-informal-workers), [The Mooknayak](https://en.themooknayak.com/labourer/india-labour-line-helps-788-laborers-to-claim-outstanding-wages-of-rs-1-crore-34-lakhs)).
- **SAMADHAN portal** (https://samadhan.labour.gov.in), the Ministry of Labour's portal for wage claims.

## What happens without keys

Everything in the core flow works:
- the page,
- the conversation,
- the maths,
- the spoken replies (browser voice),
- the WhatsApp message,
- the scripted demo.

`GET /health` returns `{"status": "ok", "llm": false, "voice": false, "stt": false, "stt_providers": [], "tts_providers": [], "languages_verified": 4, "mode": "keyless", "missing": [...]}`, and the page shows a banner naming the missing keys. (`stt` is an old field that stays false: `/turn` takes text. `stt_providers` says whether the microphone button works.) Keys in `.env` (see `.env.example`) or in Railway → web → Variables switch on the LLM conversation and the Sarvam voice.

## Modes

- `/`: normal use. Tap **Bolo** and speak, or dictate with Wispr Flow. No text field is shown; a wrong number is corrected by saying the right one.
- `/?mode=text`: the same flow with a text box, for typing or for a blocked microphone.
- `?debug=1` (with any mode): shows the `node_path` (the states this conversation went through), the policy source, the language and the full hash under the card, and logs every audio event in the console.
- `/?mode=scripted`: the backup demo. It types each demo answer into the box as Wispr Flow would and presses Continue by itself, playing the compound case: 6 days this week, ₹5,000 a week, "6 days a week normally" (the answer to Python's days-a-week question), 7 hours of overtime at ₹500 an hour, a ₹3,000 advance and nothing else, then "Yes". It ends at ₹5,500 (₹5,000 for the full week + 7 × ₹500 − ₹3,000) in Hindi, English, Marathi and Gujarati. It always uses the built-in rules and the browser's own voice, so it sends nothing to an LLM or voice service and runs the same every time (the page still loads its fonts and Motion from CDNs). The recorded clips in `static/demo` were made for the earlier script; `scripts/make_demo_audio.py` re-records them for these lines when a Sarvam key is set.

The rules path responds in under 100 ms. The LLM path is a network call and takes 3–8 seconds; the demo uses the rules path for speed.

## API

`POST /turn` with JSON `{session_id, text}` returns `{agent_text, speak_text, state, done, case_data, facts, context_notes, citations, calendar, action, policy_source, node_path, language, voice_lang, case_hash, case_hash_short, sent_at, choice, conflict, prior_case}`.
- Leave out `session_id` to start a conversation; the agent speaks first. Add `prior_session` to get the follow-up question when that case was sent more than 24 hours ago, and `language` to fix the language.
- `POST /voice` (multipart `audio`, `session_id`, `language`): one spoken answer, at most 30 seconds. Returns the `/turn` reply plus `{transcript, audio_sha256, agent_audio_b64, case}`.
- `GET /case/<ref>/portfolio.pdf`, `GET /case/<ref>/complaint-draft.pdf` (or `.txt`; 409 with what is missing until the gate is met): only for the browser that saved the case. `GET /reminder/<session_id>.ics`: the calendar file.
- `POST /mark-sent {session_id}`: the worker tapped Send; stores `sent_at` (`{session_id, event: "sent"}` on `/turn` still works).
- `GET /state?session_id=`: live state, `node_path`, the transcript, and the sealed case with `hash_verified`.
- `POST /escalate {session_id}`: the complaint draft. `GET /case/<session_id>/share`: the one-page share sheet.
- States: `START → ASK_DAYS → ASK_RATE → ASK_ADVANCE → ASK_PAYMENTS → CONFIRM [→ ASK_EXTRAS → CONFIRM] → CALCULATE → READ_RESULT → ASK_SEND → SHOW_PREVIEW → DONE`, plus `FOLLOWUP` and `CONFIRM_DELETE`.

## Tests

Full testing report with before/after metrics: [docs/TESTING_REPORT.md](docs/TESTING_REPORT.md).

```bash
pip3 install -r requirements-dev.txt
```

```bash
python3 -m pytest
```

There are 114 tests. They need no network or keys (the LLM is faked). They cover:
- the three required wage cases: (6, 700, 500, 3000) → 700; (5, 800, 0, 4000) → 0; (10, 500, 200, 3000) → 1800;
- the demo conversation and Wispr-style text (digits, ₹, Devanagari);
- the mandatory confirm step;
- re-ask, then *needs assistance*;
- multiple payments added in Python;
- "pata nahi" not being read as ₹0;
- the nothing-owed path;
- the LLM policy path: hospital, loan and "3 saal" handled as context, off-topic questions, a number the worker never said being refused, a total never spoken, no line repeated, Python stepping in when stuck, several facts in one sentence, corrections at the read-back, Python adding amounts, "haan" never read as ₹0, falling back to rules when the LLM fails;
- the rules path without keys: "3 saal" and "ek hafta" not stored as days, "teen saal" never read as money, hospital and loan acknowledged, no line repeated;
- the v3 guards: two rephrases then move on, the 12-turn cap with the help line, no repeated question, the backstop for tagged numbers, the acknowledgement kept before the read-back, the scripted demo ending at ₹5,500;
- "so far" not being read as "sau";
- several amounts in one answer without keys ("6 din, 700 roz" is 6 days and ₹700, not 706);
- Hinglish error pages, and the `/health` fields;
- the audit layer: the hash is stored, verifies, and is never overwritten, and an edited record fails; `/mark-sent` and `/state`; the follow-up after a simulated 25 hours (and none after 2), with "kal dega" setting tomorrow's date; the escalation draft and share page carrying the hash; delete only after a spoken yes, and the row really gone;
- the three choices; a contradiction ("6 din", later "5 din") asked about with both values kept, and an explicit "nahi nahi, 5 din" taken without a question;
- language detection, switching the voice and the lines, Devanagari regional number words ("सहा", "सातशे") and spellings ("ॲडव्हान्स"), a policy line in the wrong script replaced, the base language staying put, the toggle, and the language gate (`tests/test_languages.py`);
- overtime and deductions: the maths, the read-back again, and the four-number path unchanged.

## Built with

- **Flask** (Python 3.11) and **gunicorn**
- **Wispr Flow**: OS-level dictation, the second way to speak
- **Browser SpeechSynthesis**: the agent's voice
- **OpenAI `gpt-4.1`**, with **OpenRouter** as backup: the optional conversational layer; it never calculates
- **Sarvam Bulbul `bulbul:v4-flash`**: the agent's voice, one speaker per language (live, and the 7 recorded clips made for the earlier scripted demo)
- **Sarvam Saaras v4**: speech-to-text for the microphone button. (Saaras v3 was used offline, to check that the recorded clips say the right words.)
- **Railway**: hosting
- **SQLite**: finished cases, in the `wage_cases` table, with the sealed JSON and its sha256
- **The page**: one hand-written `static/style.css` (CSS custom properties, no framework), EB Garamond + Figtree from Google Fonts, and [Motion](https://motion.dev) from jsDelivr for the transitions. Design tokens, contrast table and accessibility checklist: [`ARCHITECTURE.md`, "Visual design spec"](ARCHITECTURE.md#visual-design-spec-merged-from-designmd). UI test matrix and its screenshots: `scripts/ui_matrix.py`, `scripts/contrast.py`, [`screenshots/`](screenshots/)
- **Docker**
- Built with **Wispr Flow + Claude Code**

### Optional LLM fallback

The **Hugging Face Inference API** is a documented alternative LLM provider: any OpenAI-compatible chat endpoint can be added to `agent_llm.providers()`. It is **not wired by default**.

## Claims and sources

| Claim | Status | Source |
|---|---|---|
| Unpaid wages are a real, recurring problem. In a survey of 950 rescued bonded labourers, more than half had not been paid. | SOURCED (survey of rescued bonded labourers, not all daily-wage workers) | NCCEBL survey, reported by [The Quint](https://www.thequint.com/jobs/migrant-bonded-labour-abolition-rescued-workers-dalit-adivasi-obc-rehabilitation-survey-data-latest-news) |
| Much of India's services workforce is informal, with limited social security. | SOURCED | NITI Aayog, [*India's Services Sector: Insights from Employment Trends* (2025)](https://www.niti.gov.in/node/2028) |
| A government route exists for unpaid-wage claims (Payment of Wages Act, Minimum Wages Act). | SOURCED | [SAMADHAN portal](https://samadhan.labour.gov.in) |
| Wispr Flow supports Hinglish dictation, including romanised output. | SOURCED | [wisprflow.ai/india](https://wisprflow.ai/india), [Wispr Flow blog](https://wisprflow.ai/post/supporting-languages) |
| Existing wage apps are built for the employer or contractor, not the worker. PagarBook lists 10M+ downloads. | SOURCED (app listings) | [PagarBook](https://pagarbook.com/), [AppBrain listing](https://appgoblin.info/apps/com.gyantech.pagarbook) |
| India Labourline (1800-833-9020) is a helpline for informal workers that helps recover unpaid wages. The agent names it after 12 turns. | SOURCED (one web search; check before a pilot) | [The Leaflet](https://theleaflet.in/india-labourline-launched-a-new-national-labour-helpline-to-serve-indias-informal-workers), [The Mooknayak](https://en.themooknayak.com/labourer/india-labour-line-helps-788-laborers-to-claim-outstanding-wages-of-rs-1-crore-34-lakhs) |
| How many workers are short-paid each week, and by how much | UNVERIFIED | No reliable national figure found |
| Speaking is faster than typing for this user | UNVERIFIED | Not measured |

## Indian voice test kit

`test_kit/` measures where dictation fails in Indian languages, at normal and low volume, using a 100-sentence corpus. It does not train anything and does not change the product. It is the first build cycle of the voice test kit proposed for Wispr Flow in India. Run `measure.py` on a filled CSV to produce the report.

- `schema.csv`: the columns. `sample.csv`: eight made-up rows to test the script, not measurements.
- `COLLECTION.md`: how to collect the sentences, with the consent line. `FINDINGS_TEMPLATE.md`: the two-page report, placeholders only.
- `python3 test_kit/measure.py file.csv` writes `test_kit/REPORT.md`. It runs offline and uses `jiwer` if installed, otherwise its own word-level Levenshtein.

## Known limits

- **WhatsApp popup verification is by human click in production; the automated test records popup_blocked_by_automation when the browser blocks it.**
- **WhatsApp does not return to the conversation after send; it returns to the chat list.** PagarSaathi confirms the send with a one-tap prompt when the worker returns to the tab, and copies the message to the clipboard so it can be pasted if the deep link is blocked.
- **Numbers are formatted in the session language** (`i18n.format_money`) and read by that language's voice. Mixed-language number strings are a bug.
- **Monthly wage mode.** A full month is the monthly pay itself (no rounding drift). A stated day count in a month is `round(monthly pay ÷ agreed working days × days worked)` (`wage_math.calculate_monthly`); the agreed working days default to 26 only when the worker does not say them, and the read-back says so.
- **It calculates; it does not enforce.** The message is sent by the worker, if they choose to.
- **Simple cases only:** one daily rate. Overtime and deductions are optional extras at the read-back; half days and a bonus are not handled.
- **No accounts.** Conversations in progress live in server memory (one gunicorn worker); finished cases go to SQLite. The follow-up depends on the same browser keeping the case id.
- More in [`LIMITATIONS.md`](LIMITATIONS.md).
- **Field test results not written down.** Eight testers (contract workers under contractors and domestic staff (maids) from the college) were tested in December 2026; [docs/FIELD_TEST_LOG.md](docs/FIELD_TEST_LOG.md) indexes the recordings, and each worker's words and result are in the videos only. Real dictation will bring new phrasings. The LLM handles more of them than the built-in rules, and the read-back catches what either gets wrong.
- **Cost per case, measured:** one full on-camera conversation (the ₹5,500 case, live, 2026-12-01) cost **₹13.08**: ₹11.29 of LLM (`gpt-4.1`, 62,503 input + 971 output tokens over the agent's tool rounds) and ₹1.79 of Sarvam voice (895 characters). Rates: gpt-4.1 $2 / $8 per 1M tokens, Sarvam ₹2 per 1,000 characters, $1 = ₹85 (assumption). Every reply carries `cost_estimate`; `GET /state` shows it too. Most of it is the agent re-reading its prompt each tool round.
- **Voice fallback.** If Sarvam fails (no credits / 402, a 5xx, a timeout, no key) the reply has no audio and the page speaks it with the browser voice for the session language (`hi-IN`, `en-IN`, `mr-IN`, `gu-IN`); no error is shown and the turn is not blocked. With no voice for the language, the line stays on screen, silent.

## License

MIT. See [LICENSE](LICENSE). The field-test recordings and worker data are not in this repository and are not public.

## Files

| Path | What it is |
|---|---|
| `app.py` | Flask: `GET /`, `POST /turn`, `POST /mark-sent`, `POST /escalate`, `GET /state`, `GET /case/<id>/share`, `GET /health`, `GET /voice-check/<code>` |
| `audit.py` | Canonical case JSON, sha256 seal and verify, follow-up dates, escalation draft, share text |
| `language.py`, `i18n.py` | Language detection; the translated fixed lines |
| `languages.py`, `verify_languages.py`, `generate_lang_line.py`, `language_status.json` | The 11 Sarvam languages and their speakers; the live voice check; the generated language sentence |
| `LIMITATIONS.md` | What PagarSaathi does not claim |
| `conversation.py` | The frame and states, the built-in Hinglish reader, and the guarded LLM policy turn (`step_policy`) |
| `agent_llm.py`, `prompts/policy.txt` | The optional LLM dialogue policy: chooses the next move and writes the line |
| `docs/PIPELINE.md` | Exactly where each line's text and voice come from, in each mode |
| `ARCHITECTURE.md` | Why an LLM policy plus a frame, and not a trained RNN or LSTM |
| `evaluate.py`, `test_cases.json`, `docs/TEST_SET.md`, `EVALUATION.md` | The 32-case test set, the harness, and the measured v1 → v2 → v3 results |
| `legacy/` | v1 (tag `v1-original`) and v2 (tag `v2-current`) conversation logic, frozen for the evaluation only |
| `wage_math.py` | All arithmetic, as pure functions |
| `hinglish_numbers.py` | Number words, both ways (4200 ⇄ "chaar hazaar do sau") |
| `rag.py`, `legal_corpus.json`, `RAG.md` | Finding the section of law, the official text, and the check on every citation |
| `compliance.py`, `templates/compliance.html` | The CA / union demo view |
| `case_pdf.py`, `static/fonts/` | Portfolio, audit and complaint-draft PDFs (Mukta and Noto Sans fonts, SIL Open Font License) |
| `reminders.py` | Promised dates and the calendar file |
| `SCALING.md` | Measured cost per turn and the projection for lakhs of users |
| `providers.py` | Speech providers: which service listens and speaks for each language, and which languages are verified |
| `sarvam_tts.py` | Sarvam voice |
| `database.py` | SQLite `wage_cases`: `save_case()`, `get_case()`, `mark_sent()`, `add_followup()`, `delete_case()` |
| `templates/index.html`, `static/app.js` | The one screen |
| `docs/WISPR_FLOW_SETUP.md` | Mac and iPhone setup |
| `PITCH_DECK.md`, `docs/DEMO_SCRIPT.md` | Pitch and demo |
| `docs/TESTING_REPORT.md` | Every test run, with commands to reproduce, raw outputs and live transcripts |
| `docs/JUDGE_QA.md` | Thirteen likely judge questions, answered |
| `docs/DESIGN_PAPER.md` | The product, the demo path and the three engineering decisions, in two pages |
| `ARCHITECTURE.md` ("Visual design spec") | Visual design spec: tokens, components, touch targets |

The repo history contains an earlier unrelated prototype. The submission is the code on `main`; see ARCHITECTURE.md for the current design.

Built for the Scaler × Wispr Flow 'India Runs on Voice' hackathon, Round 2. Product and code by anshaiml369, with review from two teammates.
