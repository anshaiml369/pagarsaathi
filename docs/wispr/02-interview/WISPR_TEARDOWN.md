# Wispr Flow in India: a diagnosis

A problem to bring to the interview, not a pitch. Source: the founder's teardown "Wispr Flow in India — Problems, Limits and Fixes" (1 December 2026, `docs/wispr/04-reference/` on the founder's machine, not in git) and the public sources it cites. Statuses are copied from that teardown unchanged.

**Sources**
- [TC] TechCrunch, "Voice AI in India is hard — Wispr Flow is betting on it anyway", 9 May 2026: https://techcrunch.com/2026/05/09/voice-ai-in-india-is-hard-wispr-flow-is-betting-on-it-anyway/
- [LX] Laxis, "Wispr Flow review 2026" (published by a competitor; cite only for facts others also report): https://www.laxis.com/blog/wispr-flow/
- [FN] Fieldnotes, "Wispr Flow review": https://fieldnotes-guide.com/en/wispr-flow-review
- [WF] Wispr Flow India page: https://wisprflow.ai/india

## 1. The thesis

India gives Wispr about 14% of global installs but only about 2% of in-app revenue [TC]. Usage there is about 50:50 desktop and mobile, against about 80:20 desktop-heavy in the US [TC], so India is already a phone market for Flow. Wispr says it wants Indian households, a price of ₹10–20 a month, and Indian languages beyond Hindi within 12 months [TC]. The gap between installs and revenue is the problem worth bringing: why Indian users install Flow but don't pay or stay on mobile, and one prototype that measures one reason.

## 2. Nine problems

"Verified" means a public source shows it. "Test" is a hypothesis to check with users before the interview; never present it as fact.

| # | Problem | Evidence | Status | Fix to propose |
|---|---|---|---|---|
| 1 | Installs don't turn into revenue in India | 14% of installs, about 2% of revenue [TC] | Verified | Sachet pricing by UPI (for example ₹10 a week), plus a family plan, toward Wispr's own ₹10–20 a month goal |
| 2 | People won't speak private messages aloud in public | The founder's own observation (no date or place recorded) | Test | A low-voice mode tuned for whispered and murmured speech |
| 3 | No offline mode on patchy networks | Every transcription runs on Wispr's servers; dictation stops without a connection [LX] | Verified | Queue the audio offline and transcribe when back online, with a clear "will send when connected" state |
| 4 | Indian languages beyond Hindi | Wispr plans English–Indian-language switching beyond Hindi over the next 12 months [TC] | Verified gap | Offer real Marathi and Gujarati code-mixed test sentences as an evaluation set |
| 5 | Trust after the screenshot episode | Context Awareness sent active-window screenshots to the cloud without clear disclosure; Wispr apologised, rewrote the policy and switched to reading text near the cursor [LX] | Verified, partly fixed | A one-screen privacy explainer in Hindi and other Indian languages |
| 6 | Reliability and heavy resource use | 2.7/5 on Trustpilot vs about 4.8 on the iOS App Store; complaints of worse reliability after the trial, Windows freezes, about 800 MB memory [LX] | Verified | A performance budget for low-RAM Android phones and laptops, measured on 2–3 budget devices |
| 7 | Recent regressions | Changelog noted slower dictation, lower accuracy and sign-in trouble (17 June 2026) and swapped words (24 June) [FN] | Verified, fixed | Ask how they catch Indian-language regressions before release; offer a test-set approach |
| 8 | Non-tech and older users need help to set up | New users are often set up by younger family members [TC] | Verified | A "set up for family" link: one tap, settings pre-filled |
| 9 | Mass users send voice notes, not text | Indian users rely heavily on voice notes and multilingual messaging [TC] | Test | Show where Flow beats a voice note: the receiver can read and search it, and it works in group chats and forms |

Rows 5 and 6 rest on [LX], a competitor. Before the interview, confirm the screenshot episode and the Trustpilot rating in a second source, or drop the detail **[UNVERIFIED in a non-competitor source]**.

## 3. The three to fix first

| Problem | Evidence | The fix | Size | What it unlocks |
|---|---|---|---|---|
| #4 Languages beyond Hindi | [TC], Verified gap | The Indian voice test kit (§4): measured error rates for Hinglish, Marathi–English and Gujarati–English | 4 days (teardown's estimate) | Wispr's stated "languages beyond Hindi" goal gets a ready evaluation set built from real code-mixed sentences |
| #2 Low voice in public | Test (not yet evidence) | The test kit's low-volume pass first. Build a low-voice mode only if the numbers show a gap | 0 extra days to measure (inside the kit); about 3 days to prototype a capture setting **[ESTIMATE]** | Households and commuters: dictation on a bus without being overheard |
| #3 Offline | [LX], Verified | Queue audio locally, send on reconnect, show "will send when connected" | About 3 days for a browser prototype outside Flow **[ESTIMATE]** | Field staff and families on patchy networks; this is where PagarSaathi's users are |

Why these three: they can all be tested without Wispr's code, two of them map to Wispr's stated goals [TC], and #2 has to be proven before anything is built for it. #1 (pricing) matters most for revenue, but it's a business decision a candidate can only suggest, not prototype.

## 4. The prototype: the Indian voice test kit

**Steps** (from the teardown):
1. **Collect** 100 real code-mixed sentences: 25 each in Hinglish, Marathi–English, Gujarati–English, and Hindi with numbers and names. Write down what each person meant.
2. **Dictate** each sentence twice through Flow on an Android phone: once at normal volume, once low.
3. **Measure** word error rate per language and per volume with the `jiwer` Python library. Note each error type: wrong number, wrong name, wrong script, dropped word.
4. **Report** in two pages: a table of error rates, the 10 worst failures, and 3 fixes.

**Timeline:** 4 days. Day 1: collect. Day 2: dictate. Day 3: measure. Day 4: report.

**What it needs:** an Android phone with Flow, ten people, one CSV (`sentence_id, language, speaker, volume, reference, flow_output`), and one Python script.

**What you can say when it's done:** "Low-voice dictation is X% worse in Marathi–English than at normal volume." X is your own measured number. Until it is measured, there is no number to say.

## 5. Three sentences for the interview

- **Thesis:** "India gives you about 14% of installs and about 2% of revenue; I want to help close that gap, starting with how Indians actually speak." (26 words)
- **Prototype:** "I dictated 100 real code-mixed sentences through Flow, at normal and low volume, and measured the errors per language; here are three findings." (24 words; true only once the kit is done)
- **Offer:** "I'd like to run this kit for one more language each month and hand your team the sentences and the error table." (23 words)

## 6. What not to say

- Don't open with "your product has problems". Open with your work, then your data.
- Don't cite the Laxis review [LX] for anything except facts others also report.
- Don't claim access to Wispr's code or API. You have neither.
- Don't claim a fix works until you have tested it. The low-voice mode and the offline queue are proposals.
- Don't present a "Test" row (#2, #9) as a finding.

**[OBSERVED] numbers:** none yet. The teardown's 7-day Flow usage log and 10 user conversations have not been done. When they are, record each with its date and place.
