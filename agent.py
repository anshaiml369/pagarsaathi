"""PagarSaathi's tool-using agent (Phase 67).

Each worker message runs a bounded loop: the LLM reads the conversation and its working memory,
decides what the worker meant and what to do, and acts only through registered tools. It chooses
which tools to call, in what order, what to ask and when it knows enough. The tools are where
the rules live: what can be stored, how it is checked, and what the arithmetic returns.

Responsibilities are split on purpose:
- The LLM (gpt-4.1 by default, AGENT_MODEL to change it) understands, classifies, plans and
  writes the reply, in the worker's language.
- Python validates every fact (the number must be in the worker's own words, in a believable
  range), keeps provenance (quote, turn, who it is about, superseded/confirmed), and does every
  piece of arithmetic (calculate, derive.py, wage_math.py). A reply may contain only numbers the
  worker said or a tool returned.
- Consequential actions (sealing a case, sending a message, deleting) are not agent tools: they
  happen only in conversation.py after the worker says yes to Python's read-back.

With no API key, or when the loop fails or runs out of time, turn() returns None and the rules
path (conversation.step) takes the turn, starting from the facts the agent already stored.
"""
import ast
import concurrent.futures
import json
import operator
import os
import re
import time
import unicodedata
from datetime import date, datetime, timezone

import httpx

import agent_llm
import amount_model
import calendar_utils
import conversation as c
import derive
import feedback
import i18n
import lock
import cost
import observe
from hinglish_numbers import parse_amounts, parse_yes_no, says_nothing, tokens
from wage_math import calculate_wages

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROMPT = open(os.path.join(BASE_DIR, "prompts", "agent.txt"), encoding="utf-8").read()
TIMEOUT_S = float(os.getenv("AGENT_TIMEOUT_S", "10"))     # Fix 10: wall clock for the whole turn (client waits 15 s)
_CALLS = concurrent.futures.ThreadPoolExecutor(max_workers=8)   # model calls run under the turn cap (Fix 10)
MAX_STEPS = 6                                             # model calls per turn (loop guard)
MAX_TOOL_CALLS = 16                                       # tool executions per turn
LAST_CALL_S = 4.0                                         # time kept for the forced last reply
FIXED = ("identity", "minimum_wage", "labour_question", "upset", "family_ill", "off_topic")   # respond.fixed_answer
COLLECT = (c.START, c.ASK_DAYS, c.ASK_RATE, c.ASK_ADVANCE, c.ASK_PAYMENTS)
PRIMARY = "worker"                                        # the person this conversation's hisaab is for

UNIT = {"regular_days": "days", "overtime_days": "days", "overtime_hours": "hours", "daily_rate": "INR/day",
        "weekly_rate": "INR/week", "monthly_rate": "INR/month", "overtime_rate_per_hour": "INR/hour",
        "days_per_week": "days/week", "period_months": "months", "period_weeks": "weeks", "dispute_month": "month",
        "agreed_days": "days/month", "job_total": "INR for the whole job",
        "advance": "INR",
        "payment": "INR", "deduction": "INR", "bonus": "INR"}

# Semantic memory: short, checked explanations the agent may quote. Nothing legal is invented here.
GLOSSARY = {
    "advance": "Money taken from the contractor before or during the work. It is subtracted from wages once.",
    "overtime": "Hours worked beyond the normal day. Paid at the agreed overtime rate per hour, separately from "
                "the daily wage.",
    "deduction": "Money cut from wages for food, tools, room or a fine. The worker should know the reason.",
    "outstanding": "What is still owed: total earned minus everything already received (advance and payments).",
    "helpline": "India Labourline, a national helpline for informal workers' wage complaints, run by Working Peoples' "
                "Charter with Aajeevika Bureau (not a government line): 1800-833-9020 (toll-free).",
    "identity": "PagarSaathi is a student project built for the Scaler × Wispr Flow hackathon. It is not a government "
                "app and not run by the employer.",
    "minimum wage": "Minimum wages are fixed by each state and depend on the kind of work and the skill level. Never "
                    "state a rupee figure; India Labourline 1800-833-9020 (toll-free) can tell the worker the rate.",
    "proof": "Keep the hisaab card, the case hash, payment screenshots, and the names of co-workers who saw the work.",
}


# ---------- tool implementations (pure Python) ----------

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def calculate(expression):
    """Safe arithmetic: numbers, + - * / and brackets, nothing else is evaluated."""
    expr = unicodedata.normalize("NFKC", str(expression or "")).replace("×", "*").replace("÷", "/").replace(",", "")
    if not expr.strip() or len(expr) > 120:
        raise ValueError("expression empty or too long")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        raise ValueError("only numbers and + - * / ( )")
    try:
        out = ev(ast.parse(expr, mode="eval"))
    except (SyntaxError, ZeroDivisionError) as e:
        raise ValueError(type(e).__name__) from e
    if abs(out) > 1e12:
        raise ValueError("result too large")
    return int(out) if float(out).is_integer() else round(out, 2)


def _norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s or "").lower())).strip(" .,!?।")


_SCALE = {"crore": 10_000_000, "karod": 10_000_000, "करोड़": 10_000_000, "करोड": 10_000_000,
          "lakh": 100_000, "lac": 100_000, "लाख": 100_000}


def _numbers_in(text):
    t = str(text or "")
    out = set(parse_amounts(t)) | {int(d) for d in re.findall(r"\d+", t.replace(",", ""))}
    for n, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(crore|karod|करोड़|करोड|lakh|lac|लाख)", t.lower()):
        out.add(round(float(n) * _SCALE[unit]))       # "1 crore", "2.5 lakh"
    return out


def _worker_words(session, text):
    return [t["worker"] for t in session["turns"] if t.get("worker")] + [text]


def memory(session):
    m = session.setdefault("memory", {})
    m.setdefault("unclassified", [])
    m.setdefault("decisions", [])
    m.setdefault("entities", {PRIMARY: {"role": "the worker speaking"}})
    session.setdefault("ledger", [])          # the facts, with provenance (derive.derive_ledger reads it)
    return m


_FULL = {"poore", "poora", "pura", "pure", "purey", "full", "saare", "sare", "sab", "पूरे", "पूरा", "पूरी", "सारे",
         "सब", "पूर्ण", "पूर्ण", "पूरे-पूरे"}


def says_got_nothing(quote):
    """₹0 only for a plain "got nothing". "Poore paise nahi diye" (not paid in full) is not zero."""
    words = {unicodedata.normalize("NFC", w) for w in tokens(quote)}   # \w splits Devanagari vowel signs
    return says_nothing(quote) and not words & _FULL


def _active(session, kind, entity=PRIMARY):
    found = [e for e in session["ledger"] if e["kind"] == kind and e.get("entity", PRIMARY) == entity
             and e.get("status", "active") in ("active", "confirmed")]
    return found[-1] if found else None


def _check_value(session, text, kind, value, quote):
    if kind not in derive.KINDS or not isinstance(value, (int, float)) or isinstance(value, bool):
        return "unknown kind or value; use note_unclassified for a kind of money not in the list"
    q = _norm(quote)
    if not q or not any(q in _norm(w) for w in _worker_words(session, text)):
        return "quote is not in the worker's words; copy their exact words"
    halves = kind in ("period_months", "period_weeks", "days_per_week") and value in (0.5, 1.5, 2.5, 3.5)
    if value != 0 and round(value) not in _numbers_in(quote) and not halves:
        return f"{value} is not a number in that quote; record what was said, never a converted or added number"
    if value == 0 and kind not in ("advance", "payment", "deduction", "bonus"):
        return "0 is only for advance / payment / deduction / bonus"
    if value == 0 and not says_got_nothing(quote):
        return ("0 needs the worker to say they got nothing ('kuch nahi mila', 'advance nahi', 'no advance'); "
                "'poore paise nahi diye' means not paid IN FULL, not zero. Ask how much they got")
    lo, hi = derive.PLAUSIBLE[kind]
    if not lo <= value <= hi:
        return (f"{value} is outside a believable range for {kind} ({lo}-{hi}); ask the worker to check it, "
                "it was not stored")
    return None


def _source_msg(session, quote):
    """Index of the latest worker message that contains the quote (which message an amount came from)."""
    q = _norm(quote)
    said = [t["worker"] for t in session["turns"] if t.get("worker")]
    return next((i for i in range(len(said) - 1, -1, -1) if q and q in _norm(said[i])), None)


def _store(session, kind, value, quote, entity, confidence, range_low=None, supersedes=None):
    entry = {"id": f"f{len(session['ledger']) + 1}", "entity": entity, "kind": kind, "value": value,
             "unit": UNIT[kind], "quote": str(quote)[:160], "turn": len(session["turns"]),
             "msg": _source_msg(session, quote),
             "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "confidence": confidence,
             "status": "active", "source": "worker_statement"}
    if isinstance(range_low, (int, float)) and 0 < range_low < value:
        entry["range"] = [range_low, value]
    if supersedes:
        entry["supersedes"] = supersedes
    session["ledger"].append(entry)
    return entry


