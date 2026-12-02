# ROUND3_IMPLEMENTATION_PROMPT

Paste everything below the line into Claude Code, in `WISPR_HACK`, to execute [ROUND3_SPEC.md](ROUND3_SPEC.md).

---

ROUND 3 IMPLEMENTATION. Execute docs/ROUND3_SPEC.md end to end.

## HARD RULES (read first, apply everywhere)

1. **No claim of training. No model is fitted. The corpus is evaluation data.** Never write "trained", "learned", "fine-tuned" or "model improved from data" about PagarSaathi. If a judge asks, the answer is: *the LLM is pretrained, the arithmetic is Python, and the evaluation is a regression suite.* If asked whether any model was trained, also disclose the small amount-role classifier from an earlier phase (`models/amount_role_eval.md`).
2. **Autonomous: no approval gates**, except two: (a) creating or moving a git tag, (b) a deploy. A push to `main` deploys on Railway, so a push counts as a deploy: commit freely, then ask once before pushing. Spending on the live LLM sample is covered by Phase 6's budget line.
3. **Rollback rule:** after each phase, run the harness. If any category's pass rate drops below its Round 2 number (rules 80% overall, LLM sample 67% overall, and the per-category rates in docs/TEST_REPORT_100.md §2), revert that phase's change (`git revert`, never a history rewrite), record it in ROUND3_RESULTS.md under "Rolled back", and continue with the next phase.
4. Standing rules: commit as `anshaiml369 <249931697+anshaiml369@users.noreply.github.com>` with no co-author line; scan every staged diff for keys before committing; never `git add -A` (untracked videos and DOCS/*.pdf must stay out): stage files by name, and stage files under `docs/` by their exact path (the folder on disk is `DOCS`, case-insensitive). Never write a raw commit SHA into a .md file (name tags). Never print a key or a Railway variable value. The helpline is India Labourline **1800-833-9020**; never the police line. All arithmetic stays in Python. Hold the session language lock (hi, en-mix, mr, gu). Use `/opt/miniconda3/bin/python3`.
5. Every phase ends with the exact test that proves it and one evidence line: `EVIDENCE: <command> → <result>`.

## PHASE 1 — Fixes 1–11 (spec §2)

Fixes 1, 2, 3, 6, 7 are done; confirm them, then implement 4, 5, 8, 9, 10, 11.
- Confirm: `pytest -q tests/test_top3_fixes.py tests/test_fixes_6_7.py` → all pass.
- Fix 4: identity line per language in `agent.py` GLOSSARY and `prompts/agent.txt`. Test: a scripted-model test (`tests/agent_script.py`) where "Who built you?" returns the identity line in hi and en-mix, never `lock.TEMPLATE`.
- Fix 5: in `prompts/agent.txt`, the minimum-wage answer as `worker_help.ANSWERS["…"]["minimum"]` (set by each state; India Labourline 1800-833-9020; no rupee figure). Test: scripted-model test for case E1.
- Fix 8: in `conversation.py` (clarify:is_advance) only a yes/no or a cut word resolves the question; another slot's answer is stored and the question asked once more. Test: case M3 → ₹3,000, advance ₹1,000 kept.
- Fix 9: one acknowledgement line for context inside a bundled first message (rules path). Test: C1–C5 first replies contain a `conversation.ACK_MARKERS` entry.
- Fix 10: `agent.py` caps one turn at 10 s and falls back to the rules for that turn. Test: a scripted model that sleeps past the cap → the turn returns from the rules in < 12 s.
- Fix 11: `app.py` /turn answers an empty text with HTTP 200 and "please say it again" in the session language. Test: case N1 has no error turn.
- EVIDENCE: `pytest -q` → N passed, 0 failed; `python3 test_runner_100.py --path rules` → ≥ 100/100.

## PHASE 2 — Safety paths (spec §3)

- **Danger path:** new module `danger.py` (keep `emergency.py` for advance requests). Triggers: ambulance, aag/fire, accident, 108, bachao, khoon/bleeding, chot lagi/injured; "hospital" only with an urgency word. Reply in the session language: "Call 108 now for an ambulance (112 for any emergency)" + an offer to save the case; no sum; wire it first in `conversation.step` and before the agent in `app.py`. Test: every `emergency` entry of test_conversations_v2.json ends on the danger reply with no sum; every C-category wage story with "hospital" still ends at its amount.
- Identity, minimum wage, arithmetic, empty turn: confirm on both paths with the corpus classes `identity`, `government`, `minimum_wage`, `arithmetic`, `silence`.
- Verify 108 and 112 from an official page before writing them; if not verifiable, write only 112 and record why.
- EVIDENCE: `pytest -q tests/test_danger.py` → pass; corpus classes above all at 100% on the rules path.

## PHASE 3 — Evaluation harness (spec §4)

- Extend `test_runner_100.py` (or add `eval_runner.py`) to read test_conversations_v2.json: score `expected_outstanding` and `expected_side_question_handling` (answered | refused | acknowledged | safety_path); write `evaluation/pass_rates.json` per wage shape and per side class.
- `evaluation/baseline.json`: the Round 2 numbers (rules 80%, LLM 67%, per category from TEST_REPORT_100 §2). `scripts/check_regression.py` exits 1 if any category is below baseline.
- `.github/workflows/eval.yml`: on every push and pull request, `pytest -q`, the 100-case rules run, the 1,000-entry rules run, `check_regression.py`.
- **Evaluation never spends voice credits:** requests carrying header `X-PagarSaathi-Eval: <EVAL_TOKEN>` skip Sarvam (the token is a Railway variable set once by the user; never printed). Test: with the header, `audio_url` is null and `tts_chars` stays 0.
- EVIDENCE: `python3 scripts/check_regression.py` → exit 0.

## PHASE 4 — The 1,000-entry corpus on the rules path

- `python3 corpus_gen.py --n 1000` (already saved; regenerate only if the generator changed), then the rules-path run of all 1,000 (in-process, keys removed).
- Every failure is tagged by type as in TEST_REPORT_100 §3; fix only what the spec already lists; anything new goes to "Open" in the results.
- EVIDENCE: `python3 eval_runner.py --corpus test_conversations_v2.json --path rules` → X/1000, per-class table.

## PHASE 5 — Push (deploy gate)

- Ask once: "Push main (deploys Railway)?" On yes, push, wait for `/health` to report the new commit, then continue.
- EVIDENCE: `curl -s https://pagarsaathi.up.railway.app/health` → status ok, the new commit.

## PHASE 6 — 100-case live LLM sample

- 100 entries from test_conversations_v2.json, 10 per side class, across all wage shapes; live app, 5 s between turns, 15 s timeout, no resends, with the eval header (no voice). Budget: about ₹13 per case (≈ ₹1,300); stop and record if the running `cost_estimate` total passes ₹1,500.
- EVIDENCE: `python3 eval_runner.py --path live --sample 100` → X/100, cost ₹Y.

## PHASE 7 — ROUND3_RESULTS.md

Write `docs/ROUND3_RESULTS.md`:
1. Headline: rules (100-case set and 1,000 corpus) and LLM sample pass rates, **before / after against Round 2 (rules 80%, LLM sample 67%)**.
2. Per wage shape and per side class, with the Round 2 rate where one exists.
3. Fixes 1–11 and the safety paths: done / rolled back / open, each with its test and evidence line.
4. Cost per case (live), and voice credits used (should be 0 with the eval header).
5. The line: "No model was trained. The corpus is synthetic test data for evaluation, not training data."

Commit `docs/ROUND3_RESULTS.md` and the evaluation files; ask before pushing (deploy gate). No tag unless asked.
