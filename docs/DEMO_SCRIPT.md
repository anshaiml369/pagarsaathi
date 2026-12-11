# Demo script: one tiny core, one loop (about 2:30)

The demo shows only four things: **the amount owed, the WhatsApp message, the saved case, the 24-hour follow-up.** Advance requests, general questions and the extra languages stay in the code; they are not pitched.

Open https://pagarsaathi.up.railway.app in a clean Chrome window (bookmarks bar hidden, 1080p). Dictate each worker line with Wispr Flow (Mac: double-tap Fn), then press Next. Say each line once.

| Time | Who | What |
|---|---|---|
| 0:00–0:15 | You | "Daily-wage workers lose pay because they can't prove the sum. PagarSaathi lets them speak in their own language, and Python works out exactly what they're owed." |
| 0:15–0:20 | Screen | Click **English** (or हिन्दी). The greeting plays. |
| 0:20–1:20 | Worker (Flow) | "This week I worked 6 days." · "They pay me ₹5,000 a week." · "I also did 7 hours of overtime at ₹500 per hour." · "I took ₹3,000 advance. I got nothing else." If asked anything else, answer only: "No, nothing else." |
| 1:20–1:30 | Screen | The read-back reads every number. Say **"Yes."** |
| 1:30–1:45 | You | Card: **Owed ₹5,500**. "The LLM only tags what the worker said. Python does every sum: ₹5,000 for the full week + 7 × ₹500 − ₹3,000." |
| 1:45–2:05 | Worker (Flow) | "Do three of them." Click **Do it**: WhatsApp opens with the message; the case is saved (`PS-2026-…`); the complaint draft names India Labourline 1800-833-9020. Come back to the tab, tap **Yes, sent**. |
| 2:05–2:25 | Screen (the loop) | Click **Simulate 24h Follow-Up (Demo)**, click the same language. "24 hours have passed — what did the contractor say?" Worker: **"He refused to pay."** The complaint draft appears with the case hash and India Labourline 1800-833-9020. |
| 2:25–2:35 | You | "Every case is a tamper-evident record. The LLM tags what the worker said, Python does the arithmetic, and the rules path is the guarantee." |

**Assisted mode, if a judge asks "does a worker have Wispr Flow?":** an NGO field worker, a union volunteer or a family member dictates with Flow on the worker's behalf; the worker hears the read-back in his language and says "haan" or corrects it.

**If something stalls:** open `/?mode=scripted` (built-in rules, no LLM, browser voice) and click हिन्दी or English; it plays the compound case to ₹5,500. Say: "This is the same app on the built-in rules, no LLM." If Sarvam has no credits, the browser voice speaks instead; nothing else changes.
