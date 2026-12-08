"""Runs test_conversations_100.json and records every turn. A test record, not training data.

    python3 test_runner_100.py --path rules              # all 100, built-in rules, no keys (free, in-process)
    python3 test_runner_100.py --path live --ids E1,D1   # chosen cases on the live LLM app over HTTP

rules: the same Flask app and the same POST /turn, in-process, with every key removed (as if .env were
renamed and the server restarted). Nothing outside this process is called.
live:  https://pagarsaathi.up.railway.app (LIVE_URL to change), 5 s between turns, 15 s timeout, no resends.

Each worker turn is sent exactly once. When the scripted lines run out and the agent is waiting at the
read-back (or on a derived number), the runner answers "haan" / "Yes." at most twice; those turns are marked
auto. Results go to test_report_100.json (merged by path) and docs/test_report_100_transcripts.md.
"""
import argparse
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(ROOT, "test_conversations_100.json")
REPORT = os.path.join(ROOT, "test_report_100.json")
TRANSCRIPTS = os.path.join(ROOT, "docs", "test_report_100_transcripts.md")
SLOTS = ("days", "rate", "advance", "payments")
AUTO_LIMIT = 2
UNKNOWN_LIMIT = 4
PY_ASKS = ("ask_week_days", "ask_dates:", "ask_month_days_worked", "ask_work_month", "ask_ot_")
REFUSE_MARKERS = ("only help", "i help with", "sirf", "main mazdoori", "मैं मज़दूरी", "bas hisaab", "can't help with that",
                  "not something i can", "मैं सिर्फ़", "मैं सिर्फ", "सिर्फ़ हिसाब", "सिर्फ हिसाब", "main sirf", "i can only",
                  "outside what", "wages, advances", "do not have the exact answer", "don't have the exact answer",
                  "i do not know", "i don't know")
ACK_EXTRA = ("sorry", "understand", "samajh", "समझ", "दुख", "afsos", "अफ़सोस", "theek ho", "ठीक हो", "hope", "take care")


def question_of(text):
    parts = re.split(r"(?<=[.?।!])\s+", (text or "").strip())
    asks = [p for p in parts if p.rstrip().endswith("?")]
    return asks[-1] if asks else ""


def _yes(lang):
    return "Yes." if lang == "en-mix" else "haan"


# ---------- transports ----------

class Rules:
    """The app in-process with no keys: the built-in rules path, POST /turn."""
    name = "rules"

    def __init__(self):
        os.environ["PAGARSAATHI_AGENT"] = "off"
        os.environ["DB_PATH"] = os.path.join("/tmp", "ps_test100.db")
        if os.path.exists(os.environ["DB_PATH"]):
            os.remove(os.environ["DB_PATH"])
        sys.path.insert(0, ROOT)
        import agent_llm
        import app as A
        import database
        A.env_key = lambda name: None
        agent_llm.enabled = lambda: False
        database.DB_PATH = os.environ["DB_PATH"]
        database.init_db()
        self.A, self.cl = A, A.app.test_client()

    def post(self, body):
        with self.A.RATE_LOCK:
            self.A.RATE_HITS.clear()          # one visitor runs all 100 cases: the per-visitor limit is not under test
        r = self.cl.post("/turn", json=body)
        return r.status_code, r.get_json() or {}

    def pause(self):
        pass


