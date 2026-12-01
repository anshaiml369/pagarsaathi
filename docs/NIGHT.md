# NIGHT.md: overnight run, 2026-11-29/30

Note: files in this repo name tags, not commit hashes. The `v2.1-submission` tag points at the code submission; main may be one documentation commit ahead, and the code is identical.

- **N1 PASS:** live = main HEAD (a commit between `v1.7-submission` and `v1.9-submission` at start); chooser `data-lang` count 4, `<body class="choosing">`. evidence/night/n1_live.txt
- **N2 PASS:** RECORD.md (48 lines, ≤60) and UPLOAD.md (12 lines). evidence/night/n2_files.txt
- **N3 PASS:** README truth pass. Language line regenerated (it still said replies follow the worker's latest message; now: language held all session). Helpline line set. Known-limits popup line present. Demo slide now the compound case (₹5,498), three actions, saved reference ID. PDF 11 pages, 0.14 MB, text-selectable. evidence/night/n3_demo_slide.txt, n3_pdf.txt
- **N3 old-number grep:** one hit, README.md:184, the permitted "police helpline, not a labour line" sentence.
- **N4 tests PASS:** 112 passed. The listed tests/test_rephrase_fallback.py does not exist (the literal command ran 0 tests); tests/test_rephrase_guard.py was run in its place. evidence/night/n4_tests.txt
- **N4 live smoke FAIL, then fixed:** attempt 1 (a commit between `v1.7-submission` and `v1.9-submission`) ended at ₹2,498: one "₹3,000 advance" was stored as advance AND payment. Fixed in agent.py (a commit between `v1.7-submission` and `v1.9-submission`), not derive.py or wage_math.py. The on-camera words changed to "I took ₹3,000 advance. I got nothing else." evidence/night/n4_live_compound_attempt1_766fb11.json
- **N4 live smoke PASS (attempt 2, a commit between `v1.7-submission` and `v1.9-submission`):** ₹5,498, PS-2026-0005, all three actions, popup opened (not blocked), case-page hash d670c86aea05ecee = message hash. evidence/night/n4_live_compound.json
- **Unsaved draft (live, rules path):** hash bbf62a6dc99ecc27 plus the "Unsaved draft" line; A1 still ₹700. evidence/night/n4_unsaved_draft_live.txt
- **Backup (local):** /?mode=scripted, click हिन्दी → ₹700 and the checklist in 40 s. evidence/night/n4_backup_scripted_local.txt
- **N5 PASS:** the commit tagged `v1.9-submission` ("overnight: record script, helpline correction, readme truth pass"), tagged `v1.9-submission` and pushed. Not `git add -A`: .claude/ and VERIFICATION_REPORT_*.md stay uncommitted (standing rule).
- **/health:** (recorded at the time; the `commit` field held the commit tagged `v1.9-submission`) {"commit":"<v1.9-submission>","key_set":true,"languages":["hi","en-mix","mr","gu"],"llm":true,"llm_provider":"openai","missing":[],"mode":"live","status":"ok","stt":false,"voice":true}
- **Not run:** test_corpus.json, test_corpus_holdout.json, evaluate.py. No video recorded.
- **Known:** the agent's English replies can still say "hisaab" (one Hinglish word per line is allowed by the lock).

- **Final SHA (after the 2026-11-30 repo cleanup, see CLEANUP.md):** the submission is the commit tagged `v2.0-submission` (`git rev-parse --short v2.0-submission`); /health reports that same commit. The `v1.9-submission` lines above are the overnight state, kept as recorded.

What is left for the owner: open RECORD.md, record one take, follow UPLOAD.md.
