# Judge Q&A

Thirteen questions a judge is likely to ask, each with a short answer. Every claim here comes from the repo. Labels follow the pitch deck: [SOURCED], [UNVERIFIED], [TARGET].

**1. How is this different from a calculator?**
A calculator needs four clean numbers. A worker has "kuch 5-6 mahine, hafte mein paanch din", a contractor who ran away, and an advance they aren't sure counts. PagarSaathi turns that talk into numbers: it states each assumption ("mahine ke 26 kaam ke din"), asks one question at a time, catches contradictions, and reads everything back before it calculates. The arithmetic is the easy part. Then the case is sealed, and the message and complaint draft are written.

**2. Who pays?**
- The worker never pays **[TARGET]**.
- The model we would test is a union or NGO paying about ₹5 per case they run with workers **[TARGET: not agreed with anyone]**.
- Our cost per case with keys is **₹13.08** for one full conversation: ₹11.29 LLM (`gpt-4.1`, the tool-using agent) + ₹1.79 Sarvam voice **[MEASURED: live, 2026-12-01; $1 = ₹85 assumed]**. Every reply carries `cost_estimate`.
- The keyless path costs nothing per case: rules, recorded voice, and the scripted demo.

**3. What if Sarvam fails?**
- The voice falls back in order: the pre-recorded clips for the fixed demo lines, then the browser's own voice. If there is no voice at all, the text stays on screen. Nothing goes silent, and each line's badge shows which voice played.
- If the LLM fails too, that turn runs on the built-in rules, which still reach ₹700 on the demo.
- `?mode=scripted` needs no outside service at all.

**4. Is the worker's memory evidence?**
No, and we don't claim it is. It is a **tamper-evident record**: a structured, timestamped record of what the worker said, confirmed by them at the read-back, and sealed with a SHA-256 hash. The hash shows whether the record was changed later; it does not prove the facts. It is the starting point for a claim to a contractor, a union or the SAMADHAN portal, not a verdict.

**5. Why not just WhatsApp the contractor?**
That's exactly where the conversation ends: the Send button opens WhatsApp with the message already written. What the worker lacks is the exact figure and the words. "Aapne 130 din, 700 roz… baaki ₹700" is harder to brush off than "paise baaki hain".

**6. How do you handle "5-6 months"?**
- The LLM (or the rules) tags it as an observation: a period of 5–6 months, using the upper end.
- Python proposes "5-6 mahine, mahine ke 26 kaam ke din — matlab kareeb 156 din. Sahi hai, ya hafte mein kam din jaate the?"
- Since 8 December 2026 the app first asks for the dates, then the months; those two estimates (26 days a month, 4.33 weeks a month) are a fallback after two "pata nahi", said out loud, and need a yes. Exact dates are counted on the calendar (1 July to 31 December 2026, Monday to Friday, is 132 days).
- If the worker adds "hafte mein 5 din", Python re-derives the fallback 6 × 4.33 × 5 ≈ 130 and asks again. This also works if the worker had already said "haan" to 156; that was fixed tonight in a commit between `v1.0-submission` and `v1.1-submission`.
- Nothing is stored until the worker confirms. All of this passes in the scripted corpus and in live runs **[SOURCED: EVALUATION.md]**.

**7. Is this Wispr Flow or Sarvam?**
Both, in different places:
- **Voice in:** one button on the page (Sarvam Saaras v4 speech-to-text), so a worker needs nothing installed. Wispr Flow dictation works on the same page for anyone who has it.
- **Sarvam Bulbul is the agent's voice out.**

**8. What did you not build?**
- No payment or escrow.
- No contractor-side app.
- No eKYC.
- No filing: the complaint is a draft for the worker or a volunteer to submit, and there is no SAMADHAN API behind the button.
- No speech-to-text model of our own: Sarvam's service does it.
- Full read-backs for Bengali, Tamil and Telugu: these are still beta and read the result in Hindi.
See [LIMITATIONS.md](../LIMITATIONS.md).

**9. How do you know it works?**
- 171 unit tests.
- A 115-case scripted corpus in 8 classes (115/115 passing) and a 20-case held-out set. The first, untuned held-out run scored 95% **[SOURCED: EVALUATION.md]**.
- Live runs on the deployed app: 5 of 5 context lines were acknowledged and reached ₹700, and the combined context-and-numbers line reached ₹700 **[SOURCED: EVALUATION.md, "Live context + derivation, run 2"]**.
- Field test: eight testers, contract workers under contractors and domestic staff (maids) from the college, at Kabutar Khana, Dadar West (4), Shivaji Park, Kalyan (2) and near Universal University village, Karjat (2) in December 2026, recorded on video with consent. `docs/FIELD_TEST_LOG.md` indexes the recordings; the words and amounts are in the videos only, so we quote no number from them. A longer pilot with an NGO is the next step.

**10. What happens in month two?**
- **For the worker:** after a message is sent, the next visit opens with a follow-up ("Pichhle case ke baare mein: manager ne kya kaha?"), by default after 24 hours. A promise like "kal dega" becomes a dated reminder. If nothing happens, the worker can escalate to a complaint draft or a share page for a union volunteer.
- **For us:** month one of a pilot is 20 workers with one partner **[TARGET]**. Month two is fixing the top failure phrases from that pilot, re-running the corpus after each fix, and measuring how many sent messages actually led to payment.

**11. Do you cite the law?**
Yes, for five subjects: minimum wage (Section 5 of the Code on Wages 2019), overtime (14), cuts and advances (18), filing a claim (45) and proof (59). A chip opens the official text. Python says the sentence, only when that section was retrieved, and removes any act or section the model names on its own. We cite today's law: the 1936, 1948 and 1970 acts were repealed on 21 November 2025. No lawyer has reviewed our plain-language sentences yet **[SOURCED: RAG.md]**.

**12. It is only the worker's word. Why would the contractor pay?**
Because of who has to prove what. Under Section 59 of the Code on Wages 2019, once a claim is filed for unpaid or short-paid wages, the burden of proving that the dues were paid is on the employer **[SOURCED: India Code]**. The worker still has to file the claim and show that they worked there; our sealed record helps them state it clearly and early.

**13. Who is the compliance view for, and does anyone use it?**
For a Chartered Accountant or a union organiser who has to check a wage record. It is a demo with sample cases. Nobody uses it or pays for it yet **[TARGET]**. Its strongest legal point is Section 55(3) of the OSH Code 2020: when a contractor does not pay, the principal employer must. That part of the Code covers places with 50 or more contract workers, so it does not reach every small site **[SOURCED: India Code]**.
