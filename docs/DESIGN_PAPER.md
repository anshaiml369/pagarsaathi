# PagarSaathi: design paper

## 1. What it is, and what it is not

**PagarSaathi is a voice conversation, built on Wispr Flow, that helps a daily-wage worker rebuild from memory what they are still owed, and turns it into a sealed case and a message to send.**

What it is not:
- a payments app (it never moves money);
- a contractor or payroll app;
- a legal service;
- a speech-to-text engine (Wispr Flow does that on the device).

## 2. The one demo path

This is the live A1 run from [EVALUATION.md](../EVALUATION.md), on the LLM path. The worker speaks each line with Wispr Flow.

| Worker | Agent |
|---|---|
| meri pagar badhao. | Aapki baat samajh gaya, aapki mazdoori badhane ki ichha hai. Aapne kitne din kaam kiya? |
| kuch 5-6 mahine | 5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the? |
| maine kareeb har hafte ke paanch din | 5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai? |
| Hafte mein 7 din mein se 5 din kaam kiye. 5 din | Theek hai, 130 din. Roz ki mazdoori kitni tay hui thi? |
| roz 700 | Achha, roz 700 rupaye tay hue. Ab bataiye, aapko kitna advance mila tha? |
| advance nahi mila | Theek hai, aapko koi advance nahi mila. Ab tak aapko kitna payment mila hai? |
| nabbe hazaar teen sau mile | Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai? … |
| haan | Kul kamaai ikyaanave hazaar. … Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun? |

After this the worker sends the message, and the card shows "Bheja gaya: <time>".

## 3. Three engineering decisions

**(a) Observations plus Python derivation, not LLM arithmetic.** The LLM only tags what the worker said, for example "5-6 months" or "5 days a week". Python (`derive.py`, `wage_math.py`) does every multiplication, and states each assumption out loud for the worker to confirm. A wrong total is the one failure this product cannot have.

**(b) Session state in Python, and the sealed case in SQLite.** The brief named a LangGraph checkpoint per session. This app has no LangGraph, so here is what it actually does:
- The conversation state lives in a Python session that expires after two hours.
- At the result, the case is written to SQLite as one canonical JSON record with a sha256 hash.
- On the next visit, the agent resumes from that saved case with a follow-up question ("manager ne kya kaha?").

The aim was one small, inspectable state machine rather than a framework.

**(c) A provenance badge on every agent line.** It reads, for example, `Text: LLM · Voice: Sarvam` or `Text: Rules · Voice: Recorded`. A volunteer or judge can see which lines a model wrote and which ones Python wrote. The numbers are always Python's.

## 4. Training, testing, evaluation, deployment

- **Training:** nothing was trained or fine-tuned. The LLM is used through a prompt (OpenAI, then OpenRouter). Every improvement is a code or prompt change, measured against the test sets.
- **Testing:**
  - 171 unit tests (`python3 -m pytest`).
  - A 115-case scripted corpus in 8 classes: period not a day count; rate period; deductions and non-cash pay; advance ambiguity; context and emotion; corrections; number formats; dispute and legal.
  - A 20-case held-out set, plus the original 32-case set.
- **Evaluation:** run `python3 evaluate.py --corpus test_corpus.json`. It replays every case against the old and new backends and checks the outstanding amount, the required phrases, and repetition. Live LLM-path runs are recorded verbatim in EVALUATION.md.
- **Deployment:**
  - Railway builds the Dockerfile and auto-deploys `main`.
  - Optional variables: `OPENAI_API_KEY`, `OPENROUTER_API_KEY` and `SARVAM_API_KEY`.
  - With no keys, it falls back to built-in rules, pre-recorded clips and the browser's own voice, and the scripted demo (`?mode=scripted`) still ends at ₹5,500.

## 5. What we cut, and why

- **No guaranteed payment.** The app writes the claim; it cannot make the contractor pay.
- **No two-sided contractor app.** The worker's side is the gap; contractor tools already exist.
- **No eKYC.** Identity checks would add friction and data risk before trust is earned.
- **Not instant: about 1–5 s per turn on the LLM path** (measured live, text only; the Sarvam voice adds more). One model call per turn. That is the price of following a real conversation.

## 6. The first 30 days of a pilot

- Sit with 20 workers through one union or legal-aid partner. Record where the conversation fails, in their words.
- Measure how many cases end in a sent message, and how many of those get paid.
- Fix the top three failure phrases from the pilot, and re-run the corpus after each fix.