def record_fact(session, text, args):
    kind, value, quote = args.get("kind"), args.get("value"), args.get("quote") or ""
    entity = _norm(args.get("entity") or PRIMARY)[:40] or PRIMARY
    err = _check_value(session, text, kind, value, quote)
    if err:
        return {"ok": False, "error": err}
    said = [t["worker"] for t in session["turns"] if t.get("worker")]
    at = _source_msg(session, quote)
    seen = observe.extract(said[at] if at is not None else text)
    if kind in ("regular_days", "period_months", "period_weeks") and entity == PRIMARY:
        # "25 din ka mahina", "a 28-day month": the agreed days of a month, not days worked or a length of time (live
        # sample: 4 wrong amounts, the month was taken as 26 days)
        same = {o["type"] for o in seen if o.get("value") == value}
        if "agreed_days" in same and "explicit_days" not in same:
            return record_fact(session, text, {**args, "kind": "agreed_days"})
    if kind in ("advance", "payment") and any(o.get("category") == "private_loan" and str(o.get("text", "")).split(" ")[0] ==
                                              str(round(value)) for o in seen) and not any(
            o["type"] in ("advance", "payment") and o.get("value") == value for o in seen):
        # "bhai se 3000 udhaar liya, woh alag hai" (live sample: cut from the wages, ₹3,000 too little)
        return {"ok": False, "error": f"{value} is a private loan the worker called separate: it is not an advance or a "
                                      "payment and is never cut from the wages. Do not record it; go on"}
    if entity != PRIMARY:
        memory(session)["entities"].setdefault(entity, {"role": "mentioned by the worker"})
    old = _active(session, kind, entity) if kind in derive.SINGLE else None
    if kind in derive.SUMMED:
        # amounts add up, so the same amount must never be counted twice. Live smoke test c4e1678:
        # "3,000 रुपये लिए थे" was recorded again one turn later from another piece of the same sentence,
        # and the advance became 6,000. The same kind and value is a new amount only when the worker
        # says it is (separate=true, after asking).
        msg = _source_msg(session, quote)
        same = [e for e in session["ledger"] if e["kind"] == kind and e["value"] == value
                and e.get("entity", PRIMARY) == entity and e.get("status", "active") in ("active", "confirmed")]
        if same and (any(e.get("msg") == msg for e in same) or not args.get("separate")):
            return {"ok": True, "note": f"already stored as {same[0]['id']} (from the worker's words "
                                        f"'{same[0]['quote'][:60]}'); not counted again. If the worker clearly said "
                                        "this is a second, separate amount, record it with separate=true"}
    if kind in ("advance", "payment") and not args.get("separate") and value != 0:
        # (₹0 is never a twin: "advance nahi, kuch nahi mila" is no advance AND nothing received; a zero cannot be
        # counted twice. Test run 100, live B1/B6: the ₹0 payment was refused and the agent asked to confirm it.)
        # one sentence, one amount, one role: "I took ₹3,000 advance. I got nothing else." is an
        # advance, not also a payment (live 766fb11: stored as both, the case ended at ₹2,498, not ₹5,498)
        other = "payment" if kind == "advance" else "advance"
        msg = _source_msg(session, quote)
        said = [t["worker"] for t in session["turns"] if t.get("worker")]
        mentions = len([n for n in re.findall(r"\d[\d,]*", said[msg] if msg is not None else "")
                        if n.replace(",", "").isdigit() and int(n.replace(",", "")) == value])
        q = _norm(quote)
        # "3000 advance, 3000 mile" says the amount twice: two amounts. Said once, or the same words: one.
        twin = [e for e in session["ledger"] if e["kind"] == other and e["value"] == value and e.get("msg") == msg
                and e.get("entity", PRIMARY) == entity and e.get("status", "active") in ("active", "confirmed")
                and (mentions <= 1 or q in _norm(e["quote"]) or _norm(e["quote"]) in q)]
        if twin:
            return {"ok": True, "note": f"{i18n.format_money(value, 'en-mix')} from this sentence is already stored as the {other} "
                                        f"({twin[0]['id']}); not counted again as {kind}. Only if the worker said "
                                        f"a separate {kind} of the same amount, record it with separate=true. If nothing else was "
                                        f"received, record {kind} 0 with the worker's words"}
    if kind == "payment" and value == 0 and any(o["type"] == "advance" for o in seen) and not any(
            o["type"] == "payment" for o in seen) and set(tokens(quote)) & observe.ADVANCE:
        return {"ok": False, "error": "that says there was no ADVANCE; it says nothing about money received for the work. "
                                      "Record advance 0 and ask how much they have received"}
    if old and old["value"] == value:
        return {"ok": True, "note": "already stored", "id": old["id"]}
    if old:                                     # a later value of the same kind: the old one is kept, superseded
        old["status"] = "superseded"
    if kind == "regular_days" and entity == PRIMARY:
        # FIX B: "5 days every week" is how often, not how many days in all (live bug: a monthly wage was
        # split into ₹385 a day × 5 days = ₹1,925). Stored as days a week; Python derives the total.
        freq = [o["days_per_week"] for o in observe.extract(quote) if o.get("type") == "frequency"]
        if freq and freq[0] == value:
            return record_fact(session, text, {**args, "kind": "days_per_week"})
    entry = _store(session, kind, value, quote, entity, args.get("confidence") or "high", args.get("range_low"),
                   old["id"] if old else None)
    out = {"ok": True, "stored": {"id": entry["id"], "kind": kind, "value": value, "unit": entry["unit"],
                                  "entity": entity}}
    if old:
        out["superseded"] = {"id": old["id"], "value": old["value"]}
    hint = amount_model.second_opinion(quote, value, kind)
    if hint:
        out["classifier_hint"] = hint           # the trained amount-role model reads these words differently
    return out


def correct_fact(session, text, args):
    """The worker says an earlier number meant something else ("700 overtime ka tha"), or changes it."""
    kind = args.get("kind")
    entity = _norm(args.get("entity") or PRIMARY)[:40] or PRIMARY
    old = _active(session, kind, entity)
    if not old:
        return {"ok": False, "error": f"no active {kind} to correct"}
    new_kind = args.get("new_kind") or kind
    new_value = args.get("new_value", old["value"])
    quote = args.get("quote") or old["quote"]
    err = _check_value(session, text, new_kind, new_value, quote)
    if err:
        return {"ok": False, "error": err}
    old["status"], old["correction_reason"] = "superseded", str(args.get("reason") or "")[:120]
    prev = _active(session, new_kind, entity) if new_kind in derive.SINGLE and new_kind != kind else None
    if prev:
        prev["status"] = "superseded"
    entry = _store(session, new_kind, new_value, quote, entity, "high", supersedes=old["id"])
    return {"ok": True, "superseded": {"id": old["id"], "kind": kind, "value": old["value"]},
            "stored": {"id": entry["id"], "kind": new_kind, "value": new_value}}


def withdraw_fact(session, args):
    kind, value = args.get("kind"), args.get("value")
    hit = [e for e in session["ledger"] if e["kind"] == kind and e.get("status", "active") == "active"
           and (value is None or e["value"] == value)]
    for e in hit:
        e["status"], e["correction_reason"] = "withdrawn", str(args.get("reason") or "")[:120]
    return {"ok": bool(hit), "withdrawn": [e["id"] for e in hit]}


def note_unclassified(session, text, args):
    words = str(args.get("words") or "")[:160]
    if not words or not any(_norm(words) in _norm(w) for w in _worker_words(session, text)):
        return {"ok": False, "error": "copy the worker's exact words"}
    memory(session)["unclassified"].append({"words": words, "reason": str(args.get("reason") or "")[:120],
                                            "turn": len(session["turns"])})
    return {"ok": True, "kept": words, "note": "not used in any calculation; ask the worker what it is"}


def review_settlement(session):
    d = derive.derive_ledger(session["ledger"])
    warn = []
    f = d["facts"]
    if f.get("advance") and f.get("advance") == f.get("payments"):
        warn.append("advance and payment are the same amount: make sure they are two different transactions")
    others = sorted({e.get("entity") for e in session["ledger"]} - {PRIMARY})
    return {"facts": f, "overtime_and_extras": d["extras"], "conversions": [a[2] for a in d["assumptions"]],
            "missing": d["missing"], "contradictions": d["questions"], "warnings": warn,
            "complete": d["complete"], "other_people_mentioned": others,
            "unclassified": [u["words"] for u in memory(session)["unclassified"]],
            "memory": [{k: e.get(k) for k in ("id", "entity", "kind", "value", "unit", "status")}
                       for e in session["ledger"]][-20:]}


def compare_scenarios(session, args):
    """What-if results the worker asked for ("agar woh 3000 ek hi the to?"). Python does the maths."""
    base = derive.derive_ledger(session["ledger"])
    if not base["complete"]:
        return {"ok": False, "error": f"facts missing: {base['missing'] or base['questions']}"}
    out = []
    for sc in (args.get("scenarios") or [])[:3]:
        f = dict(base["facts"])
        x = dict(base["extras"])
        for k, v in (sc.get("set") or {}).items():
            if k in ("days", "rate", "advance", "payments") and isinstance(v, (int, float)) and v >= 0:
                f[k] = round(v)
            elif k in ("overtime_hours", "overtime_rate", "deductions", "bonus") and isinstance(v, (int, float)) and v >= 0:
                x[k] = round(v)
        plan = c.current_plan({**session, "facts": f})
        if plan:     # a monthly or weekly wage: through the plan, never days × rate
            r = derive.plan_case(plan, f["advance"], f["payments"], x.get("overtime_hours", 0),
                                 x.get("overtime_rate", 0), x.get("deductions", 0), x.get("bonus", 0))
        else:
            r = calculate_wages(f["days"], f["rate"], f["advance"], f["payments"], x.get("overtime_hours", 0),
                                x.get("overtime_rate", 0), x.get("deductions", 0), x.get("bonus", 0))
        out.append({"label": str(sc.get("label") or "")[:60], "inputs": {**f, **x},
                    "formula": "days × rate + overtime_hours × overtime_rate + bonus − deductions − advance − payments",
                    "earned": r["expected"], "received": r["received"], "outstanding": r["outstanding"]})
    for r in out:
        session.setdefault("tool_numbers", []).extend([r["earned"], r["received"], r["outstanding"]])
    return {"ok": True, "scenarios": out, "note": "what-if only; the real result still needs the read-back"}


