# Final report: Phases 63–66, 2026-11-29

| Phase | Result | Evidence |
|---|---|---|
| 63 English offered | **PASS**: ₹700, 130 days, 6/6 lines Latin (the brief's English A1 has 5 worker lines) | `eval/results/live_en_e2e.txt`; `tests/test_english.py` (Latin only, no Devanagari/Gujarati; detection; rules A1 ₹700) |
| 64 Language mirroring | **PASS 5/5**, all ₹1,200 | `eval/results/live_mirror-{en,hinglish,hindi,mr,gu}_e2e.txt`; `tests/test_mirroring.py` |
| 65 Edit path | **PASS**: ₹700 → edit days 120 → ₹0 → 130 → ₹700; both edits logged in the sealed transcript | `tests/test_edit_path.py` (hi, en, mr, gu; "no" at read-back opens the panel); browser: `screenshots/edit_hi.jpg`, `screenshots/edit_en.jpg` |
| 66 Freeze | **PASS** | pytest 224 passed; rules 115/115; held-out 20/20; deck 11 pages, 0.14 MB, sentence and note extracted; tag `v1.7-submission`; clean clone of the tag + `docker compose up`: port 5050 HTTP 200, keyless, four languages; secret grep tree and history: 0 |

Mirroring scores (lines in the worker's script): English 7/7, Hinglish 7/7, Hindi 6/7, Marathi 6/7, Gujarati 6/7. The misses are the opening greeting, said before the worker has written anything.
English run 1 also passed the script rule, but 2 lines were Hinglish (same script). One fix: the check also re-prompts when an English worker gets a Hinglish reply. Run 2: every line English (`live_mirror-en_e2e_run1.txt`, `live_mirror-en_e2e.txt`).
Also fixed on the way: run-time number lines ("Theek hai, mile 90300.") are now rebuilt in en/mr/gu; Recalculate no longer stays disabled while the reply is spoken.
`conversation.py` changed for Phases 63, 64c and 65 (approved). `derive.py` and `wage_math.py` are unchanged.

## Language sentence (generated)

Languages: Hindi, Marathi, Gujarati and English. Not offered, voice verified but the app's fixed lines are not translated: Bengali, Kannada, Punjabi, Tamil and Telugu. Not offered: Malayalam and Odia — no voice on the TTS model we use (Sarvam Bulbul v4-flash). Each reply follows the language of the worker's most recent message when it is offered; otherwise the agent uses Hindi.

## Honest limits

- The full 115-case LLM run is pre-fix (96/115). The post-fix sample (20/24, 24/24 correct amount) ran on v1.5 code; the rules path is 115/115 and is the guarantee.
- Each live language and mirroring check is one conversation. One English mirroring turn fell back to the rules path after 12.2 s.

## Live

/health at the commit tagged `v1.7-submission` (recorded at the time; the `commit` field held that commit): `{"commit":"<v1.7-submission>","key_set":true,"languages":["hi","en-mix","mr","gu"],"llm":true,"llm_provider":"openai","missing":[],"mode":"live","status":"ok","stt":false,"voice":true}`. This report's commit is deployed the same way; the deployed SHA is read from `/health` `commit`.
