# PagarSaathi: pitch deck (10 slides)

<!-- Every number carries a tag: [SOURCED: …] public source, [MEASURED] our own live runs or tests,
     [TARGET] a plan, not a result. Build the PDF with: python3 scripts/deck_pdf.py -->

## 1 · A worker's week

> **Illustrative story:** a construction helper works 6 days for a contractor at ₹700 a day. He took ₹1,000 advance on Tuesday. On Saturday he is handed ₹3,000 and told "baaki baad mein". He knows he is short. He cannot prove by how much, so the argument ends there.

**PagarSaathi: the worker says what happened, in his own words. Python works out exactly how much is still owed, writes the WhatsApp message to the contractor, and keeps a tamper-evident record.**

*Bolo, hisaab pao.* · Live: https://pagarsaathi.up.railway.app

---

## 2 · The problem

- Daily-wage and migrant workers are paid by word of mouth: days, a daily rate, an advance in between, part payments.
- They lose track: "kuch 5-6 mahine, hafte mein paanch din" is how it is remembered, not a clean day count.
- When they ask, the contractor disputes a verbal claim. With no written sum, the worker gives up the gap.
- Formal routes (labour office, SAMADHAN portal, helplines) start with numbers and paperwork the worker does not have.

---

## 3 · Scale, and why voice now

| What | Number | Source |
|---|---|---|
| Workers at a Thane labour naka | about **500 a day** at most nakas (a worker's estimate) | [SOURCED: Citizen Matters, labour nakas in Thane] |
| Unskilled pay there | **₹400–500 a day** | [SOURCED: Citizen Matters] |
| Cases at one national labour helpline | **3,600+ cases**, **₹8 crore** of wage disputes, July 2021 – June 2022; ₹2.1 crore recovered | [SOURCED: Scroll / IndiaSpend, Aug 2022: India Labourline] |

**Why voice now:** low-literacy workers speak naturally. With Wispr Flow they (or a helper) dictate the story in one of nine languages instead of filling a form, and hear the numbers read back before anything is calculated.

---

## 4 · What workers do today, and why switch

| Today | What goes wrong |
|---|---|
| Memory | Days and advances blur over weeks |
| A paper notebook | Lost, or not believed |
| The contractor's word | He decides what is "baaki" |
| A helpline call | The worker must rebuild the numbers under pressure, on the phone |

**PagarSaathi:** the exact amount owed, a message ready to send, and a saved record with a reference ID, in **under 2 minutes** of talking [MEASURED: the ₹5,498 live demo case].

---

## 5 · Live demo, and assisted mode

**The core:** speak the wages → Python calculates → WhatsApp message + saved record.

- On stage: "This week I worked 6 days. They pay me ₹5,000 a week. 7 hours of overtime at ₹500. I took ₹3,000 advance." → read-back → **₹5,498 owed** [MEASURED: live, gpt-4.1 agent].
- **Assisted mode:** most workers will not have Wispr Flow. An NGO field worker, a union volunteer or a literate family member dictates with Flow on the worker's behalf; the worker hears the read-back in his language and says "haan" or corrects it.
- The read-back is mandatory: nothing is calculated until the worker confirms every number.

---

## 6 · Trust and architecture

- **The LLM never does maths.** `gpt-4.1` (tool-using agent) only tags what the worker said, with the quote. Python (`wage_math.py`, `derive.py`) does 100% of the arithmetic.
- **Rules fallback:** if the LLM fails or is slow, the built-in rules finish the same conversation. That is the guarantee.
- **Monthly and weekly pay, exactly:** a full month is the monthly pay; part of a month is monthly ÷ agreed days × days worked, with the 26-day assumption said aloud when the worker does not give one.
- **Tamper-evident record:** each case is sealed as canonical JSON with a **SHA-256 hash**. Any later edit stops the hash matching. It shows a record was not changed; it is not, by itself, legal evidence.
- **1,015 automated tests pass** [MEASURED: pytest, 2026-12-07].

---

## 7 · Not every question is about wages

- **A router reads the first sentence** and sends it one of three ways: a wage dispute (the main flow), a labour-law question, or off-topic. When unsure, it picks the wage flow. 30 of 30 test questions routed correctly [MEASURED: router tests, 2026-12-06].
- **Law questions:** 25 hand-written answers in English and Hindi, each citing its section of the Code on Wages, 2019 or the OSH Code, 2020 [MEASURED: /health shows 25 entries]. "Maharashtra mein nyuntam mazdoori kitni hai?" → the state fixes the rate, **Section 5**, then "Is your pay short? Shall we work it out?"
- **Works in Hindi script too:** "पीएफ मिलता है क्या?" cites **Section 60**, the same as the Roman question.
- **Off-topic:** a sum is worked out by Python; "who are you" gets an answer; anything else is politely declined, then back to wages.
- **No LLM call on these paths,** so no cost. In other languages it names the section and gives **India Labourline 1800-833-9020** [SOURCED: India Labourline].

---

## 8 · The one loop

1. **Case saved:** reference `PS-2026-####`, hash on the card, listed on "My cases".
2. **24 hours later:** "What did the contractor say?" (the demo button shows it now).
3. **Paid, or a promise** ("kal dega"): logged, with a reminder date on the card.
4. **Still unpaid:** the complaint draft is ready at once, with the case hash and **India Labourline 1800-833-9020** (toll-free).

The worker comes back because the case is still open, not because of a notification.

---

## 9 · First 10 users: Karjat to CSMT

**Done:** 8 testers, contract workers and domestic staff, at Kabutar Khana, Dadar West (4) and Shivaji Park, Kalyan (2) on 5 Dec and near Universal University village, Karjat (2) on 8 Dec, on video with consent; `docs/FIELD_TEST_LOG.md` indexes the recordings. **Still planned:** 2 NGO or helpline staff in assisted mode [TARGET]. Karjat sites (lunch), Thane nakas (Kapurbawdi, Jambhli Naka, Kalwa, after 10:30 am), Kalyan / Dombivli, Saki Naka; partners: India Labourline, YUVA.

| User | Place, date | Language | Short-paid before? | Finished without help? | Number felt right? | Would send WhatsApp? |
|---|---|---|---|---|---|---|
| W1–W8 | Dadar, Kalyan (5 Dec), Karjat (8 Dec) | see the videos: not written down | | | | |

Consent first: no names, faces or numbers recorded without a clear yes. Full script and log: `docs/FIELD_TEST_LOG.md`.

---

## 10 · Viability, and the ask

- **Free for workers.** NGOs, unions and legal-aid helplines pay per case, or per field-staff seat, for a tool that turns a phone call into a calculated, sealed case [TARGET: price set after the pilot].
- **Cost per case: ₹13.08** for one full conversation: ₹11.29 LLM (`gpt-4.1`) + ₹1.79 Sarvam voice [MEASURED: live, 2026-12-01; $1 = ₹85 assumed]. The rules path runs with no LLM cost at all.
- **The ask:** introductions to one labour NGO or helpline for a 4-week pilot with their field staff [TARGET], and Wispr Flow access for assisted-mode volunteers.

*PagarSaathi calculates; it does not enforce. The worker decides what to send.*
