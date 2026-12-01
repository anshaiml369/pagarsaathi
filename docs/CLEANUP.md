# CLEANUP.md: repository hygiene pass, 2026-11-30

Note: files in this repo name tags, not commit hashes. The `v2.1-submission` tag points at the code submission; main may be one documentation commit ahead, and the code is identical.

- **Removed (20 tracked files):** 10 uncited screenshots; 5 uncited eval results (live_agent_*, marathi_rules_e2e, v3-run4.json); scripts/live_agent.py (it made only those results); frameworks.md (pitch notes); 3 reports, merged first and then deleted. Untracked caches were also removed.
- **Reports merged and deleted:** NIGHT_REPORT.md → TESTING_REPORT.md appendix · LIVE_CORPUS_REPORT.md → EVALUATION.md Appendix A · DESIGN.md → ARCHITECTURE.md "Visual design spec" (links rewritten). The v1.9 verification results → TESTING_REPORT §11.
- **Untracked VERIFICATION_REPORT_v1.5–v1.9.md:** never in git, so moved (not deleted) to /Volumes/AnshSSD/WISPR_HACK_reports_archive/.
- **Evidence preserved:** 111 files. All 43 cited evidence paths (in 16 docs) exist. Not moved into evidence/, which would mean rewriting citations in about 10 docs.
- **.gitignore:** caches, `.env*` (except `.env.example`), `*.db`/`*.sqlite`, `*.log`, .DS_Store, node_modules, .claude/, runtime folders, eval/results/run2/, screenshots/tmp*.
- **.dockerignore:** the .gitignore entries plus .git/, tests/, scripts/, data/, pytest.ini, requirements-dev.txt and `*.md`, except templates/complaint.md, which drafts.py reads at runtime.
- **Secret sweep:** the tree `git grep` pattern sweep is empty; the `git log -p --all` sweep for `sk-` is empty. No binaries found: the only flagged files are .py text scripts.
- **Clean clone:** `docker compose up` gives HTTP 200 on :5050 with `data-lang` ×4. Keyless A1 reached ₹700, and all three actions were ok.
- **Targeted tests:** test_actions.py, test_language_hold.py and test_a1_regression.py: 19 passed.
- **Live SHA:** the commit tagged `v1.9-submission` before. After: the commit tagged `v2.0-submission` (`git rev-parse --short v2.0-submission`); /health reported that same commit after deploy.
- **What was NOT removed and why:** TEST_SET, TEST_CORPUS, LIMITATIONS, PIPELINE and DESIGN_PAPER (.md) are cited; legacy/ is used by evaluate.py; live_smoke_*.txt are cited by commit SHA; railway.json is deploy config; CLAUDE.md is the owner's agent notes; local *.db files are gitignored.
- **Rule:** Files in this repo name tags, not commit hashes; a hash inside a file trails the commit that writes it.
