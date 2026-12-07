# Changelog

Note: files in this repo name tags, not commit hashes. The `v2.1-submission` tag points at the code submission; main may be one documentation commit ahead, and the code is identical.

PagarSaathi versions, newest first. Tags are on `main`. Files in this repo name tags, not commit hashes; a hash inside a file trails the commit that writes it.

- **Unreleased (main, after `v3.0`)**: the first line is routed.
  - **Fixed (7 December live transcript):** "I want medical leave for 5 days" got "How much advance do you need?", and "I want to contact the NGO" / "the government" got the action-menu question twice. Now `conversation.detect_escalation` (words in `escalate.py`: English, Hindi, Marathi, Gujarati) opens Stage Two from any state: the opening, mid-flow, the action menu, the edit panel and after the case is done. Without a calculated wage it shows the same contacts, a complaint draft from the numbers given so far, the line "Hisaab adhura hai, par shikayat ke liye contact upar hain." and a "Hisaab poora karein" button that goes back to the first missing number. Medical leave, sick leave and the emergency fund, with no money asked for, get the law answer (OSH Code §32) and "Paise ka hisaab karein?"; "₹2,000 advance chahiye" after that fills the advance and asks the next number. After two re-asks in the same state with nothing new, the third reply is a three-way menu (Paise ka hisaab · Shikayat · NGO/sarkari madad), tappable and understood by voice.
  - **Kept:** a question about us or the labour office ("Are you a government app?", "Who is the labour commissioner?") keeps its checked answer; "shikayat" or "escalate karo" in the action menu still picks the complaint draft; danger lines get 112 / 108 first.
  - **Added:** `router.py` sends a first line to the wage flow (the default), a labour-law answer or an off-topic reply. A law question ("can I lose my job on medical leave?") gets one of 25 hand-curated answers from `legal_corpus_qa.json` with its section, then "Shall we talk about the money?". "2+2", "who built you" and the weather get a fixed line. No LLM on either path ([LEGAL_QA.md](../LEGAL_QA.md)).
  - **How it was checked:** 30 router cases, the legal and off-topic handler tests, the 100-case set (100/100) and the 1,000-case corpus (1,000/1,000) on the rules path.
- **Unreleased (main, after `v3.0`)**: the escalation ladder.
  - **Added:** after a saved case, "What if the contractor refuses?" opens Stage Two (the labour office for the worker's district, India Labourline, one NGO, a complaint citing two retrieved sections, a 7-day calendar reminder). "Still not paid" opens Stage Three (a court-ready DRAFT and a 30-day reminder marked "assumed"). Each stage is the worker's choice; the stage and its history are stored and shown on `/compliance`.
  - **Added:** `resources_corpus.json`, 15 labour offices, helplines and organisations, each with the page it was copied from, in the same index as the law.
- **Unreleased (main, after `v3.0`)**: nine languages in the picker.
  - **Added:** Bengali, Kannada, Punjabi, Tamil and Telugu. Every fixed line (the questions, the read-back, the result, the page, the WhatsApp message, the complaint draft, the calendar lines) is in the language's own script, in `lang5/`. The rules read number words, yes and no, days, weeks, hours, advance and "got nothing" in each.
  - **How it was checked:** the ₹5,498 test case, typed in each script, on the built-in rules (`tests/test_lang5.py`). No live AI conversation has run in these five, and no native speaker has reviewed the lines. The PDFs set these scripts in Noto Sans Bengali, Gurmukhi, Tamil, Telugu and Kannada (open licence), word by word, with Latin and digits in Noto Sans.
  - **Fixed:** "hafte mein 5 din" in Hindi script was read as 5 days in all.
- **v3.0** (`v3.0`): full voice, the law behind an answer, and documents that leave the phone.
  - **Voice:** one push-to-talk button, no text field on the main page. Sarvam Saaras v4 listens, silence ends the answer, and the fingerprint of each recording is sealed with the case. Ten quiet seconds and the question is said once more. Wispr Flow still works; typing is at `/?mode=text`.
  - **Law:** 200 sections from India Code. A reply names a section of the Code on Wages 2019 only when it was found, with a chip to the official text. Repealed acts are never cited as today's law ([RAG.md](../RAG.md)).
  - **Compliance view:** `/compliance`, a demo for a Chartered Accountant or a union, with sample cases and an audit PDF. It never shows another worker's case.
  - **Documents:** a portfolio PDF of a saved case, and a complaint draft for the labour office that is made only when the sum is confirmed, a section is attached and the record is sealed.
  - **Calendar:** "manager kal dega" or "mujhe yaad dilana" gives a calendar file for that date.
  - **Fixed:** "100 rupees an hour" was not read, so overtime said that way was lost. "Emergency" alone now gets 112 and 108. A bare "700" as the first answer is read back. A worker who cannot say the days is offered an estimate to say yes or no to.
  - **Unfinished conversations** keep only their numbers, unsealed, for 7 days.
  - Costs at scale: [SCALING.md](../SCALING.md).
- **v2.1** (`v2.1-submission`; `git rev-parse --short v2.1-submission` gives the commit): WhatsApp send confirmation (clipboard copy, a one-tap "did you send it?" prompt on return), numbers formatted and spoken in the session language, actions ticked from what the worker says (no menu), earlier prototype removed from the tree, repo renamed to `pagarsaathi`.
- **v2.0** (`v2.0-submission`): repo cleanup; phase artefacts removed, reports consolidated.
- **v1.8** (no tag): tool-using agent, language hold for the whole session, three independent actions, persistent saved cases.
- **v1.7** (`v1.7-submission`): English offered, language mirroring, edit path for a wrong number.