def explain_term(args):
    term = _norm(args.get("term"))
    hit = next((v for k, v in GLOSSARY.items() if k in term or term in k), None)
    # not in the glossary is an answer, not a failure (it showed up as a "rejected tool" in live runs)
    return {"ok": True, "found": bool(hit), "text": hit or "not in the checked glossary; say you are not sure"}


# ---------- the tool registry ----------

def _fn(name, description, props=None, required=()):
    return {"type": "function", "function": {"name": name, "description": description,
                                             "parameters": {"type": "object", "properties": props or {},
                                                            "required": list(required)}}}


KIND = {"type": "string", "enum": list(derive.KINDS)}
REGISTRY = {
    "record_fact": (_fn("record_fact", "Store one fact the worker stated, with its exact kind. A later value of the "
                        "same single-valued kind supersedes the earlier one (kept for audit). advance/payment/"
                        "deduction/bonus add up.",
                        {"kind": KIND, "value": {"type": "number", "description": "exactly as said, never converted"},
                         "quote": {"type": "string", "description": "the worker's own words containing the number"},
                         "entity": {"type": "string", "description": "who it is about: 'worker' (default) or e.g. "
                                    "'brother', 'contractor_2'"},
                         "range_low": {"type": "number"}, "confidence": {"type": "string", "enum": ["high", "low"]},
                         "separate": {"type": "boolean", "description": "only when the worker said this is a "
                                      "second, separate advance/payment of the same amount"}},
                        ("kind", "value", "quote")),
                    lambda s, t, a: record_fact(s, t, a)),
    "correct_fact": (_fn("correct_fact", "Re-file or change an earlier fact the worker corrected; the old one stays in "
                         "memory as superseded.",
                         {"kind": KIND, "new_kind": KIND, "new_value": {"type": "number"},
                          "quote": {"type": "string"}, "reason": {"type": "string"}, "entity": {"type": "string"}},
                         ("kind", "reason")),
                     lambda s, t, a: correct_fact(s, t, a)),
    "withdraw_fact": (_fn("withdraw_fact", "The worker took a fact back (it was not theirs, it was a mistake).",
                          {"kind": KIND, "value": {"type": "number"}, "reason": {"type": "string"}}, ("kind", "reason")),
                      lambda s, t, a: withdraw_fact(s, a)),
    "note_unclassified": (_fn("note_unclassified", "Keep money or a term that fits no kind, in the worker's words, "
                              "so you can ask about it. Never force it into a known kind.",
                              {"words": {"type": "string"}, "reason": {"type": "string"}}, ("words",)),
                          lambda s, t, a: note_unclassified(s, t, a)),
    "calculate": (_fn("calculate", "Python arithmetic for ANY question needing a number ('2+2?'). Digits and + - * / "
                      "( ) only. You never do arithmetic yourself.", {"expression": {"type": "string"}}, ("expression",)),
                  None),
    "review_settlement": (_fn("review_settlement", "What Python derives from memory: days, daily rate and how it was "
                              "converted, overtime, advance, payments, what is missing, contradictions, warnings "
                              "(e.g. a possible double count)."), lambda s, t, a: review_settlement(s)),
    "compare_scenarios": (_fn("compare_scenarios", "Python results for up to 3 what-ifs the worker asked about, e.g. "
                              "{'label': 'same 3000', 'set': {'payments': 0}}. Keys: days, rate, advance, payments, "
                              "overtime_hours, overtime_rate, deductions, bonus.",
                              {"scenarios": {"type": "array", "items": {"type": "object"}}}, ("scenarios",)),
                          lambda s, t, a: compare_scenarios(s, a)),
    "explain_term": (_fn("explain_term", "A checked explanation of advance, overtime, deduction, outstanding, helpline "
                         "or proof.", {"term": {"type": "string"}}, ("term",)), lambda s, t, a: explain_term(a)),
    "respond": (_fn("respond", "Your reply; ends the turn. ready_for_readback=true when review_settlement is complete "
                    "and nothing is unclear: Python then reads every number back for the worker to confirm.",
                    {"reply": {"type": "string", "description": "in the worker's language (Roman for Hinglish)"},
                     "reply_devanagari": {"type": "string", "description": "Devanagari for Hindi; same as reply "
                                          "for other languages"},
                     "ready_for_readback": {"type": "boolean"},
                     "danger": {"type": "boolean", "description": "true only when someone is hurt or in danger RIGHT NOW: "
                                "Python then says the emergency line. Never for a past injury in a wage story."},
                     "fixed_answer": {"type": "string", "enum": ["none", *FIXED], "description":
                                      "Python says the checked line and the pending question, so your reply is not used. "
                                      "identity: ONLY about this app itself (who built or owns PagarSaathi, is it government). "
                                      "minimum_wage: the legal minimum pay. labour_question: any other question about labour "
                                      "law, rights, officials (labour commissioner), cuts, overtime law or where to complain. "
                                      "upset: an insult or dismissal aimed at you. family_ill: someone in the family is ill. "
                                      "off_topic: a joke, song, weather, news. Otherwise none."},
                     "note": {"type": "string", "description": "a non-number fact worth keeping, or empty"},
                     "summary": {"type": "string", "description": "one short line: what you decided this turn and "
                                 "why (stored for audit; not shown)"}},
                    ("reply", "ready_for_readback", "summary")), None),
}
TOOLS = [spec for spec, _ in REGISTRY.values()]


def _calc_tool(session, args):
    try:
        r = calculate(args.get("expression"))
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    session.setdefault("tool_numbers", []).append(r)
    return {"ok": True, "result": r}


def run_tool(session, text, name, args, last=False):
    """Typed dispatch with error capture. Unknown tools and bad arguments come back as errors."""
    if name not in REGISTRY or not isinstance(args, dict):
        return {"ok": False, "error": "unknown tool or bad arguments"}
    try:
        if name == "calculate":
            return _calc_tool(session, args)
        if name == "respond":
            return _check_reply(session, text, args, last)
        return REGISTRY[name][1](session, text, args)
    except Exception as e:  # noqa: BLE001 - a broken tool call is reported to the agent, never raised
        return {"ok": False, "error": f"tool failed: {type(e).__name__}"}


# ---------- the loop ----------

def _frame(session, text):
    turns = []
    for t in session["turns"][-24:]:
        if t.get("agent"):
            turns.append(f"Agent: {t['agent']}")
        if t.get("worker"):
            turns.append(f"Worker: {t['worker']}")
    return (f"STAGE: {'read-back given, waiting for yes/no' if session['state'] == c.CONFIRM else 'conversation'}"
            f"  LANGUAGE: {session.get('language', 'hi')} (hindi script: {session.get('hi_script', 'roman')})\n"
            f"MEMORY: {json.dumps(review_settlement(session), ensure_ascii=False)}\n"
            f"NOTES: {json.dumps(session.get('context_notes', []), ensure_ascii=False)}\n"
            "CONVERSATION:\n" + ("\n".join(turns) or "(none yet)") +
            f"\nAgent (last line): {session.get('last_agent_text', '')}\nWorker (latest message): {text}")


def _post(url, key, model, messages, timeout, final=False):
    choice = {"type": "function", "function": {"name": "respond"}} if final else "required"
    resp = httpx.post(url, headers={"Authorization": f"Bearer {key}"}, timeout=timeout,
                      json={"model": model, "temperature": 0.2, "max_tokens": 600, "messages": messages,
                            "tools": TOOLS, "tool_choice": choice})
    resp.raise_for_status()
    body = resp.json()
    return body["choices"][0]["message"], body.get("usage") or {}


def agent_model(url, default):
    """The agent's model: AGENT_MODEL if set, else gpt-4.1 (the strongest tool-calling model this
    project's providers were checked for); the older one-shot policy keeps its own, cheaper model."""
    want = os.getenv("AGENT_MODEL")
    if want:
        return want
    return "openai/gpt-4.1" if "openrouter" in url else "gpt-4.1" if "openai.com" in url else default


def _provider_chat(deadline):
    """Providers in order (OpenAI, then OpenRouter). A provider that refuses the key (401/403) or
    is unreachable is dropped for the rest of the turn; one retry on 429/5xx."""
    order = [(url, key, agent_model(url, model)) for url, key, model in agent_llm.providers()]

    def chat(messages, final=False):
        while order:
            url, key, model = order[0]
            for attempt in (0, 1):
                left = deadline - time.monotonic()
                if left <= 1:
                    raise TimeoutError("agent time limit")
                try:
                    return _post(url, key, model, messages, min(left, 12), final)
                except httpx.HTTPStatusError as e:
                    code = e.response.status_code
                    if code in (429, 500, 502, 503) and not attempt:
                        time.sleep(min(1.0, max(0.0, deadline - time.monotonic() - 2)))
                        continue
                    if code in (401, 403, 404) and len(order) > 1:
                        break                       # this provider refuses: next provider
                    raise
                except httpx.TransportError:
                    if len(order) > 1:
                        break
                    raise
            order.pop(0)
        raise RuntimeError("no provider")
    chat.deadline = deadline
    return chat


