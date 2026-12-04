# Changelog

Note: files in this repo name tags, not commit hashes. The `v2.1-submission` tag points at the code submission; main may be one documentation commit ahead, and the code is identical.

PagarSaathi versions, newest first. Tags are on `main`. Files in this repo name tags, not commit hashes; a hash inside a file trails the commit that writes it.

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
