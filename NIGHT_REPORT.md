# Night report (Phases 21–26)

- **Live context test:** 5/5 acknowledged, and all 5 reached ₹700. The combined line ("thekedar bhaag gaya, 5-6 mahine…") ended at **₹700** after confirming the derived 130 days. Gate passed. EVALUATION.md, "Live context + derivation, run 2".
- **Bug found in 21a, fixed:** an early "haan" to 156 days, followed by "hafte mein 5 din", used to end at ₹18,900. Fixed in c5da304, and live on 961c73a it now ends at ₹700 (`eval/results/live_early_haan.txt`).
- **Design paper:** yes (DESIGN_PAPER.md). Section 3(b) says plainly that there is no LangGraph: session state lives in Python, and the sealed case in SQLite.
- **UI gate:** passed, tested locally at 390px against the keyless server.
  - New: a pinned footer line "Yeh app paise nahi bhejti. Sirf hisaab aur message banati hai.", and a "soch raha hoon…" status line under the log while a reply is pending.
  - At 390px the acknowledgement and the question end at 305px of 844, so both are visible without scrolling.
  - No tappable element is under 48px. Bolo is 165px and Send is full width, 56px tall.
  - Delete asks for a yes, then says "Case delete ho gaya."; the SQLite row was gone.
  - Screenshots: `screenshots/phase23_390.jpg`, `screenshots/phase23_1440.jpg`.
- **1916 was not added.** README "Not used: 1916" records that no national 1916 labour line was found. The final card's tap-to-call link is India Labourline, `tel:18001800999` (sourced). I checked the href but did not dial it.
- **Artifacts:**
  - Pitch deck: yes, 7 slides, 0 unlabelled numbers (`python3 scripts/check_deck_labels.py`).
  - Demo script: yes. It uses the 21b line plus a `?mode=scripted` fallback; the scripted arc is the older ₹700 story.
  - Judge Q&A: yes, 10 questions.
- **Health:** `{"key_set":true,"llm":true,"llm_provider":"openai","missing":[],"mode":"live","status":"ok","stt":false,"voice":true}`
- **Tests:** 162 passed.
- **Corpus:** `| Passed (all checks) (%) | 40.9 | 100.0 |` (v3-before vs v4).
- **Secret scan:** clean. No `sk-…` key in the tree or the git history. The only `*_API_KEY=` hit is the empty keyless command in `scripts/ui_matrix.py`.
- **Tag:** `v1.1-submission`, on the commit that adds this report.

## Open failures

None from this night. Both bugs found here were fixed in 3da99d7 and checked live (`eval/results/live_resend_and_ack.txt`):
- a resent line no longer confirms a proposal, and gets "Haan ya nahi boliye: kareeb 156 din, sahi hai?";
- "thekedar bhaag gaya" in the combined line now gets the absconded line, and the run ends at ₹700.

Tests: 166 pass. The `v1.1-submission` tag still points at e59cf08, before these fixes. Move it only if you want them in the tag.

**What is left before submission:** record the 90-second video using DEMO_SCRIPT.md, and add its YouTube link to the README.