def think(session, text, chat=None, log=None):
    """Run the bounded loop. Returns (respond_args, trace) or (None, trace).
    `chat(messages)` -> (message, usage); tests pass a scripted one."""
    memory(session)
    if chat is None:
        if not agent_llm.providers():
            return None, []
        chat = _provider_chat(time.monotonic() + TIMEOUT_S)
    deadline = getattr(chat, "deadline", None)
    turn_deadline = deadline if deadline is not None else time.monotonic() + TIMEOUT_S
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": _frame(session, text)}]
    trace, executed, rounds = [], 0, []
    session["agent_rounds"] = rounds       # which tools each model call chose (diagnostics, no worker words)
    usage = session.setdefault("agent_usage", {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0})
    session.pop("_repeat_warned", None)
    session.pop("_many_warned", None)
    session.pop("_lock_warned", None)
    steps, step = MAX_STEPS, -1
    while step + 1 < steps:
        step += 1
        # last call when the steps, the tool budget or the time is nearly used up: the model must reply
        # now, and Python accepts that reply after fixing its style (live b78992d: 2 of 8 turns ended
        # with no accepted reply)
        final_step = (step == steps - 1 or executed >= MAX_TOOL_CALLS
                      or (deadline is not None and deadline - time.monotonic() < LAST_CALL_S))
        if final_step:                     # last call: the model must reply now (no more tool rounds)
            messages.append({"role": "user", "content": "Last step: call respond now. If something is still "
                                                        "missing, ask for it; ready_for_readback=false."})
        try:
            # Fix 10: every call runs under the turn cap; past it the rules path takes this turn
            left = (turn_deadline - time.monotonic())
            if left <= 0:
                raise TimeoutError("agent turn cap")
            call = (lambda: chat(messages, final=final_step)) if final_step else (lambda: chat(messages))
            msg, used = _CALLS.submit(call).result(timeout=left)
        except Exception as e:  # noqa: BLE001 - any failure: the rules path takes the turn
            status = getattr(getattr(e, "response", None), "status_code", None)
            session["llm_error"] = session["agent_error"] = f"agent {type(e).__name__}{f' {status}' if status else ''}"
            if log:
                log.warning("agent loop failed (%s)", session["llm_error"])
            return None, trace
        usage["calls"] += 1
        usage["prompt_tokens"] += int(used.get("prompt_tokens", 0) or 0)
        usage["completion_tokens"] += int(used.get("completion_tokens", 0) or 0)
        cost.add_llm(session, used.get("prompt_tokens", 0), used.get("completion_tokens", 0))   # ₹ per case
        calls = msg.get("tool_calls") or []
        rounds.append([call["function"]["name"] for call in calls] or ["(text, no tool)"])
        if not calls:
            messages += [{"role": "assistant", "content": msg.get("content") or ""},
                         {"role": "user", "content": "Use the tools; end the turn with respond."}]
            if final_step:
                break
            continue
        messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": calls})
        final = None
        for call in calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = None
            executed += 1
            result = run_tool(session, text, name, args, final_step) \
                if executed <= MAX_TOOL_CALLS or name == "respond" else \
                {"ok": False, "error": "tool budget used up; respond now"}
            trace.append({"tool": name, "args": args, "result": result})
            if not result.get("ok", True) and name != "respond":
                feedback.record("tool_rejected", tool=name, kind=(args or {}).get("kind"), error=result.get("error"),
                                language=session.get("language"))
            if name == "respond" and result.get("ok"):
                final = args
            if name == "respond" and result.get("lock") and steps == MAX_STEPS:
                # the language lock re-prompt costs no step: one extra call just to rewrite the reply
                # (live 96a50d5: after a lock rejection 4 of 7 turns ran out of steps and fell back)
                steps += 1
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})
        if final:
            return final, trace
        if final_step and step + 1 >= steps:     # a lock bonus step granted on the last call still runs
            break
    session["llm_error"] = session["agent_error"] = "agent did not finish"
    return None, trace


def _failure(trace):
    """Why a turn did not finish: each rejected tool call and its error (no worker words)."""
    return [{"tool": t["tool"], "error": str(t["result"].get("error"))[:140]} for t in trace
            if not t["result"].get("ok", True)][-6:]


def _allowed_numbers(session, text):
    said = set()
    for w in _worker_words(session, text):
        said |= _numbers_in(w)
    d = derive.derive_ledger(session.get("ledger"))
    said |= {v for v in list(d["facts"].values()) + list(d["extras"].values()) if isinstance(v, int)}
    said |= {round(n) for n in session.get("tool_numbers", []) if isinstance(n, (int, float))}
    said |= {1800, 833, 9020, 18008339020}                                    # India Labourline 1800-833-9020 (glossary)
    return said


_QWORDS = {"kitna", "kitne", "kitni", "kab", "kaun", "kaunsa", "kya", "kaise", "how", "what", "when", "which", "who",
           "कितना", "कितने", "कितनी", "कब", "कौन", "कौन-सा", "क्या", "कैसे", "किती", "कधी", "काय",
           "કેટલા", "કેટલી", "કેટલું", "ક્યારે", "શું", "કોણ"}
_AND = r"\s+(?:और|aur|and|ani|आणि|અને|या|ya|or)\s+|,\s*"
_SENT = r"(?<=[.?!।？])\s+"
# "कृपया बताएं कि कितने दिन…" asks without a question mark (live 16fb765, first reply)
_TELL = {"बताएं", "बताएँ", "बतायें", "बताइए", "बताइये", "बताओ", "bataiye", "bataye", "batayein", "batao", "bataen",
         "सांगा", "सांगाल", "કહો", "જણાવો", "tell"}


def _is_ask(sent):
    words = {unicodedata.normalize("NFC", w) for w in tokens(sent)}
    return sent.rstrip().endswith(("?", "？")) or bool(words & _TELL and words & _QWORDS)


def _asks(line):
    """The separate things a line asks: question sentences, and clauses inside one question joined by
    "aur / और / and" that each have a question word ("kitne ghante kiya aur rate kitna hai?" = 2)."""
    out = []
    for sent in re.split(_SENT, str(line or "").strip()):
        if not _is_ask(sent):
            continue
        parts = [p for p in re.split(_AND, sent.rstrip("?？.।! ")) if p.strip()]
        asking = [p for p in parts if {unicodedata.normalize("NFC", w) for w in tokens(p)} & _QWORDS]
        out += asking or [sent]
    return out


def one_question(line):
    """Python's trim: the statements before the first question, then only the first thing it asks."""
    kept = []
    for sent in re.split(_SENT, str(line or "").strip()):
        if not _is_ask(sent):
            kept.append(sent)
            continue
        body = sent.rstrip("?？.।! ")
        parts = [p for p in re.split(_AND, body) if p.strip()]
        first = next((p for p in parts if {unicodedata.normalize("NFC", w) for w in tokens(p)} & _QWORDS), None)
        # keep the sentence up to the end of its first asking clause ("Ab bataiye, roz kitne milte hain")
        end = body.find(first) + len(first) if first else len(body)
        kept.append(body[:end].strip().rstrip(",") + "?")
        break
    return " ".join(k for k in kept if k).strip()


_ADV = re.compile(r"advance|आधीच?\s+(?:काही\s+)?घेत|एडवांस|एडव्हान्स|ॲडव्हान्स|अ‍?ॅडव्हान्स|ऍडव्हान्स|એડવાન્સ", re.I)
_TELL_IF = re.compile(r"\b(?:tell me|let me know)\s+(?:if|whether|about)\b|बताइए कि|बताएं कि|बताइये कि", re.I)      # asks with no "?"
_OR = re.compile(r"(?:^|[\s,])(?:or|and|ya|aur|या|और|अथवा|किंवा|आणि|की|અથવા|અને|કે)(?=[\s,])", re.I)


def _split_money_question(session, line):
    """(shown, spoken) with one question when the model asks about the advance and the payment together ("did you get any
    advance or payment?"): a "no" to that says nothing certain about either one. The statements stay; the question is
    Python's, for the one that comes first. None when the line asks something else (an amount in it is a clarification)."""
    facts = session["facts"]
    ask = c.ASK_ADVANCE if "advance" not in facts else c.ASK_PAYMENTS if "payments" not in facts else None
    if not ask or "days" not in facts or "rate" not in facts:
        return None
    out = []
    for text in line:
        sents = [x for x in re.split(_SENT, text.strip()) if x]
        asks = [x for x in sents if _is_ask(x) or _TELL_IF.search(x)]
        if not any(_ADV.search(x) and _OR.search(x) and not re.search(r"\d", x) for x in asks):
            return None
        out.append(" ".join(x for x in sents if x not in asks))
    q = c.localise(session, c.STATES[ask]["question_hi"])[0]
    return f"{out[0]} {q[0]}".strip(), f"{out[1]} {q[1]}".strip()


def _fixed_line(session, key, complete, text):
    """(shown, spoken) for a side question the agent recognised in any words: Python's checked line in the session
    language, then the question that is pending (live: "app kisne develop kiya" fell to the 'say that again' line)."""
    import worker_help
    lang = session.get("language", "hi")
    labour = worker_help.labour_question(text)
    if key == "identity" and labour:
        key = "labour_question"            # an official or a right is never "who built you", whatever the model said
    if key == "minimum_wage":
        line = worker_help.plain_answer(lang, "minimum")
    elif key == "labour_question":
        line = worker_help.plain_answer(lang, labour or worker_help.topic(text) or "other")
    else:
        line = worker_help.side_answer(lang, ({"upset": "hostile", "family_ill": "empathy", "off_topic": "offtopic"}.get(key, key),))
    if session["state"] != c.CONFIRM:
        if complete:
            return line                    # the read-back follows
        session["state"] = next((st for f, st in c.ORDER if f not in session["facts"]), c.ASK_PAYMENTS)
    return c.with_pending_question(session, line)


