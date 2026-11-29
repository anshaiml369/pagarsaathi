# Final report: language system (Phases 44–50)

Live: https://pagarsaathi.up.railway.app · app code dfce24d · tag `v1.5-submission` (v1.4 was never made; v1.3, v1.2, v1.1 kept)

| Phase | Result | Evidence |
|---|---|---|
| 44 Live capability | **PASS** | New `GET /voice-check/<code>`: speaks one fixed sentence per language, server-chosen, cached; reports Sarvam's error on failure |
| 45 Live voice check | **PASS**: 9 of 11 | `language_status.json` (backend `live-railway`); the 2 with no documented speaker are recorded as `no_sarvam_tts_speaker`, not called |
| 46 Picker from the file | **PASS** | `languages.offered()`: check passed AND every line translated. Live `/health` `"languages":["hi","mr"]`; `screenshots/lang_hi.jpg`, `screenshots/lang_mr.jpg` |
| 47 Generated language line | **PASS** | `generate_lang_line.py` writes it into README.md and PITCH_DECK.md; no other language prose in README, deck, TESTING_REPORT |
| 48 Deck PDF | **PASS** | `scripts/deck_pdf.py`: 11 pages, 0.14 MB; `pdftotext` returns the sentence verbatim |
| 49 Build checks | **PASS** | Repo 200 logged out; `"${HOST_PORT:-5050}:5000"`; `.env.example` empty values; no `sk-` key in tree or history; 3409 lines; fresh clone of dfce24d on :5050 shows "Demo mode: rules + recorded voice (API keys nahi hain)" |

## Language claim

Languages: Hindi and Marathi. Voice verified on the live app but not offered yet, because the app's fixed lines are not translated: English, Bengali, Gujarati, Kannada, Punjabi, Tamil, Telugu. Not offered: Malayalam and Odia — Sarvam's TTS does not currently provide voices for these; on the roadmap. Detection and reply happen in the worker's language when it is offered; otherwise the agent uses Hindi.

**Changes from the brief:**
- **46b first-turn speech-to-text and LangGraph state:** not built. The app receives text from Wispr Flow and has no LangGraph.
- **Phase 46 rule (no untranslated strings):** the picker dropped the five partly supported options, whose fixed lines were untranslated. The page labels still untranslated in the second offered language were translated.
- **Per-language corpus (earlier brief):** not run here. The live check is one voice call per language, as this brief asks.

**Sarvam:** the account behind the Railway key returned 402 until you added credit; the check ran at 11:48 UTC. The local key is still unfunded.

**/health (live):** `{"key_set":true,"languages":["hi","mr"],"llm":true,"llm_provider":"openai","missing":[],"mode":"live","status":"ok","stt":false,"voice":true}`

**pytest:** 178 passed.

**Remaining:** record the video; add the YouTube link.
