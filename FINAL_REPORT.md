# Final report: pre-record hardening (Phases 33–37)

Live: https://pagarsaathi.up.railway.app, running app code 03f5e37 (Railway deployment status "success"). This commit adds docs only. Tag: `v1.3-submission` (v1.2 and v1.1 kept).

| Phase | Result | Evidence |
|---|---|---|
| 33 README top block | **PASS**, wording corrected | README.md lines 9–15: live link, **localhost:5050** (compose default changed from 5000 to 5050), voice, languages |
| 34 Voice caption on live | **PASS** | `screenshots/phase34_live_caption_390.jpg`; caption 553–594 px on an 844 px, 390-wide viewport; 0 mic or record buttons |
| 35 Deck: four FAQ sections | **PASS** | PITCH_DECK.md slides 2, 3, 7, 8; `PITCH_DECK.pdf`: 11 pages, 0.14 MB, `pdftotext` returns all 10 slide headings; `check_deck_labels.py`: no unlabelled numbers |
| 36 Seven build checks | **PASS** | below |

- **Wording corrected from the brief, because the brief's lines were false:**
  - **33c:** "If SARVAM_API_KEY is absent, the mic is hidden." The app has no mic with or without keys, and Sarvam is voice out only.
  - **33d:** "Marathi verified end to end." That is true on the rules path only (`eval/results/marathi_rules_e2e.txt`, ₹700), not live on the LLM path. Gujarati is not in the app.
  - **35c:** "Sarvam (STT + TTS)" and "the worker's audio is still hashed and stored". Sarvam is TTS only, and the app never receives audio.
- **36a:** the repo is public. github.com/anshaiml369/proofline returns HTTP 200 logged out, and the API returns 200 without auth.
- **36b:** `ports: - "${HOST_PORT:-5050}:5000"`.
- **36c:** .env was moved to .env.bak, then `docker compose up` ran.
  - /health: `"mode":"keyless"`.
  - The container had no .env and no key variables.
  - .env was restored.
  - The banner was read on the same image in 36g: "Demo mode: rules + recorded voice (API keys nahi hain)".
- **36d:** .env.example has `OPENAI_API_KEY=`, `OPENROUTER_API_KEY=` and `SARVAM_API_KEY=`, all empty.
- **36e:**
  - `grep -rn "sk-"` returns 0 lines.
  - `git log -p --all` has only empty `KEY=` lines and `api_key=` parameter names.
  - .env was never tracked.
- **36f:** 3349 lines (graph.py does not exist; the app has no LangGraph).
- **36g:** a fresh clone at /tmp/pagar_test (03f5e37, no .env) ran `docker compose up`.
  - http://localhost:5050 showed the main screen and the caption.
  - The clone was torn down.
- **/health (live):** `{"key_set":true,"llm":true,"llm_provider":"openai","missing":[],"mode":"live","status":"ok","stt":false,"voice":true}`
- **pytest:** 171 passed.

**Remaining before submission:**
- record the video;
- add its YouTube link to the README;
- optionally run Marathi once live on the LLM path. That run uses credits, so it waits for your OK.