def _check_reply(session, text, args, last=False):
    """A reply may only use numbers the worker said, Python derived, or a tool returned. On the last
    call (last=True) style problems no longer reject the reply: Python fixes them, so the turn ends.
    Invented numbers are still refused (the rules path takes the turn)."""
    reply = str(args.get("reply") or "").strip()
    if args.get("danger") is True:
        import danger
        if danger.past_story(text):
            args["danger"] = False                 # "hospital tha, 4 din kaam kiya": context for the wage case
        else:
            return {"ok": True}                    # Python says the checked 112 / 108 line; this reply is not shown
    if args.get("fixed_answer") in FIXED:
        return {"ok": True}                        # Python says the checked answer; this reply is not shown
    if not reply:
        return {"ok": False, "error": "empty reply"}
    allowed = _allowed_numbers(session, text)
    shown = reply + " " + str(args.get("reply_devanagari") or "")
    bad = sorted({int(n) for n in re.findall(r"\d+", shown.replace(",", "")) if int(n) > 31 and int(n) not in allowed})
    if bad:
        return {"ok": False, "error": f"{bad} were not said by the worker or returned by a tool. Never state a total "
                                      "or invent an amount: use calculate / compare_scenarios, or let Python read back"}
    held = session.get("language", "hi")
    if session.get("language_locked") and held in lock.TEMPLATE:
        shown_line = str(args.get("reply_devanagari") or reply) if held == "hi" else reply
        if lock.violates(shown_line, held) and not session.get("_lock_warned"):
            # the language lock: one re-prompt; a second violation reaches app.respond, which sends
            # the pre-written template line instead (a mixed reply never reaches the worker)
            session["_lock_warned"] = True
            name = {"hi": "Hindi, in Devanagari script", "mr": "Marathi", "gu": "Gujarati",
                    "en-mix": "English"}[held]
            return {"ok": False, "lock": True,
                    "error": f"reply only in {name}; only PagarSaathi, WhatsApp and numbers may stay in Latin "
                             "letters. Your facts are recorded: call respond again now with the same content "
                             f"in {name}, no other tool"}
    d_now = derive.derive_ledger(session.get("ledger"))
    if _asks_total_days(reply) and not args.get("ready_for_readback") and (
            d_now.get("wage_plan") or (_active(session, "days_per_week") and
                                       (_active(session, "period_months") or _active(session, "period_weeks")))):
        # FIX B3: days come from days a week × the period (or are not needed for a monthly wage): never asked
        session.setdefault("guards", []).append("total_days_question_replaced")
        if d_now["complete"]:
            args["ready_for_readback"] = True          # Python reads back; the derived days are said there
        else:
            return {"ok": False, "error": "do not ask for the total number of days: Python derives them from days a "
                                          f"week and the period. Ask only for what is missing: {d_now['missing']}"}
    if c.same_question(reply, session.get("last_agent_text")) and not session.get("_repeat_warned") and not last:
        # one chance to reword it; a second repeat is accepted and the shared guard in app.respond
        # rewords it (live smoke test d3b936d: a strict check here failed 4 turns where the worker
        # still had not given the rate, so asking again was right)
        session["_repeat_warned"] = True
        return {"ok": False, "error": "that repeats your last question; ask it a different way (an example, or "
                                      "say why you need it)"}
    if len(_asks(reply)) > 1 and not args.get("ready_for_readback"):
        if not session.get("_many_warned") and not last:
            session["_many_warned"] = True
            return {"ok": False, "error": f"you asked {len(_asks(reply))} things; ask ONE question per turn, "
                                          "the most useful one"}
        args["_trim"] = True               # asked again with several: Python keeps only the first question
    if args.get("ready_for_readback"):
        d = derive.derive_ledger(session.get("ledger"))
        if not d["complete"] and last and _asks(reply):
            args["ready_for_readback"] = False     # it asked for the missing fact: send it as a question
            if len(_asks(reply)) > 1:
                args["_trim"] = True
        elif not d["complete"]:
            return {"ok": False, "error": f"not ready: missing {d['missing']}, contradictions {d['questions']}"}
    return {"ok": True}


# ---------- one turn ----------

def handles(session, text):
    """Conversation turns go to the agent, and read-back turns that are not a plain yes or no
    (new information after the read-back reopens the interpretation)."""
    if session["state"] in COLLECT:
        return True
    return session["state"] == c.CONFIRM and parse_yes_no(text) is None


def sync(session):
    """Copy what Python derived into the session, so the read-back, the maths and (if the agent
    fails later) the rules path all use the same numbers."""
    d = derive.derive_ledger(session.get("ledger"))
    if not session.get("ledger"):
        return d                         # nothing from the agent yet: keep what the rules path stored
    facts = {k: v for k, v in session.get("facts", {}).items() if k not in LEDGER_SLOTS[0] or not _has(session, k)}
    facts.update(d["facts"])             # the agent's memory decides every slot it has facts for
    if c._ledger_has_wage(session):             # FIX A: a monthly (or full-week) wage stays as said
        session["wage_plan"] = d.get("wage_plan")
    elif not d.get("wage_plan"):                  # no wage in the agent's memory: the rules' plan stands
        session["wage_plan"] = derive.derive(session.get("observations") or [])["canonical"].get("wage_plan")
    extras = {k: v for k, v in (session.get("extras") or {}).items()
              if not any(e["kind"] in LEDGER_SLOTS[1].get(k, ()) for e in session.get("ledger", []))}
    extras.update(d["extras"])
    ot = next((e for e in reversed(session.get("ledger") or []) if e.get("kind") == "overtime_hours"
               and e.get("status", "active") in ("active", "confirmed")), None)
    if ot and "overtime_hours" in d["extras"] and observe.is_weekly(ot.get("quote")):
        extras["ot_per_week"] = round(ot["value"])   # 3b: "3 ghante har hafte" in a month is × weeks
    elif ot:
        extras.pop("ot_per_week", None)
    session["facts"], session["extras"] = facts, extras
    c.weekly_overtime(session)
    return d


# which ledger kinds decide which session slot (a slot with no ledger fact keeps the rules' value)
LEDGER_SLOTS = ({"days": ("regular_days", "period_months", "period_weeks", "days_per_week"),
                 "rate": ("daily_rate", "weekly_rate", "monthly_rate", "job_total"), "advance": ("advance",),
                 "payments": ("payment",)},
                {"overtime_hours": ("overtime_hours", "overtime_rate_per_hour", "overtime_days"),
                 "overtime_rate": ("overtime_hours", "overtime_rate_per_hour", "overtime_days"),
                 "deductions": ("deduction",), "bonus": ("bonus",)})


def _has(session, slot):
    kinds = LEDGER_SLOTS[0][slot]
    return any(e["kind"] in kinds and e.get("entity", PRIMARY) == PRIMARY for e in session.get("ledger", []))


def confirm_all(session):
    """The worker said yes to the read-back: the active facts become confirmed (provenance)."""
    for e in session.get("ledger", []):
        if e.get("status", "active") == "active" and e.get("entity", PRIMARY) == PRIMARY:
            e["status"] = "confirmed"


def _assumption_line(d, lang):
    if not d["assumptions"]:
        return ("", "")
    if lang == "en-mix":
        s = " ".join(a[2] for a in d["assumptions"]) + " "
        return (s, s)
    return (" ".join(a[0] for a in d["assumptions"]) + " ", " ".join(a[1] for a in d["assumptions"]) + " ")


def adopt_fallback_facts(session):
    """Facts the rules path stored while the agent was unavailable become memory entries
    (source "rules_path", the worker's own sentence as the quote), so the agent never asks again for
    what the worker already said. A rate the rules path derived (not said per day) is not adopted:
    the agent records what was actually said instead."""
    kinds = {"days": "regular_days", "advance": "advance", "payments": "payment", "rate": "daily_rate"}
    said = [t["worker"] for t in session["turns"] if t.get("worker")]
    for slot, kind in kinds.items():
        v = session.get("facts", {}).get(slot)
        if v is None or _has(session, slot):
            continue
        if slot == "rate" and (session.get("derivation", {}).get("rate") or {}).get("source") not in (None, "worker said"):
            continue
        quote = next((w for w in reversed(said) if v in _numbers_in(w) or (v == 0 and slot in ("advance", "payments"))),
                     None)
        if quote is None:
            continue
        e = _store(session, kind, v, quote, PRIMARY, "high")
        e["source"] = "rules_path"


def _python_wage_facts(session, text):
    """What Python reads without doubt and the sum depends on, so it never rests on the model recording it: the agreed
    days of a month ("25 din ka mahina"), also when said before the agent took over, and a loan the worker calls separate
    (as on the rules path: while the advance is the open question, the advance is ₹0)."""
    for words in ([] if _active(session, "agreed_days") else _worker_words(session, "")[:-1]) + [text]:
        for o in observe.extract(words):
            old = _active(session, "agreed_days")
            if o["type"] == "agreed_days" and (old or {}).get("value") != o["value"]:
                if old:
                    old["status"] = "superseded"
                _store(session, "agreed_days", o["value"], words, PRIMARY, "high")["source"] = "python"
    seen = observe.extract(text)
    if session["state"] == c.ASK_ADVANCE and any(o.get("category") == "private_loan" for o in seen) and \
            not any(o["type"] == "advance" for o in seen) and not _has(session, "advance"):
        _store(session, "advance", 0, text, PRIMARY, "high")["source"] = "python"


def _python_period_facts(session, text):
    """FIX B: the month the dispute is about ("February") and "this month" are read by Python and kept in
    memory, so days a week × the weeks in that month is derived, never asked for again."""
    for o in observe.extract(text):
        if o.get("type") == "month_name" and (_active(session, "dispute_month") or {}).get("value") != o["month"]:
            old = _active(session, "dispute_month")
            if old:
                old["status"] = "superseded"
            _store(session, "dispute_month", o["month"], text, PRIMARY, "high")["source"] = "python"
        if o.get("type") == "period" and o.get("value") == 1 and o.get("unit") == "month" and \
                not _active(session, "period_months") and not _active(session, "period_weeks"):
            _store(session, "period_months", 1, text, PRIMARY, "high")["source"] = "python"


