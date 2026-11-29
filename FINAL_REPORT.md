# Final report: language final (Phases 57–62), 2026-11-29

| Phase | Result | Evidence |
|---|---|---|
| 57 Gujarati strings, script tests, native names | **PASS** | `tests/test_gujarati.py` (Gujarati block, no Devanagari; Marathi Devanagari; button word translated); picker `हिन्दी / मराठी / ગુજરાતી`: `screenshots/lang_gu.jpg`, `screenshots/lang_mr.jpg` |
| 58 Live Gujarati A1 | **PASS** on run 2: ₹700, 130 days, 7 of 7 lines in Gujarati | Run 1 failed (Gujarati number words unread): `eval/results/live_gu_e2e_run1_fail.txt`. One fix: Gujarati number words and digits in `hinglish_numbers.py` (6189baf). Run 2: `eval/results/live_gu_e2e.txt` |
| 59 Live Marathi A1 | **PASS**: ₹700, 130 days, 7 of 7 lines in Devanagari | `eval/results/live_mr_e2e.txt` |
| 60 Post-fix LLM sample | **20/24**; 24/24 correct outstanding; F5, D2, G12, G14 pass | EVALUATION.md "Post-fix LLM sample, 24 cases"; the 4 misses are wording checks (E1, E2, H1, H2) |
| 61 Status, sentence, note | **PASS** | `language_status.json` (`app_support`, `live_e2e`); language names in README and deck appear only in the generated sentence and note |
| 62 Checks, PDF, tag, deploy | **PASS** | pytest 191 passed; rules corpus 115/115; deck 11 pages, 0.14 MB, sentence and note extracted by pdftotext; tag `v1.6-submission` = 03178a6; live `/health` languages `["hi","mr","gu"]` |

Build checks: repo HTTP 200; port 5050 in README and docker-compose.yml; `.env.example` has empty values; `.env` not tracked; secret grep over the tree and the full history: 0 matches; clean clone of the tag in /tmp, `docker compose up`, port 5050 HTTP 200 in keyless mode with the keyless banner.

## Language sentence (generated)

Languages: Hindi, Marathi and Gujarati. Not offered, voice verified but the app's fixed lines are not translated: English, Bengali, Kannada, Punjabi, Tamil and Telugu. Not offered: Malayalam and Odia — no voice on the TTS model we use (Sarvam Bulbul v4-flash). Detection and reply happen in the worker's language when it is offered; otherwise the agent uses Hindi.

Translation note: the Gujarati, Marathi and Hindi UI strings were produced by the build and verified by a live conversation reaching the correct amount. A native-speaker review is planned before the finale.

## Honest limits

- The full 115-case LLM run is pre-fix (96/115); the post-fix number is the 24-case sample. The rules path is 115/115 and is the guarantee.
- The live sample ran on 6dac08a (v1.5). The Marathi and Gujarati localisation, the reader fix and the button word came after it; on Hindi they are covered by the rules corpus (115/115) and pytest, not by a new live sample.
- The live language runs are one conversation each.

Video-ready: yes.
