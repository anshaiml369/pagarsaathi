# What PagarSaathi does not claim

PagarSaathi works out a number and helps the worker act on it. This page lists what it cannot do, so nobody relies on it for more.

## It does not enforce anything

- **We do not guarantee payment.** The WhatsApp message is a request. The contractor can ignore it.
- **The complaint draft is only a draft.** Nothing is filed for the worker. There is no SAMADHAN or labour-office API behind the Escalate button; the worker or a volunteer copies the text and files it.
- **The law it cites is a pointer.** It names one section of the Code on Wages 2019 in plain words, with a link. No lawyer has reviewed those words, and state rules and judgments are not covered ([RAG.md](RAG.md)).
- **It is not legal advice.** The figure is arithmetic on what the worker said. Whether the agreed rate was legal (for example, below the minimum wage) is not checked.

## The hash shows changes; it does not prevent them

- The sha256 hash makes any later edit to the stored case detectable: recompute it and it no longer matches. It does not stop anyone from editing the database, and it does not prove the worker's numbers are true.
- The hash is not anchored anywhere outside our server (no timestamping service, no blockchain). Someone who controls the server could change a case and its hash together. Its value comes from the worker keeping the short hash (on the card, in the WhatsApp message they sent, in the complaint draft) and checking it later.

## The numbers are only as good as the conversation

- **Everything comes from the worker's memory.** There is no attendance record, no contractor data and no document check.
- **The read-back is the safety net.** The LLM can mishear; Python only accepts numbers the worker said, and the worker confirms all of them before any maths. A worker who says "haan" to a wrong read-back gets a wrong figure.
- **Days are counted from dates only if the worker gives them.** The app asks for the dates, then the months; after two "pata nahi" it uses a stated estimate (4.33 weeks or 26 working days a month, 6 days a week) and needs a yes. "Hafte mein 5 din" with dates is counted as Monday to Friday, and the read-back says so; a worker who worked other days says which. Holidays inside the dates are not taken out. Bengali, Kannada, Punjabi, Tamil and Telugu are not asked for dates yet. They keep the stated-estimate read-back for a period. Hindi, English, Marathi and Gujarati get the full date questions.
- **Three divisors are asked, not assumed.** A weekly wage is divided by the days the worker says they normally work in a week (asked; ₹833 a day only for 6). A monthly wage for part of a month is divided by the month's working days: from the calendar if the worker names the month, from the worker's own count, or a stated 26 that needs a yes. Overtime said per week in a month uses that month's calendar weeks, the weeks the worker says, or a stated 4.3 that needs a yes. In the same four languages only. When a worker's week is longer than normal, the app asks how the extra day was paid; a different amount shows in the read-back as a bonus line, not as a day rate.
- **Simple cases only:** one daily rate, plus optional overtime and deductions. Half days, several rates in one week, piece rates and bonuses are not modelled.
- **Contradictions are caught only on the LLM path,** when a number changes without a word like "nahi" or "galat". The rules path takes the first value it heard.

## Measured, but small

- The before/after numbers in [EVALUATION.md](EVALUATION.md) come from **32 scripted cases written by us**. That is a small set, and the scripted worker does not adapt. The first held-out v3 run was 97.7% slot accuracy and 90.6% maths correctness; later runs, after one round of fixes, were higher.
- **Field test results not written down.** Eight testers (contract workers under contractors and domestic staff (maids) from the college) were tested in December 2026 at Kabutar Khana, Dadar West (4) and Shivaji Park, Kalyan (2) on 5 December, and near Universal University village, Karjat (2) on 8 December, on video with consent. [docs/FIELD_TEST_LOG.md](docs/FIELD_TEST_LOG.md) indexes the recordings by site and file; each worker's words and the amount the app showed are in the videos only, so no result from them is claimed. Real dictation will bring phrasings we have not seen.

## Languages

- **Full:** Hindi / Hinglish and Marathi.
- **Beta languages:** the five named in the dates line above.
- The Bengali, Kannada, Punjabi, Tamil and Telugu UI lines are unreviewed by native speakers.
- The case stages (the badge, the explainer above My cases, the filter and the stage line on the result card) are written in Hindi, English, Marathi and Gujarati. On My cases and the case page, Bengali, Kannada, Punjabi, Tamil and Telugu show the Hindi text, which has not been reviewed for those languages; their result card shows no stage line, because a session in those languages is held to its own script.
- Language detection reads text only (the script and a few common words). It can be wrong on short or mixed messages; it falls back to Hindi, and the toggle overrides it.

## Voice

- **Speech-to-text can mishear,** more so with noise or a strong accent. On the main page the worker sees and hears what was understood at the read-back and corrects it by speaking. It has been tested with computer-made voices in Hindi and English, not with real workers or a noisy site. The microphone button needs a Sarvam key and the internet.
- The agent's voice needs a Sarvam key for anything beyond the recorded demo clips; without it the browser's own voice speaks, and some browsers have no Hindi or Marathi voice.

## Privacy and storage

- Cases are stored in one SQLite file on the server, with no accounts and no analytics. That also means **no backup**: on Railway, a redeploy without a volume starts a new file.
- With keys set, the worker's recording goes to Sarvam (we keep only its hash), the words go to the LLM provider (OpenAI or OpenRouter) and the agent's lines go to Sarvam. The scripted demo makes no outside call.
- The follow-up works only in the same browser: the case id is kept in that browser's storage.
- Delete removes the row from our database. It cannot remove a WhatsApp message the worker already sent, or text a volunteer already copied.

## Cost

- The cost per case in the pitch deck is an estimate from list prices and typical turn counts, not a measured bill. Sarvam's own pages give two different text-to-speech prices, so that part is labelled [UNVERIFIED].
