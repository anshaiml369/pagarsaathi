# Field test log: first 10 users, Karjat to CSMT

Target: **10 workers tested by 7 Dec 2026**, plus **2 NGO or helpline staff** who try assisted mode (they dictate with Wispr Flow for the worker; the worker hears and confirms the read-back). Everyone is reachable on the Central line. The best place is the labour naka, where workers wait in the morning.

Fill one row per worker the same evening. Leave a cell empty rather than guess. This table becomes the "First 10 users" slide.

## Where to go

| Place | How to reach | When | Why |
|---|---|---|---|
| Construction sites around Karjat | Walk or auto from home | Lunch break, about 1–2 pm | Closest. Thane workers say they travel to Kalyan, Bhiwandi, Badlapur and even Karjat for work ([Citizen Matters](https://citizenmatters.in/labour-naka-ecosystem-thane-construction-worker-mumbai-informal/)) |
| Thane nakas: Kapurbawdi, Jambhli Naka, Kalwa | Central line to Thane, then bus or auto | Arrive 7 am; talk from about 10:30 am | A worker there estimates most Thane nakas get about 500 workers a day; those not hired leave around 12–12:30 pm ([Citizen Matters](https://citizenmatters.in/labour-naka-ecosystem-thane-construction-worker-mumbai-informal/)) |
| Kalyan and Dombivli nakas | Central line, 1 hour from Karjat | Morning | On the line; ask auto drivers or site supervisors for the naka |
| Saki Naka, Kurla | Central line to Kurla, then auto | Morning | A large manufacturing and recycling hub with a labour naka (IDR) |
| India Labourline (1800-833-9020) | Email Contactus@Indialabourline.org | Email on 2 Dec | Staff who handle wage cases can judge if the numbers help them |
| YUVA (Kharghar, Navi Mumbai) | Thane, then the Trans-Harbour line | Email first | Works with construction workers in Mumbai and Navi Mumbai and runs a labour helpline |

## The 6-step consent-first script

1. **Go in pairs, in daylight.** Never talk to workers while contractors are hiring (7–9:30 am): a worker you hold up can lose the day's work.
2. **Offer chai and introduce yourselves** (Hindi): *"Hum students hain. Ek app banaya hai jo batata hai ki thekedaar ne kitna paisa baaki rakha hai. 5 minute dekhoge? Aapka naam ya number hum nahi lenge."*
3. **Ask first, before the app:** *"Pichhle mahine kabhi poora paisa nahi mila? Kaise yaad rakhte ho kitna baaki hai?"* Write the answer down: it fills the alternatives slide.
4. **Let them use it.** They speak; if they can't, you dictate with Wispr Flow (assisted mode) and they confirm the read-back. Don't help unless they are stuck for 30 seconds.
5. **Ask 3 questions:** *"Number sahi laga? Kya ye message thekedaar ko bhejoge? Kya agle mahine phir use karoge?"*
6. **Consent before any recording.** Take verbal consent on audio or video first. Never record a face, a name or a phone number without a clear yes. Do not write names in this log.

## The log (W1–W10)

| User | Place, date | Language | Trade, pay per day | Short-paid before? | Finished without help? | Number felt right? | Would send WhatsApp? | Words that broke the app |
|---|---|---|---|---|---|---|---|---|
| W1 | | | | | | | | |
| W2 | | | | | | | | |
| W3 | | | | | | | | |
| W4 | | | | | | | | |
| W5 | | | | | | | | |
| W6 | | | | | | | | |
| W7 | | | | | | | | |
| W8 | | | | | | | | |
| W9 | | | | | | | | |
| W10 | | | | | | | | |

**NGO / helpline staff (assisted mode)**

| Who (role only) | Organisation | Date | Did assisted mode work? | Would field staff use it? | What they asked for |
|---|---|---|---|---|---|
| N1 | | | | | |
| N2 | | | | | |

## Phrasings to add

Copy the worker's exact words here, one conversation per row, lines separated by ` / `, with the amount the worker is really owed (work it out with them, by hand). No names, no phone numbers. Then run `python3 scripts/add_field_phrasings.py --from-log docs/FIELD_TEST_LOG.md`: each row goes into `test_corpus_holdout.json` (fix 13) and is checked on the built-in rules.

| User | Worker's lines (separate with " / ") | Really owed (₹) | Notes (place, date) |
|---|---|---|---|
| W1 | | | |
| W2 | | | |
| W3 | | | |

## Email to NGOs and the helpline (send 2 Dec)

> **Subject:** Student project to help workers calculate unpaid wages — 15 minutes of feedback?
>
> We built PagarSaathi, a voice tool where a worker speaks in Hindi, Marathi or Gujarati and gets the exact amount still owed, a WhatsApp message to the contractor, and a saved record. Python does all the maths. We're finalists in the Scaler × Wispr Flow hackathon (13 Dec) and want feedback from people who handle wage cases. Could one of your field staff try it for 15 minutes, online or in person? Link: https://pagarsaathi.up.railway.app