def _python_calendar(session, text):
    """Exact dates the worker gave ("1 July se 14 July", "July 2026 se December 2026", "February 2026", "Somvaar se
    Shukravaar") are read by Python and counted on the calendar (calendar_utils); the count is stored as the
    regular days, with the dates kept for the read-back. An answer to a date question with no date in it counts
    as "pata nahi"."""
    dates = session.setdefault("dates", {"asked": 0, "unknown": 0})
    seen = observe.read_dates(text)[0]
    if dates.pop("pending", False):
        usable = seen or any(o["type"] in ("frequency", "explicit_days") or (o["type"] == "period" and o.get("unit") == "week")
                             for o in observe.extract(text))
        if not usable:
            dates["unknown"] += 1
    if seen:
        kinds = {o["type"] for o in seen}
        dates["obs"] = [o for o in dates.get("obs", []) if o["type"] not in kinds] + seen
    if not dates.get("obs"):
        return
    freq = [o["days_per_week"] for o in observe.extract(text) if o["type"] == "frequency"]
    if freq and any(o["type"] == "date_range" for o in dates["obs"]) and \
            (_active(session, "days_per_week") or {}).get("value") != freq[0]:
        # dates known, then "har hafte chaar din": the days come from that range, never 4 × 4.3 weeks
        old = _active(session, "days_per_week")
        if old:
            old["status"] = "superseded"
        _store(session, "days_per_week", freq[0], text, PRIMARY, "high")["source"] = "python"
    obs = list(dates["obs"])
    dpw = _active(session, "days_per_week")
    if dpw and not any(o["type"] == "weekdays" for o in obs):
        obs.append({"type": "frequency", "days_per_week": dpw["value"]})
    entry, amb = derive.calendar_days(obs)
    dates["need_weekdays"] = bool(amb)
    if not entry:
        return
    old = _active(session, "regular_days")
    if old and old.get("calendar") == entry["calendar"]:
        return
    if old:
        old["status"] = "superseded"
    quote = next((w for w in reversed(_worker_words(session, text)) if observe.read_dates(w)[0]), text)
    e = _store(session, "regular_days", entry["value"], quote, PRIMARY, "high")
    e.update(source="python_calendar", calendar=entry["calendar"], path=entry["path"])
    if entry["calendar"].get("approx"):           # the estimate is said aloud: "…, 16 din, hafte mein 4 din — kareeb 9 din."
        dates["say"] = c.dates_talk.confirm(session.get("language"), entry, ask=False)


def _python_week_days(session, text):
    """The answer to Python's "In a normal week, how many days do you work?" (or to the extra-day question),
    read by Python so the weekly wage is divided by the worker's own number, never an assumed 6."""
    wd = session.get("week_days") or {}
    if wd.pop("pending", False):
        obs = observe.extract(text)
        seen = [o["days_per_week"] for o in obs if o["type"] == "frequency"]
        groups = c.amount_groups(text)
        bare = len(groups) == 1 and 1 <= groups[0][0] <= 7 and all(
            o["type"] in ("explicit_days", "rate") and o.get("value") == groups[0][0] for o in obs)
        n = (seen or ([groups[0][0]] if bare else [None]))[0]
        if n is None:
            wd["unknown"] = True
        elif (_active(session, "days_per_week") or {}).get("value") != n:
            old = _active(session, "days_per_week")
            if old:
                old["status"] = "superseded"
            _store(session, "days_per_week", n, text, PRIMARY, "high")["source"] = "python"
    if wd.pop("extra_pending", False):
        amounts = [v for v, *_ in c.amount_groups(text) if v > 7]
        if amounts:                                  # a different amount for the extra day: its own line
            _store(session, "bonus", amounts[0], text, PRIMARY, "high")["source"] = "python_extra_day"
            old = _active(session, "regular_days")
            if old:
                old["status"] = "superseded"
            _store(session, "regular_days", wd["per_week"], text, PRIMARY, "high")["source"] = "python_extra_day"


def _week_days_question(session, d):
    """Python asks the days in a normal week before a weekly wage is split into a daily rate; a week longer than
    normal then asks how the extra day was paid."""
    wd = session.setdefault("week_days", {})
    weekly, days = _active(session, "weekly_rate"), _active(session, "regular_days")
    if not weekly or not days or d.get("wage_plan") or _active(session, "daily_rate") or \
            not c.dates_talk.supported(session.get("language")):
        return None
    dpw = _active(session, "days_per_week")
    if not dpw and not wd.get("asked"):
        wd.update(asked=True, pending=True)
        reply = c._ask_python(session, "week_days", c.ASK_RATE)
        reply["facts"] = dict(session["facts"])
        return reply
    if dpw and days["value"] > dpw["value"] and not wd.get("extra_asked") and days.get("source") != "python_extra_day":
        n, worked = dpw["value"], days["value"]
        rate = round(weekly["value"] / n)
        wd.update(extra_asked=True, extra_pending=True, per_week=n)
        said = c.dates_talk.weekly_split(session.get("language"), weekly["value"], n, rate)
        reply = c._ask_python(session, "extra_day", c.ASK_RATE, said,
                              c.dates_talk.extra_day(session.get("language"), worked, n, rate))
        reply["facts"] = dict(session["facts"])
        return reply
    return None


def _pre_readback(session, d):
    """Python's question before a read-back that would rest on a number the worker never said (the month of a
    part month, or the month and then the weeks of weekly overtime); None when nothing is missing."""
    kind = c.pre_readback_question(session)
    if not kind:
        return None
    session["pyq"] = kind
    reply = c._ask_python(session, kind, c.ASK_PAYMENTS)
    reply["facts"] = dict(session["facts"])
    return reply


def _python_pyq(session, text):
    """The answer to Python's month / working-days / overtime-weeks question, read by Python (no model turn):
    stored in the ledger, then the next such question or the read-back. "pata nahi" keeps the fallback, which
    the read-back says aloud. None when the worker said a wage number instead (the agent takes that turn)."""
    kind = session.pop("pyq", None)
    if not kind:
        return None
    obs = observe.extract(text)
    if any(o["type"] in ("rate", "advance", "payment") and (o.get("value") or 0) > 31 for o in obs):
        return None
    month = next((o for o in obs if o["type"] == "month_name"), None)
    if not month and kind in ("work_month", "ot_month"):
        # "this month" / "last month" answers to "which month?": resolve to a specific month; the read-back says it
        # back for the worker to confirm with yes/no
        import re as _re, reminders as _rm
        _tl = (text or "").lower()
        if _re.search(r"\b(this|current)\s+month\b|\bis\s+mahine\b|\biss\s+mahine\b|इस\s+महीने|ह्या\s+महिन्यात|या\s+महिन्यात|આ\s+મહિને", _tl):
            _n = _rm.today(); month = {"month": _n.month, "year": _n.year}
        elif _re.search(r"\blast\s+month\b|\bpichhle\s+mahine\b|\bpichle\s+mahine\b|पिछले\s+महीने|गेल्या\s+महिन्यात|ગયા\s+મહિને", _tl):
            _n = _rm.today(); _y, _m = (_n.year - 1, 12) if _n.month == 1 else (_n.year, _n.month - 1)
            month = {"month": _m, "year": _y}
    groups = [v for v, *_ in c.amount_groups(text)]
    if kind in ("work_month", "ot_month") and month:
        old = _active(session, "dispute_month")
        if old:
            old["status"] = "superseded"
        _store(session, "dispute_month", month["month"], text, PRIMARY, "high")["source"] = "python"
    elif kind == "work_month" and len(groups) == 1 and 15 <= groups[0] <= 31:
        _store(session, "agreed_days", groups[0], text, PRIMARY, "high")["source"] = "python"
    elif kind == "ot_weeks" and len(groups) == 1 and 1 <= groups[0] <= 6:
        session.setdefault("extras", {})["ot_weeks_said"] = groups[0]
    d = sync(session)
    asked = _pre_readback(session, d)
    if asked is not None:
        return asked
    lang = session.get("language", "hi")
    c._advance_to(session, c.CONFIRM)
    rb, rb_lang = c.localise(session, c.readback(session["facts"], lang, extras=session["extras"],
                                                 plan=c.current_plan(session)))
    return c._reply(session, rb, line_lang=rb_lang, action="agent_readback", facts=dict(session["facts"]))


RATE_KINDS = {"month": "monthly_rate", "week": "weekly_rate", "day": "daily_rate", "job": "job_total"}
_DAILY_ASK = re.compile(r"\broz(ana)?\b[^?]*kit|din ki mazdoori|din ki majdoori|ek din ke|din ka kitna|per day|a day\?|"
                        r"daily (?:wage|rate|pay)|each day|every day|har din|हर दिन|रोज़?[^?]*कितन|एक दिन|दिन की मज़दूरी|"
                        r"दिन की मजदूरी|दिवसाची|રોજના|રોજની|દિવસના", re.I)


def _no_wage(session):
    return not any(_active(session, k) for k in RATE_KINDS.values())


def _rate_type_line(session, line):
    """The agent's line with its daily-rate question replaced by Python's wage-type question, when no wage is
    known yet ("Mazdoori kaise tay hui thi — mahine ka, hafte ka, ya roz ka?"); None when nothing changes."""
    if not c.dates_talk.supported(session.get("language")) or not _no_wage(session):
        return None
    if not any(_DAILY_ASK.search(x or "") and "?" in (x or "") for x in line):
        return None
    keep = lambda t: " ".join(p for p in re.split(r"(?<=[.?!।])\s+", (t or "").strip()) if p and not p.endswith("?"))  # noqa: E731
    q = c.localise(session, c.STATES[c.ASK_RATE]["question_hi"])[0]
    return tuple((keep(a) + " " + b).strip() for a, b in zip(line, q))


def _month_in_play(session):
    if any(_active(session, k) for k in ("period_months", "dispute_month", "agreed_days")):
        return True
    cal = (_active(session, "regular_days") or {}).get("calendar") or {}
    if cal.get("start"):
        s, e = date.fromisoformat(cal["start"]), date.fromisoformat(cal["end"])
        return s.day == 1 and e == calendar_utils.month_end(e.year, e.month)
    return False