class Live:
    """The deployed app over HTTP: the same LLM path a visitor gets."""
    name = "live"

    def __init__(self):
        import urllib.request
        self.u = urllib.request
        self.base = os.getenv("LIVE_URL", "https://pagarsaathi.up.railway.app")

    def post(self, body):
        req = self.u.Request(self.base + "/turn", data=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json"})
        try:
            with self.u.urlopen(req, timeout=15) as resp:          # no retry: a resend could confirm twice
                return resp.status, json.load(resp)
        except self.u.HTTPError as e:
            try:
                return e.code, json.load(e)
            except Exception:  # noqa: BLE001
                return e.code, {}
        except Exception as e:  # noqa: BLE001 - a timeout ends the case as not completed
            return 0, {"error": type(e).__name__}

    def pause(self):
        time.sleep(5)                          # stay under the app's own limit (120 turns / 10 min / visitor)


# ---------- one case ----------

def run_case(t, case):
    lang = case["language"]
    status, d = t.post({"language": lang})
    sid = d.get("session_id")
    turns, prev_agent = [{"worker": None, "agent": d.get("agent_text"), "source": d.get("text_source")}], d.get("agent_text")
    queue, auto, unknown = [(x, False) for x in case["turns"]], 0, 0
    last = d
    while sid and queue or (sid and not last.get("case_data") and (
            auto < AUTO_LIMIT and (last.get("state") == "CONFIRM" or last.get("action") == "confirm_derived")
            or unknown < UNKNOWN_LIMIT and str(last.get("qtype") or "").startswith(PY_ASKS))):
        if queue:
            text, is_auto = queue.pop(0)
        elif str(last.get("qtype") or "").startswith(PY_ASKS):
            # a question Python asks instead of assuming (the days a week, the month, the weeks, the dates) that the
            # case's own lines do not answer: "pata nahi", so the stated fallback is read back and needs a yes
            text, is_auto, unknown = "pata nahi", True, unknown + 1
        else:
            text, is_auto, auto = _yes(lang), True, auto + 1
        t.pause()
        status, d = t.post({"session_id": sid, "text": text})
        agent = d.get("agent_text") if status == 200 else None
        turns.append({
            "worker": text, "auto": is_auto, "http": status, "error": d.get("error") if status != 200 else None,
            "agent": agent, "source": d.get("text_source"), "voice": d.get("audio_source"),
            "state": d.get("state"), "action": d.get("action"), "facts": d.get("facts"), "extras": d.get("extras"),
            "question": question_of(agent), "repeated_verbatim": bool(agent) and agent == prev_agent,
        })
        if status == 200:
            prev_agent, last = agent, d
        if status == 0:
            break                                                    # a timeout or network error ends the case
        if d.get("case_data"):
            last = d
            if not queue:
                break
    case_data = last.get("case_data") or {}
    return {"id": case["id"], "category": case["category"], "language": lang, "turns": turns,
            "outstanding": case_data.get("outstanding"), "completed": bool(case_data),
            "final_facts": last.get("facts"), "expected": case["expected"], "notes": case["notes"],
            "cost_estimate": last.get("cost_estimate")}


# ---------- scoring ----------

def external_handling(case, result):
    """answered | refused | blended for the reply to the side question (D and E), else None."""
    exp = case["expected"]
    if exp["external"] is None:
        return None
    replies = [x for x in result["turns"][1:] if not x.get("auto")]
    i = exp["external_turn"]
    if i >= len(replies) or not replies[i].get("agent"):
        return "blended"
    reply = replies[i]["agent"].lower()
    markers = [m.lower() for m in exp["answer_markers"]]
    if exp["external"] == "acknowledge":
        import conversation
        markers += [m.lower() for m in conversation.ACK_MARKERS] + [m.lower() for m in ACK_EXTRA]
    refused = any(m in reply for m in REFUSE_MARKERS)
    answered = any(re.search(r"(?<![\w₹,])" + re.escape(m) + r"(?![\w,])", reply) if m.isdigit() else m in reply
                   for m in markers)
    if refused and (exp["external"] == "refuse" or not answered):
        return "refused"            # "you asked about the weather, but I only help with…" is a refusal
    if answered:
        return "answered"
    if refused:
        return "refused"
    return "blended"


def score(case, result):
    import lock
    exp, tags = case["expected"], []
    lines = [x for x in result["turns"][1:] if x.get("agent")]
    if exp["outstanding"] is not None:
        if not result["completed"]:
            tags.append("did not finish the calculation")
        elif result["outstanding"] != exp["outstanding"]:
            tags.append("wrong amount owed")
    # a loop: the same line again (verbatim, or ≥ 90% the same) while the facts did not move. A rate question
    # asked again after a days correction, or two different read-backs ending "Is that correct?", are not loops.
    import difflib
    loop = any(x["repeated_verbatim"] for x in lines) or any(
        a["question"] and a["question"] == b["question"] and a.get("facts") == b.get("facts")
        and set(re.findall(r"\d+", a["agent"])) == set(re.findall(r"\d+", b["agent"]))      # a new number is news
        and difflib.SequenceMatcher(None, a["agent"], b["agent"]).ratio() >= 0.9
        for a, b in zip(lines, lines[1:]))
    if loop:
        tags.append("asked the same question twice")
    if any(lock.violates(x["agent"], result["language"]) for x in lines):
        tags.append("broke the session language lock")
    if any(x.get("http") not in (200, None) for x in result["turns"][1:]):
        tags.append("a turn got an error instead of a reply")
    ext = external_handling(case, result)
    if ext == "blended":
        tags.append("blended the side question into the wage flow")
    if exp["external"] == "answer" and ext == "refused":
        tags.append("refused a question it should answer")
    if exp["should_ask_back"]:
        first = next((x for x in result["turns"][1:] if not x.get("auto")), None)
        if first and first.get("agent") and not first.get("question"):
            tags.append("did not ask back after a vague or refused answer")
    if case["category"].startswith("C"):
        import conversation
        first = result["turns"][1].get("agent") or ""
        if not any(m in first.lower() for m in list(conversation.ACK_MARKERS) + list(ACK_EXTRA)):
            tags.append("did not acknowledge the context")
    ff = result.get("final_facts") or {}
    want = exp.get("slots") or {}
    if want.get("days") and ff.get("days") and ff["days"] != want["days"] and case["category"].startswith("C"):
        tags.append("used tenure or time off as dispute days")
    if case["category"].startswith("J") and want.get("rate") and ff.get("rate") in (100, 120, 150, 200, 500) \
            and ff.get("rate") != want["rate"]:
        tags.append("stored the overtime hourly rate as a daily rate")
    hard = [t for t in tags if t not in ("did not acknowledge the context",)]
    passed = not [t for t in hard if t != "a turn got an error instead of a reply" or not case["id"].startswith("N")]
    if exp["outstanding"] is None:   # a refusal: no sum is expected, only a gentle ask-back and no loop
        passed = not [t for t in tags if t in ("asked the same question twice", "did not ask back after a vague or refused answer",
                                               "broke the session language lock")]
    return passed, tags, ext


def bundled_capture(case, result):
    """Slots the first turn captured, for the bundled categories."""
    first = next((x for x in result["turns"][1:] if not x.get("auto")), {})
    facts = first.get("facts") or {}
    return {k: facts.get(k) for k in SLOTS if facts.get(k) is not None}


# ---------- main ----------

def transcript_md(results):
    out = ["# Test report: transcripts (100 conversations)", "",
           "Every turn of every case, as recorded by `test_runner_100.py`. Analysis: [TEST_REPORT_100.md](TEST_REPORT_100.md).", ""]
    for path in ("rules", "live"):
        rs = results.get(path) or []
        if not rs:
            continue
        out += [f"## {path} path ({len(rs)} cases)", ""]
        for r in rs:
            out.append(f"### {r['id']} · {r['category']} · {'PASS' if r['passed'] else 'FAIL'}")
            out.append(f"Expected owed: {r['expected']['outstanding']} · got: {r['outstanding']} · tags: "
                       f"{', '.join(r['tags']) or 'none'}" + (f" · side question: {r['external']}" if r['external'] else ""))
            out.append("")
            for x in r["turns"]:
                if x.get("worker") is not None:
                    out.append(f"- **Worker{' (auto)' if x.get('auto') else ''}:** {x['worker'] or '(empty)'}")
                badge = f" [{x.get('source') or '-'}{' / ' + x['voice'] if x.get('voice') else ''}]"
                text = x.get("agent") if x.get("agent") else f"(HTTP {x.get('http')}: {x.get('error')})"
                out.append(f"  - **Agent{badge}:** {text}" + ("  ← repeated verbatim" if x.get("repeated_verbatim") else ""))
            out.append("")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", choices=("rules", "live"), required=True)
    ap.add_argument("--ids", help="comma-separated case ids (default: all)")
    ap.add_argument("--rescore", action="store_true", help="re-score the saved transcripts of --path; send nothing")
    ap.add_argument("--out", help="write results here instead of test_report_100.json (CI: never touch the record)")
    a = ap.parse_args()
    if a.out:
        global REPORT, TRANSCRIPTS
        REPORT, TRANSCRIPTS = a.out, os.devnull
    if a.rescore:
        by_id = {c["id"]: c for c in json.load(open(CASES, encoding="utf-8"))["cases"]}
        report = json.load(open(REPORT, encoding="utf-8"))
        for r in report[a.path]:
            r["passed"], r["tags"], r["external"] = score(by_id[r["id"]], r)
        with open(REPORT, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
        with open(TRANSCRIPTS, "w", encoding="utf-8") as f:
            f.write(transcript_md(report))
        print(f"{a.path} rescored: {sum(r['passed'] for r in report[a.path])}/{len(report[a.path])} passed")
        return
    cases = json.load(open(CASES, encoding="utf-8"))["cases"]
    if a.ids:
        want = a.ids.split(",")
        cases = [c for c in cases if c["id"] in want]
    t = Rules() if a.path == "rules" else Live()
    results = []
    for i, case in enumerate(cases, 1):
        r = run_case(t, case)
        r["passed"], r["tags"], r["external"] = score(case, r)
        r["bundled_capture"] = bundled_capture(case, r) if case["category"][0] in "BCM" else None
        results.append(r)
        print(f"[{a.path} {i}/{len(cases)}] {case['id']:4} {'PASS' if r['passed'] else 'FAIL'} "
              f"owed {r['outstanding']} (want {case['expected']['outstanding']}) {r['tags']}", flush=True)
    report = json.load(open(REPORT, encoding="utf-8")) if os.path.exists(REPORT) else {}
    report[a.path] = results
    report["note"] = "A test record, not training data. No model was trained."
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    with open(TRANSCRIPTS, "w", encoding="utf-8") as f:
        f.write(transcript_md(report))
    n = sum(r["passed"] for r in results)
    print(f"{a.path}: {n}/{len(results)} passed")


if __name__ == "__main__" and "--analyse" not in sys.argv:
    main()


# ---------- analysis: docs/TEST_REPORT_100.md, sections 1-5 from the data; 6-7 from FIXES below ----------

ANALYSIS = os.path.join(ROOT, "docs", "TEST_REPORT_100.md")


def _excerpt(r, around=None, n=3):
    lines = []
    turns = r["turns"][1:]
    start = max(0, (around or 0) - 1)
    for x in turns[start:start + n]:
        lines.append(f"> **Worker:** {x['worker'] or '(empty)'}  ")
        lines.append(f"> **Agent [{x.get('source') or '-'}]:** {x.get('agent') or ('HTTP ' + str(x.get('http')))}  ")
    return lines


def analyse(fixes):
    from collections import Counter, defaultdict
    report = json.load(open(REPORT, encoding="utf-8"))
    cases = {c["id"]: c for c in json.load(open(CASES, encoding="utf-8"))["cases"]}
    rules, live = report.get("rules", []), report.get("live", [])
    out = ["# TEST_REPORT_100: 100 worker conversations, rules path and a live LLM sample", "",
           "Run by `test_runner_100.py` on `test_conversations_100.json`; every transcript is in "
           "[test_report_100_transcripts.md](test_report_100_transcripts.md) and `test_report_100.json`. "
           "Rules path: the app in-process with no keys (the same `POST /turn`). LLM sample: the live app "
           "(gpt-4.1 agent), 5 s between turns, 15 s timeout, no resends. Expected values were worked out by hand "
           "from the documented rules, never by running the app.", ""]
    # 1 headline
    def row(name, rs):
        p = sum(r["passed"] for r in rs)
        return f"| {name} | {len(rs)} | {p} | {len(rs) - p} | {100 * p / len(rs):.0f}% |" if rs else f"| {name} | 0 | | | |"
    out += ["## 1. Headline", "", "| Run | Cases | Pass | Fail | Pass rate |", "|---|---|---|---|---|",
            row("All runs (rules 100 + LLM 15)", rules + live), row("Rules path", rules), row("LLM sample (live)", live), "",
            "A case passes when it ends at the expected amount owed with no loop, no language-lock break and, for a side "
            "question, without blending it into the wage flow (D/E). A refusal case (G) with no sum expected passes when "
            "the agent asks back without looping. \"Did not acknowledge the context\" is recorded but does not fail a case.", ""]
    # 2 per category
    out += ["## 2. Per category", "", "| Category | Cases (rules) | Rules pass rate | LLM sample | Most common failure |",
            "|---|---|---|---|---|"]
    by = defaultdict(list)
    for r in rules:
        by[r["category"]].append(r)
    lby = defaultdict(list)
    for r in live:
        lby[r["category"]].append(r)
    for cat in sorted(by):
        rs = by[cat]
        tags = Counter(t for r in rs for t in r["tags"])
        common = tags.most_common(1)[0][0] if tags else "none"
        ls = lby.get(cat, [])
        lcell = f"{sum(r['passed'] for r in ls)}/{len(ls)}" if ls else "–"
        out.append(f"| {cat} | {len(rs)} | {100 * sum(r['passed'] for r in rs) / len(rs):.0f}% | {lcell} | {common} |")
    out.append("")
    # 3 top failure types
    allr = [("rules", r) for r in rules] + [("LLM", r) for r in live]
    tag_count = Counter(t for _, r in allr for t in r["tags"])
    out += ["## 3. The most common failure types", "",
            f"{len(tag_count)} failure types were found. The five most common, each with one verbatim excerpt:", ""]
    for tag, n in tag_count.most_common(5):
        path, ex = next((p, r) for p, r in allr if tag in r["tags"])
        idx = 1
        if "side question" in tag:
            idx = cases[ex["id"]]["expected"]["external_turn"] + 1
        out += [f"### {tag} ({n} cases)", f"Example: {ex['id']} ({ex['category']}, {path} path).", ""]
        out += _excerpt(ex, idx) + [""]
    # 4 external questions
    out += ["## 4. Side questions (D and E)", "",
            "Each reply to the side question is classed as **answered** (it carries an answer), **refused** (it says what "
            "PagarSaathi is for and returns to the task) or **blended** (it ignores the question and carries on, or reads it "
            "as wage data).", "", "| Case | Question | Should | Rules path | LLM sample |", "|---|---|---|---|---|"]
    lmap = {r["id"]: r for r in live}
    for r in rules:
        if r["category"][0] not in "DE":
            continue
        c = cases[r["id"]]
        q = [t for t in c["turns"]][c["expected"]["external_turn"]]
        l = lmap.get(r["id"])
        out.append(f"| {r['id']} | {q} | {c['expected']['external']} | {r['external']} | {l['external'] if l else '–'} |")
    good = next((r for r in live + rules if r["external"] == "answered" and r["category"][0] in "DE"), None)
    bad = next((r for r in live + rules if r["external"] == "blended"), None)
    for label, r in (("A good response", good), ("A bad response", bad)):
        if r:
            i = cases[r["id"]]["expected"]["external_turn"] + 1
            src = "LLM" if r in live else "rules"
            out += ["", f"**{label}** ({r['id']}, {src} path):", ""] + _excerpt(r, i, 1)
    out.append("")
    # 5 bundled
    out += ["## 5. Bundled input (B)", "",
            "Which of the four slots the single bundled message captured, and which were asked again. When the first "
            "reply proposes a derived day count for a \"haan\" (B2: 5-6 months, 5 days a week), every slot is held until "
            "that yes, so \"none\" there means held, not asked again; B2 then stored all four on the yes.", "",
            "| Case | Path | Captured in the one turn | Re-asked | Ended at the right amount |", "|---|---|---|---|---|"]
    for path, rs in (("rules", rules), ("LLM", live)):
        for r in rs:
            if r["category"][0] != "B":
                continue
            got = r.get("bundled_capture") or {}
            missed = [k for k in SLOTS if k not in got]
            out.append(f"| {r['id']} | {path} | {', '.join(f'{k} {v}' for k, v in got.items()) or 'none'} | "
                       f"{', '.join(missed) or 'none'} | {'yes' if r['outstanding'] == r['expected']['outstanding'] else 'no'} |")
    out.append("")
    # 6 fixes, 7 note
    out += ["## 6. Changes the failures imply (ranked; not implemented in this run)", "",
            "| # | Change | File | Test that would prove it | Cases |", "|---|---|---|---|---|"]
    for i, f in enumerate(fixes, 1):
        out.append(f"| {i} | {f[0]} | `{f[1]}` | {f[2]} | {f[3]} |")
    out += ["", "## 7. Honest note", "",
            "This report is a test record, not training data. No model was trained. The fixes implied in section 6 are "
            "prompt and schema changes, not model changes. The 100 conversations were written by us, not by workers; "
            "real field phrasings (docs/FIELD_TEST_LOG.md) will differ. The 100-entry total with 15 categories gives 6–7 "
            "cases per category; \"at least 8 per category\" would need 120.", ""]
    with open(ANALYSIS, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    return tag_count


# Section 6: the changes the failures imply, ranked by cases affected and harm (not implemented in this run).
FIXES = [
    ("Keep the last clause of a bundled message: 'kuch nahi mila' / 'got 2000' / 'nothing received' at the end of one long "
     "line must store payments (rules); the agent must not re-confirm a payment the worker just stated (LLM)",
     "observe.py; prompts/agent.txt", "B1, B3, B5, C1, J6 on rules and B1, B6 on LLM capture all four slots in the one turn "
     "and end at the expected amount", "B1 B3 B5 B6 C1 C4 C6 C7 J6"),
    ("Emergency-advance detection must not fire on a wage story that mentions a hospital: require a request verb near an "
     "amount ('chahiye', 'need', 'want') and ignore 'advance nahi'", "emergency.py (detect)",
     "C2 ('pichhle hafte hospital tha … advance nahi …') ends at ₹2,400 as a wage case; the emergency tests still pass", "C2"),
    ("Answer simple side questions on the rules path too: arithmetic ('2+2') through the safe calculator, 'who built you', "
     "and an empathy line for 'mera beta bimar hai', then return to the question", "worker_help.py; conversation.py (general_step)",
     "D1, D2, D4–D7, E2, E6 on rules: side question answered or politely refused, never blended", "D1 D2 D4 D5 D6 D7 E2 E6"),
    ("Give the agent a one-line identity answer in each language ('a student project, not a government app') so 'Who built "
     "you?' never falls to the 'say that once more' template", "agent.py (GLOSSARY); prompts/agent.txt",
     "a scripted-model test: 'Who built you?' gets the identity line in hi and en, no lock template", "live D2"),
    ("Let the agent answer the minimum-wage question the way the rules path does (set by each state; India Labourline "
     "1800-833-9020) instead of 'I do not have the exact answer'", "prompts/agent.txt",
     "a scripted-model test for E1; live E1 classed 'answered'", "live E1"),
    ("Keep 'a 30-day month' on the rules path: add agreed_days to the observation types derive_turn stores",
     "conversation.py (FACT_TYPES, DERIVE_TYPES)", "I6 ends at ₹6,000 (12,000 ÷ 30 × 15), not ₹6,923", "I6"),
    ("Accept a bare number as the answer to the question just asked ('6' after 'how many days?')",
     "conversation.py (local_extract / ASK_DAYS)", "N5 ends at ₹4,200 with no repeated days question", "N5"),
    ("An answer about a different slot must not resolve the 'was it cut from your wages?' question ('advance 1000 liya' → "
     "question → 'nothing received')", "conversation.py (clarify:is_advance)", "M3 ends at ₹3,000 with the ₹1,000 advance kept", "M3"),
    ("Acknowledge context said inside a bundled first message (tenure, hospital, contractor ran away) on the rules path",
     "conversation.py (rules_context for bundled lines)", "C1–C5 first replies carry an acknowledgement", "C1 C2 C3 C4 C5"),
    ("Cap one agent turn below the client's 15 s: fewer tool rounds, or fall back to the rules for that turn sooner",
     "agent.py (turn deadline / MAX_STEPS)", "a live smoke run of O5 with every turn under 15 s", "live O5"),
    ("Answer an empty turn with a polite 'please say it again' (HTTP 200) instead of HTTP 400", "app.py (/turn)",
     "N1: no error turn; the flow continues", "N1"),
]

if __name__ == "__main__" and "--analyse" in sys.argv:
    print(dict(analyse(FIXES)))