def _rate_kind_question(session, text):
    """A wage the model filed with no type in the worker's words ("kuch total 10,000 nakki hua tha") is not assumed
    monthly: unless a month is in play, Python asks once "10,000 mahine ka hai, hafte ka, roz ka, ya poore kaam ka
    total?"; the answer is stored by Python (_python_rate_kind)."""
    ra = session.setdefault("rate_ask", {})
    if ra.get("asked_kind") or not c.dates_talk.supported(session.get("language")):
        return None
    for kind in RATE_KINDS.values():
        e = _active(session, kind)
        if not e or str(e.get("source", "")).startswith("python"):
            continue
        said = next((w for w in reversed(_worker_words(session, text)) if e.get("quote") and e["quote"] in w), e.get("quote") or "")
        typed = c.rate_kind(said) or any(o["type"] == "rate" and o.get("per") not in (None, "hour") for o in observe.extract(said))
        if typed or (kind == "monthly_rate" and _month_in_play(session)):
            return None
        e["status"] = "superseded"
        ra.update(pending=e["value"], asked_kind=True)
        sync(session)
        reply = c._ask_python(session, "rate_kind", c.ASK_RATE, None, c.dates_talk.rate_kind(session.get("language"), e["value"]))
        reply["facts"] = dict(session["facts"])
        return reply
    return None


def _python_rate_kind(session, text):
    """The answer to Python's wage-type questions: the type of a pending amount, or "mahine ka" alone."""
    ra = session.get("rate_ask") or {}
    kind = c.rate_kind(text)
    if ra.get("pending") is not None and kind:
        amounts = [v for v, *_ in c.amount_groups(text) if v >= 10]
        v = amounts[0] if len(amounts) == 1 else ra.pop("pending")
        ra.pop("pending", None)
        _store(session, RATE_KINDS[kind], v, text, PRIMARY, "high")["source"] = "python_rate_kind"


def _ledger_period(session):
    e = _active(session, "period_months") or _active(session, "period_weeks")
    if not e:
        return None
    return {"type": "period", "value": e["value"], "unit": "month" if e["kind"] == "period_months" else "week",
            "range": e.get("range")}


def _date_question(session, d):
    """Python asks for the dates before the agent can read back a day count that rests on an assumption
    (4.33 weeks or 26 days a month, 6 days a week); after two "pata nahi" the read-back says the assumption."""
    if d.get("wage_plan") or "days" in (session.get("facts") or {}) and not d.get("assumption_used"):
        return None
    dates = session.setdefault("dates", {"asked": 0, "unknown": 0})
    if dates.get("need_weekdays") and not _active(session, "regular_days") and dates.get("asked", 0) < 4:
        q = c.dates_talk.question(session.get("language"), "weekdays")
        if q:
            dates["pending"], dates["asked"] = True, dates.get("asked", 0) + 1
            session["state"] = c.ASK_DAYS
            return c._reply(session, q, action="ask_dates", qtype="ask_dates:weekdays", facts=dict(session["facts"]))
    entry = d.get("days_entry") or {}
    if not entry.get("assumption_used") or not c._dates_due(session, "days", entry):
        return None
    dates["pending"] = True
    reply = c._ask_dates(session, period=_ledger_period(session))
    reply["facts"] = dict(session["facts"])
    return reply


# ---------- Fix 0: the dates, then the month, then the days worked, before the advance (agent path) ----------
# Once the wage and its type are known and no dates are in play, Python asks "Kis tareekh se kis tareekh tak kaam
# kiya?". Dates -> "Is avadhi mein kitne din kaam kiya?"; "pata nahi" -> the month -> "Is mahine mein kitne din?";
# "pata nahi" again -> "Kul kitne din?"; a third "pata nahi" -> the assumption, said aloud at the read-back.
# "poora mahina" / "full month" -> the whole month, no day count. An answer that carries other wage facts (an
# advance, a rate, overtime, days a week) is the agent's turn: the date questions stop there.
_FULL_MONTH = re.compile(r"\b(?:poo?ra|pure|poore)\s+mahin[ae]\b|\bfull\s+month\b|\bwhole\s+month\b|\bentire\s+month\b|"
                         r"पूरा\s+महीना|पूरे\s+महीने|पूर्ण\s+महिना|संपूर्ण\s+महिना|આખો\s+મહિનો|પૂરો\s+મહિનો", re.I)
_THIS_MONTH = re.compile(r"\b(?:this|current)\s+month\b|\bis\s+mahine\b|\biss\s+mahine\b|इस\s+महीने|ह्या\s+महिन्यात|"
                         r"या\s+महिन्यात|આ\s+મહિને", re.I)
_LAST_MONTH = re.compile(r"\blast\s+month\b|\bpich?hle\s+mahine\b|पिछले\s+महीने|गेल्या\s+महिन्यात|ગયા\s+મહિને", re.I)
_WAGE_KINDS = ("monthly_rate", "weekly_rate", "daily_rate")
_THIS_WEEK = re.compile(r"\b(?:this|current|last)\s+week\b|\b(?:is|iss|pich?hle)\s+hafte\b|इस\s+हफ़्ते|इस\s+हफ्ते|"
                        r"पिछले\s+हफ़्ते|पिछले\s+हफ्ते|ह्या\s+आठवड्यात|या\s+आठवड्यात|આ\s+અઠવાડિયે", re.I)


def _dates_in_play(session):
    d = session.get("dates") or {}
    return bool(d.get("obs")) or bool(_active(session, "dispute_month")) or \
        bool(((_active(session, "regular_days") or {}).get("calendar") or {}).get("start"))


def _dates_first_ask(session):
    """The first date question, once the wage and its type are known and no dates are in play; None otherwise."""
    lang = session.get("language")
    if session.get("dq") or session.get("dq_done") or not c.dates_talk.supported(lang) or \
            session["state"] not in COLLECT or not any(_active(session, k) for k in _WAGE_KINDS) or \
            _dates_in_play(session) or \
            any(_active(session, k) for k in ("regular_days", "period_months", "period_weeks")) or \
            any(_THIS_WEEK.search(t.get("worker") or "") or
                any(o["type"] in ("period", "explicit_days") for o in observe.extract(t.get("worker") or ""))
                for t in session.get("turns") or []):
        # a day count or a period the worker already gave ("3 din", "is hafte", "5-6 mahine") has its own path
        # (the dates are asked there before any assumed day count); this asks when neither was said
        return None
    session["dq"] = "dates"
    session.setdefault("pyq_done", []).append("work_month")     # the month question is part of these questions
    session["state"] = c.ASK_DAYS
    return c._reply(session, c.dates_talk.question(lang, "dates"), action="ask_dates", qtype="ask_dates:dates",
                    facts=dict(session["facts"]))


def _month_said(text, obs):
    m = next((o for o in obs if o["type"] == "month_name"), None)
    if m:
        return m["month"], m.get("year")
    import reminders
    now = reminders.today()
    if _THIS_MONTH.search(text or ""):
        return now.month, now.year
    if _LAST_MONTH.search(text or ""):
        return (12, now.year - 1) if now.month == 1 else (now.month - 1, now.year)
    return None


def _days_said(text, obs):
    n = next((o["value"] for o in obs if o["type"] == "explicit_days"), None)
    if n is None:
        groups = [v for v, *_ in c.amount_groups(text)]
        n = groups[0] if len(groups) == 1 and not obs else None
    return int(n) if n is not None and 1 <= n <= 31 and float(n).is_integer() else None


def _set_month(session, month, text):
    old = _active(session, "dispute_month")
    if old and old["value"] != month:
        old["status"] = "superseded"
    if not old or old["value"] != month:
        _store(session, "dispute_month", month, text, PRIMARY, "high")["source"] = "python"


def _set_days(session, n, text):
    """The days worked, with the worker's dates kept on the entry (the monthly wage is ÷ the calendar days in them)."""
    old = _active(session, "regular_days")
    cal = None
    rng = next((o for o in reversed((session.get("dates") or {}).get("obs") or []) if o["type"] == "date_range"), None)
    if rng and _active(session, "monthly_rate"):    # a monthly wage is ÷ the calendar days in the dates; a weekly
        cal = {"start": rng["start"], "end": rng["end"]}   # or daily wage needs only the count (the bill keeps the dates)
    if old:
        old["status"] = "superseded"
    e = _store(session, "regular_days", n, text, PRIMARY, "high")
    e["source"] = "python_dates_first"
    if cal:
        e["calendar"] = cal


def _month_words(session, month, year=None):
    """("October 2026.", "अक्टूबर 2026।") — the month Python took, said back before the next question."""
    import bill_dates
    y, m = calendar_utils.most_recent(year, month)
    lang = session.get("language", "hi")
    if lang == "hi":
        return (f"Theek hai, {bill_dates._m(y, m, 'roman')}. ", f"ठीक है, {bill_dates._m(y, m, 'hi')}। ")
    key = {"en-mix": "en", "mr": "mr", "gu": "gu"}.get(lang, "en")
    word = {"en": "All right", "mr": "ठीक आहे", "gu": "ઠીક છે"}[key]
    s = f"{word}, {bill_dates._m(y, m, key)}. "
    return (s, s)


def _dates_first_next(session, prefix=None):
    """The date questions are done: the next missing fact (the rules' question), or the read-back."""
    session.pop("dq", None)
    session["dq_done"] = True
    d = sync(session)
    st = next((st for f, st in c.ORDER if f not in session["facts"]), None)
    lang = session.get("language", "hi")
    if st is not None and not d.get("complete"):
        line, ll = c.localise(session, c._ask(session, st))
        return c._reply(session, c._with(prefix, line), line_lang=ll, action="agent_dates", facts=dict(session["facts"]))
    asked = _pre_readback(session, d)
    if asked is not None:
        return asked
    c._advance_to(session, c.CONFIRM)
    rb, rb_lang = c.localise(session, c.readback(session["facts"], lang, extras=session["extras"],
                                                 plan=c.current_plan(session)))
    return c._reply(session, c._with(prefix, rb), line_lang=rb_lang, action="agent_readback", facts=dict(session["facts"]))


def _dates_first_answer(session, text):
    """The answer to one of the date questions, read by Python (no model turn); None when it is the agent's."""
    stage = session.get("dq")
    if not stage:
        return None
    lang = session.get("language")
    obs = observe.extract(text)
    seen = observe.read_dates(text)[0]
    if any(o["type"] in ("rate", "advance", "payment", "overtime", "overtime_hours", "frequency", "deduction", "bonus")
           for o in obs):
        session.pop("dq", None)                    # other wage facts: the agent's turn; no more date questions
        session["dq_done"] = True
        return None
    q = lambda kind, prefix=None: c._reply(session, c._with(prefix, c.dates_talk.question(lang, kind)),  # noqa: E731
                                           action="ask_dates", qtype=f"ask_dates:{kind}", facts=dict(session["facts"]))
    full = bool(_FULL_MONTH.search(text or ""))
    rng = next((o for o in seen if o["type"] == "date_range"), None)
    month = _month_said(text, obs + seen)
    days = _days_said(text, obs) if not rng and not month else next(
        (o["value"] for o in obs if o["type"] == "explicit_days"), None)
    if rng:                                        # exact dates (_python_calendar keeps them): the days worked in them
        if days:
            _set_days(session, int(days), text)
            return _dates_first_next(session)
        session["dq"] = "range_days"
        session["state"] = c.ASK_DAYS
        return q("range_days")
    if month:
        _set_month(session, month[0], text)
        if full:
            session.setdefault("dates", {"asked": 0, "unknown": 0})["full_month"] = True
            return _dates_first_next(session, _month_words(session, *month))
        if days:
            _set_days(session, int(days), text)
            return _dates_first_next(session, _month_words(session, *month))
        session["dq"] = "month_days"
        return q("month_days_worked", _month_words(session, *month))
    if full:                                       # "poora mahina" with no month yet: which month
        session.setdefault("dates", {"asked": 0, "unknown": 0})["full_month"] = True
        session["dq"] = "month"
        return q("month")
    if stage in ("range_days", "month_days", "days") and days:
        _set_days(session, int(days), text)
        return _dates_first_next(session)
    if days and stage in ("dates", "month"):
        _set_days(session, int(days), text)
        return _dates_first_next(session)
    # "pata nahi" (or nothing usable): the next question in the chain, then the assumption at the read-back
    nxt = {"dates": "month", "month": "days"}.get(stage)
    if nxt == "month":
        session["dq"] = "month"
        return q("month")
    if nxt == "days":
        session["dq"] = "days"
        return q("range_days_simple")
    return _dates_first_next(session)


def _asks_total_days(line):
    low = (line or "").lower()
    return bool(re.search(r"how many days|kitne din|कितने दिन|किती दिवस|કેટલા દિવસ|total days|days in total", low))


def turn(session, text, chat=None, log=None):
    """One worker turn through the agent. Returns a reply dict like conversation.step(), or None."""
    import worker_help
    if worker_help.fixed_answer(text):
        # Fixes 4/5: "who built you", "are you government", "minimum wage": Python's checked answer in the session
        # language, then the pending question (live test D2 fell to the 'say that once more' template; E1 refused)
        reply = c.general_step(session, text)
        if reply is not None:
            return reply
    memory(session)
    session.pop("agent_failure", None)
    adopt_fallback_facts(session)
    _python_period_facts(session, text)
    _python_wage_facts(session, text)
    _python_calendar(session, text)
    _python_week_days(session, text)
    _python_rate_kind(session, text)
    state = session["state"]
    c.record_turn(session, text, state, action="agent")
    session["turn_count"] = session.get("turn_count", 0) + 1
    answered = _python_pyq(session, text)
    if answered is not None:
        session["turns"][-1]["guarded"] = "month or weeks asked before an assumed divisor"
        return answered
    answered = _dates_first_answer(session, text)
    if answered is not None:
        session["turns"][-1]["guarded"] = "the dates, the month or the days worked, read by Python"
        return answered
    final, trace = think(session, text, chat, log)
    session["turns"][-1]["agent_tools"] = [{"tool": t["tool"], "ok": t["result"].get("ok", True),
                                           **({"kind": t["args"].get("kind"), "value": t["args"].get("value")}
                                              if isinstance(t["args"], dict) and "kind" in t["args"] else {})}
                                          for t in trace]
    if final is None:
        session["agent_failure"] = (_failure(trace) or [{"tool": None, "error": session.get("llm_error")}]) + \
            [{"tool": "rounds", "error": " | ".join(",".join(r) for r in session.get("agent_rounds", []))}]
        if log:
            log.warning("agent did not finish: %s", session["agent_failure"])
        feedback.record("agent_fallback", reason=session.get("llm_error"), language=session.get("language"),
                        error="; ".join(f"{x['tool']}: {x['error']}" for x in session["agent_failure"]))
        c._undo_turn(session)              # the rules path records this turn itself
        return None
    if final.get("danger") is True:
        c._undo_turn(session)              # danger_reply records the turn
        return c.danger_reply(session, text)
    memory(session)["decisions"].append({"turn": len(session["turns"]), "summary": str(final.get("summary") or "")[:200],
                                         "tools": [t["tool"] for t in trace]})
    session["turns"][-1]["decision"] = str(final.get("summary") or "")[:200]
    if final.get("note"):
        c._note(session, str(final["note"])[:120])
    _python_calendar(session, text)        # the dates win over a day count the model took from the same words
    d = sync(session)
    if final.get("fixed_answer") not in FIXED:
        asked = _week_days_question(session, d)
        if asked is not None:
            session["turns"][-1]["guarded"] = "days a week asked before a weekly wage is split"
            return asked
        asked = _date_question(session, d)
        if asked is not None:
            session["turns"][-1]["guarded"] = "dates asked before an assumed day count"
            return asked
        asked = _rate_kind_question(session, text)
        if asked is not None:
            session["turns"][-1]["guarded"] = "a wage with no type: its type asked, not assumed"
            return asked
        asked = _dates_first_ask(session)
        if asked is not None:
            session["turns"][-1]["guarded"] = "the dates asked before the advance"
            return asked
    lang = session.get("language", "hi")
    reply = str(final["reply"]).strip()
    deva = str(final.get("reply_devanagari") or reply).strip()
    if final.get("fixed_answer") in FIXED:
        at_readback = state == c.CONFIRM and not any(t["tool"] not in ("respond",) and t["result"].get("ok", True) and
                                                     t["tool"].startswith(("record", "remove")) for t in trace)
        reply, deva = _fixed_line(session, final["fixed_answer"], d["complete"], text)
        if at_readback:                    # nothing changed: the worker can still just say yes
            return c._reply(session, (reply, deva if lang == "hi" else reply), line_lang=lang, action="side_question",
                            facts=dict(session["facts"]))
        if d["complete"]:
            final["ready_for_readback"] = True
    elif final.get("_trim"):
        reply, deva = one_question(reply), one_question(deva)
        session["turns"][-1]["guarded"] = "one question (trimmed)"
    line = (reply, deva if lang == "hi" else reply)
    if final.get("fixed_answer") not in FIXED and not (final.get("ready_for_readback") and d["complete"]):
        typed = _rate_type_line(session, line)
        if typed:                                  # never "how much per day?" before the wage type is known
            line = typed
            session["turns"][-1]["guarded"] = "wage type asked, not a daily rate"
        one = _split_money_question(session, line)
        if one:
            line = one
            session["turns"][-1]["guarded"] = "advance and payment asked apart"
    say = (session.get("dates") or {}).pop("say", None)
    if say and final.get("fixed_answer") not in FIXED:
        line = (say[0] + " " + line[0], say[1] + " " + line[1])
    extra = {"facts": dict(session["facts"]), "agent_tools": [t["tool"] for t in trace],
             "decision": session["turns"][-1]["decision"]}
    if final.get("ready_for_readback") and d["complete"] and final.get("fixed_answer") not in FIXED:
        asked = _pre_readback(session, d)
        if asked is not None:
            session["turns"][-1]["guarded"] = "month or weeks asked before an assumed divisor"
            return asked
    if final.get("ready_for_readback") and d["complete"]:
        c._advance_to(session, c.CONFIRM)
        intro = (line[0] + " ", line[1] + " ") if final.get("fixed_answer") in FIXED else c._statements(line)
        if intro and session.get("language_locked") and lock.violates(intro[1] if lang == "hi" else intro[0], lang):
            intro = None                   # a line in another language is dropped; Python's read-back says everything
        ex = _assumption_line(d, lang) if not d.get("wage_plan") else ("", "")
        rb, rb_lang = c.localise(session, c.readback(session["facts"], lang, extras=session["extras"],
                                                     plan=c.current_plan(session)))
        head = (intro or ("", ""))
        out = (head[0] + ex[0] + rb[0], head[1] + ex[1] + rb[1])
        return c._reply(session, out, line_lang=rb_lang, action="agent_readback", **extra)
    # still talking (or clarifying after the read-back): the next message comes back to the agent
    session["state"] = next((st for f, st in c.ORDER if f not in session["facts"]), c.ASK_PAYMENTS)
    if final.get("fixed_answer") in FIXED:
        extra["intentional_repeat"] = True         # the answer, then the pending question again: not a loop
    return c._reply(session, line, line_lang=lang, action="agent", **extra)
