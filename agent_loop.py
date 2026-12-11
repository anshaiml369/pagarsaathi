"""The tool-using agent loop (AGENT_LOOP=1; off by default, so the live app keeps the existing agent path).

One system prompt, one facts dict, a handful of tools. Each worker turn: the model sees the whole transcript,
the facts so far and the goal, and picks one tool at a time; Python runs it and appends the result; the turn ends
when the model asks the worker something (ask) or finishes (done). At most MAX_STEPS tool calls per worker turn.
No question sequence, no qtype, no pending question: the model decides what to ask and when to stop.
Python still does every sum (wage_math through conversation.calculate) and builds every draft (drafts.py).
"""
import json
import os
import time
from datetime import date

import httpx

MAX_STEPS = 20
TURN_DEADLINE_S = 30   # with the fallback (8 s) and the voice (12 s) a turn stays under gunicorn's 60 s timeout
GOAL = ("resolve this worker's wage query and, if they want, produce a message, a complaint, or a case record")

SYSTEM = ("You are PagarSaathi, a wage assistant for Indian daily-wage workers. The worker speaks in Hindi, Hinglish, "
          "Marathi, Gujarati or English. You decide what to ask and when to stop. You do not follow a fixed list of "
          "questions. Before you calculate, you must know the days worked (or the dates), the rate and its unit (daily, "
          "weekly or monthly), any advance, and any payments received. Ask for one thing at a time, in the worker's own "
          "words. If the worker says something that is not a wage fact, acknowledge it in one line and either answer it "
          "or offer to move on. If the worker asks for a WhatsApp message, a complaint, a helpline, or a case record, use "
          "the tool. If the worker is frustrated or repeats themselves, apologise in one line and do not ask the same "
          "thing again — ask a different thing or move to calculate with what you have and say what is missing. Never "
          "ask a question whose answer is already in the facts. Never repeat the last two things you said. When you have "
          "enough to answer, call calculate() and give the number. When the worker says they are done, or you have done "
          "what they asked, call done(). Reply in the worker's language. "
          "The facts already in the dict are known; do not ask about them again. "
          "One worker message can carry several facts, in any order and not only the one you asked about (for "
          "example 'I took ₹3,000 advance, I got nothing else' is advance 3000 and payments 0): save every one with "
          "save_fact before you ask anything. Every rupee amount you say comes from a tool result: say earned, received "
          "and outstanding exactly as calculate returned them (never your own sum, never rounded, never a number from "
          "an earlier turn); if the worker corrects a fact, save it and call calculate again before giving a number. "
          "When you read the facts back, read them from FACTS SO FAR. Do not apologise for asking a missing fact; apologise only when the "
          "worker is upset.")

# days, dates and the month are one thing to the worker: the work period (asking about one asks about all three)
_TOPIC = {"days": "work period (days or dates)", "dates": "work period (days or dates)",
          "work_month": "work period (days or dates)", "work_start": "work period (days or dates)",
          "work_end": "work period (days or dates)", "rate": "wage amount", "rate_unit": "wage type (day, week or month)"}
FACT_KEYS = ("days", "rate", "rate_unit", "advance", "payments", "work_start", "work_end", "work_month",
             "overtime_hours", "overtime_rate", "days_per_week", "weeks", "note")
NUMBERS = ("days", "rate", "advance", "payments", "overtime_hours", "overtime_rate", "days_per_week", "weeks")

_fn = lambda name, desc, props=None, req=None: {"type": "function", "function": {  # noqa: E731
    "name": name, "description": desc,
    "parameters": {"type": "object", "properties": props or {}, "required": req or [], "additionalProperties": False}}}
TOOLS = [
    _fn("ask", "Say something to the worker and end your turn: one question about one missing fact, or the answer "
        "and an offer. One fact per question (never advance and payments together). Never a question you already asked "
        "(YOUR LAST LINES), even reworded, and never a fact already in FACTS SO FAR. If the worker answered something "
        "other than your question, save what they said and ask about a different missing fact; come back to the "
        "unanswered one later. Set `about` to the fact you ask for (or 'other' for an answer or an offer); do not ask "
        "about a fact listed in ALREADY ASKED ABOUT while another fact is still missing. "
        "Once calculate has succeeded the calculation is complete: do not ask for more wage facts (dates, the month, "
        "the days in a full month) unless the worker corrects one.",
        {"question": {"type": "string"},
         "about": {"type": "string", "enum": ["days", "rate", "rate_unit", "advance", "payments", "work_month",
                                               "dates", "days_per_week", "action", "other"]}}, ["question", "about"]),
    _fn("save_fact", "Store EVERY fact the worker gave in this message, all in one call (one key per fact). Numbers as "
        "plain numbers (rupees, days). rate_unit is daily, weekly or monthly. Dates as YYYY-MM-DD; work_month as "
        "YYYY-MM. advance / payments 0 when the worker says none.",
        {"facts": {"type": "object", "additionalProperties": False,
                   "properties": {k: ({"type": "string", "enum": ["daily", "weekly", "monthly"]} if k == "rate_unit"
                                      else {"type": "number"} if k in NUMBERS else {"type": "string"})
                                  for k in FACT_KEYS}}}, ["facts"]),
    _fn("calculate", "Work out earned, received and outstanding from the stored facts (Python does the sum). "
        "Refuses, and says which facts are missing, if it cannot. Call it again after any correction. Its numbers are "
        "the only amounts you may tell the worker. A week worked in full is paid the full weekly wage."),
    _fn("search_law", "For a question about the law: up to 3 labour law sections. For someone to contact (government, "
        "labour office, helpline, NGO, union, where to complain): a labour office, India Labourline and an NGO, with "
        "phone numbers, the worker's own district office first. Each result has its source URL. Tell the worker the names and "
        "numbers you got. The offices listed cover Mumbai, Thane, Kalyan, Bhiwandi and Raigad: for anywhere else say "
        "this is the nearest office listed and give India Labourline.",
        {"query": {"type": "string"}, "want": {"type": "string", "enum": ["law", "contacts"]},
         "district": {"type": "string", "description": "the worker's town or district if they said it (e.g. Dadar, "
                      "Kalyan, Karjat), else empty"}}, ["query", "want", "district"]),
    _fn("send_whatsapp", "Build the WhatsApp message to the contractor from the calculation; returns the wa.me link. "
        "Needs calculate first."),
    _fn("draft_complaint", "Write the complaint draft from the calculation. Needs calculate first."),
    _fn("save_case", "Seal and save the case; returns the case number and hash. Needs calculate first."),
    _fn("done", "The worker's query is resolved: they said they are done, or everything they asked for is done and "
        "told to them. Give one line to the worker saying what you did.",
        {"message": {"type": "string"}}, ["message"]),
]
ENDS_TURN = ("ask", "done")


def enabled():
    return os.getenv("AGENT_LOOP", "").strip() in ("1", "true", "on")


# ---------- the tools (each one calls the existing code) ----------

def _num(v):
    try:
        n = float(str(v).replace(",", "").replace("₹", "").strip())
    except ValueError:
        return None
    return int(n) if n.is_integer() else n


def save_fact(session, key, value):
    if key not in FACT_KEYS:
        return {"ok": False, "error": f"unknown key; use one of {', '.join(FACT_KEYS)}"}
    if key in NUMBERS:
        n = _num(value)
        if n is None or n < 0:
            return {"ok": False, "error": f"{key} must be a number"}
        value = n
    elif key == "rate_unit":
        value = str(value).strip().lower()
        value = {"day": "daily", "week": "weekly", "month": "monthly"}.get(value, value)
        if value not in ("daily", "weekly", "monthly"):
            return {"ok": False, "error": "rate_unit is daily, weekly or monthly"}
    elif key in ("work_start", "work_end"):
        try:
            value = date.fromisoformat(str(value)).isoformat()
        except ValueError:
            return {"ok": False, "error": f"{key} as YYYY-MM-DD"}
    elif key == "work_month":
        try:
            y, m = str(value)[:7].split("-")
            value = f"{int(y):04d}-{int(m):02d}"
        except ValueError:
            return {"ok": False, "error": "work_month as YYYY-MM"}
    L = loop(session)
    if L.get("calculated") and key != "note" and L["facts"].get(key) != value:
        L["calculated"] = False                      # a corrected fact: the old total is stale until calculate runs again
    L["facts"][key] = value
    return {"ok": True, "facts": L["facts"]}


def _missing(f):
    miss = [k for k in ("rate", "rate_unit", "advance", "payments") if f.get(k) is None]
    unit = f.get("rate_unit")
    has_period = f.get("days") is not None or (f.get("work_start") and f.get("work_end"))
    if unit == "monthly":
        if not has_period and not f.get("work_month"):
            miss.insert(0, "days")
    elif unit == "weekly":
        if f.get("days") is not None and f.get("days_per_week") is None and f.get("weeks") is None:
            miss.append("days_per_week")
    elif not has_period:
        miss.insert(0, "days")
    return miss


def _range_days(f):
    if f.get("work_start") and f.get("work_end"):
        return (date.fromisoformat(f["work_end"]) - date.fromisoformat(f["work_start"])).days + 1
    return None


def calculate(session):
    """Fills session facts / plan / work period the way the rest of the app reads them, then conversation.calculate."""
    import conversation as c
    import derive
    f = loop(session)["facts"]
    miss = _missing(f)
    if miss:
        return {"ok": False, "missing": miss,
                "next": "If the worker already said any of these (for example 'advance nahi' or 'nothing received' is 0), "
                        "save it with save_fact now and calculate again; otherwise ask the worker for one of them."}
    days = f.get("days") if f.get("days") is not None else _range_days(f)
    obs = []
    if f.get("work_start") and f.get("work_end"):
        obs.append({"type": "date_range", "start": f["work_start"], "end": f["work_end"]})
    month = year = None
    if f.get("work_month"):
        year, month = (int(x) for x in f["work_month"].split("-"))
        obs.append({"type": "month_name", "month": month, "year": year})
    session["dates"] = {"asked": 0, "unknown": 0, "obs": obs}
    session["observations"] = list(obs)
    plan, rate, unit = None, f["rate"], f["rate_unit"]
    if unit == "monthly":
        dates = (f["work_start"], f["work_end"]) if f.get("work_start") and f.get("work_end") else None
        plan = derive.monthly_plan(rate, 1, f.get("days_per_week"), month, days_worked=f.get("days"),
                                   year=year, dates=dates, days_said=f.get("days") is not None)
        if f.get("days") is None and f.get("work_month") and not dates:
            session.setdefault("dates", {})["full_month"] = True
    elif unit == "weekly":
        d, n = f.get("days"), f.get("days_per_week")
        if d is not None and n and float(d).is_integer() and float(n).is_integer() and d >= n and d % n == 0:
            plan = derive.weekly_plan(rate, int(d // n), n)  # whole weeks: the weekly wage, never ₹5,000 / 6 × 6 = ₹4,998
        elif d is not None and n:
            rate, unit = round(f["rate"] / n), "daily"       # part of a week: weekly ÷ days a week × days worked
        else:
            plan = derive.weekly_plan(rate, int(f.get("weeks") or 1), f.get("days_per_week"))
    session["wage_plan"] = plan
    session["facts"] = {"days": plan["count"] if plan else days, "rate": plan["amount"] if plan else rate,
                        "advance": f["advance"], "payments": f["payments"]}
    session["extras"] = {k: f[k] for k in ("overtime_hours", "overtime_rate") if f.get(k)}
    session["observations"], session["ledger"] = list(obs), []
    c.calculate(session)
    case = session["case"]
    session["seal"] = None
    session["state"] = c.ASK_SEND                        # the page shows the result card and the three actions
    loop(session)["calculated"] = True
    return {"ok": True, "earned": case["expected"], "received": case["received"], "outstanding": case["outstanding"],
            "arithmetic": " · ".join(" ".join(str(b.get(k) or "") for k in ("label", "math", "amount")).strip()
                                     if isinstance(b, dict) else str(b) for b in case.get("breakdown") or [])[:400],
            "bill": (case.get("bill_dates") or [])[:4],
            "next": "The calculation is complete. Tell the worker the outstanding amount now, in one line, using exactly "
                    "the earned, received and outstanding numbers above (do not add, round or change them), with the "
                    "arithmetic in plain words (say any assumption it names; do not ask about it). If the worker asked "
                    "for a WhatsApp message, a complaint or a saved case, do it now with its tool. Otherwise offer them."}


def _deva(name):
    """A Devanagari name without its English gloss in brackets ("युवा (YUVA): …" → "युवा: …"), for the language lock."""
    import re
    return re.sub(r"\s*\([A-Za-z .'-]+\)", "", name)


def search_law(session, query, want="law", district=""):
    """want="law": up to 3 sections (rag.retrieve). want="contacts": a labour office, India Labourline and an NGO
    (rag.resources, the worker's district first when one was said). Every result carries its source URL."""
    import audit
    import rag
    keep = ("title", "act", "section", "name", "phone", "source_url")
    if want == "contacts":
        res = rag.resources(query, district=(district or "").strip() or None)
        picks = [(kind, (res.get(kind) or [None])[0]) for kind in ("department", "helpline", "ngo")]
        deva = session.get("language") in ("hi", "mr")   # the page shows hi / mr in Devanagari only (lock.py)
        out = [{"kind": kind, **{k: r.get(k) for k in keep if r.get(k)},
                **({"name": _deva(r["name_deva"]), "title": _deva(r["name_deva"])} if deva and r.get("name_deva") else {})}
               for kind, r in picks if r]
        if not any(r["kind"] == "helpline" for r in out):
            out.insert(1, {"kind": "helpline", "name": "India Labourline (toll-free)", "phone": audit.LABOURLINE})
        loop(session)["contacts"] = out[:3]
        deva = session.get("language") in ("hi", "mr")
        return {"ok": True, "contacts": out[:3],
                "next": "Tell the worker these names and phone numbers now, in their language (ask with about='other' "
                        "or done), before any wage question; then you may offer to work out the money owed."
                        + (" Write the names exactly as given, in Devanagari only: no English words or letters, "
                           "not even in brackets." if deva else "")}
    found = rag.retrieve(query, k=3)
    return {"ok": True, "law": [{k: r.get(k) for k in keep if r.get(k)} for r in found]}


def _need_case(session):
    return None if loop(session).get("calculated") else {"ok": False, "error": "call calculate first"}


def send_whatsapp(session):
    import app
    import drafts
    if (err := _need_case(session)):
        return err
    _, h = app.current_seal(session, "llm")
    text = drafts.whatsapp_message(session["case"], session.get("language", "hi"), h,
                                   ref=loop(session).get("reference_id"))
    session["case"]["payment_request"] = text
    url = app.whatsapp_link(text)
    loop(session)["whatsapp_url"] = url
    return {"ok": True, "whatsapp": "ready: the page shows a Send on WhatsApp button with the message",
            "next": "Tell the worker in one short line that the message is ready and to tap the WhatsApp button. "
                    "Do not write the link or the message."}


def draft_complaint(session):
    import database
    import drafts
    import app
    if (err := _need_case(session)):
        return err
    _, h = app.current_seal(session, "llm")
    text = drafts.complaint(session["case"], session.get("language", "hi"), h, saved=bool(database.get_case(session["id"])),
                            ref=loop(session).get("reference_id"))
    session["case"]["escalation_draft"] = loop(session)["complaint"] = text
    return {"ok": True, "complaint": text[:600]}


def save_case(session):
    import app
    if (err := _need_case(session)):
        return err
    if loop(session).get("reference_id"):
        return {"ok": True, "case_id": loop(session)["reference_id"], "hash": session["case_hash"][:16], "already": True}
    ref = app.save_sealed(session, "llm")
    loop(session)["reference_id"] = ref
    return {"ok": True, "case_id": ref, "hash": session["case_hash"][:16]}


def run_tool(session, name, args):
    if name == "save_fact":
        given = args.get("facts") if isinstance(args.get("facts"), dict) else {args.get("key"): args.get("value")}
        results = {k: save_fact(session, k, v) for k, v in given.items() if k is not None and v is not None}
        errors = {k: r["error"] for k, r in results.items() if not r["ok"]}
        return {"ok": bool(results) and not errors, **({"errors": errors} if errors else {}),
                **({} if results else {"error": "no facts given"}), "facts": loop(session)["facts"]}
    if name == "search_law":
        return search_law(session, str(args.get("query") or ""), args.get("want") or "law", str(args.get("district") or ""))
    fn = {"calculate": calculate, "send_whatsapp": send_whatsapp, "draft_complaint": draft_complaint,
          "save_case": save_case}.get(name)
    return fn(session) if fn else {"ok": False, "error": f"unknown tool {name}"}


# ---------- the loop ----------

def loop(session):
    return session.setdefault("loop", {"facts": {}, "messages": [], "said": [], "steps": 0})


def _user_message(session, text):
    lang = session.get("language", "hi")
    words = {"hi": "Hindi, written in Devanagari script (the page shows Hindi in Devanagari)",
             "en-mix": "English only (no Hindi words in Latin letters)",
             "mr": "Marathi, in Devanagari", "gu": "Gujarati, in Gujarati script"}.get(lang, lang)
    L = loop(session)
    calc = (f"CALCULATION: complete, outstanding ₹{session['case']['outstanding']:,}"
            if L.get("calculated") and session.get("case") else "CALCULATION: not done yet")
    made = ", ".join(k for k in ("whatsapp_url", "complaint", "reference_id") if L.get(k)) or "nothing yet"
    miss = [] if L.get("calculated") else _missing(L["facts"])
    need = "none" if L.get("calculated") else (", ".join(miss) or "none: call calculate")
    asked = {_TOPIC.get(a, a) for a in L.get("asked", [])} - {"other", "action"}
    fresh = [m for m in miss if _TOPIC.get(m, m) not in asked]
    nxt = (fresh or miss or ["none"])[0]
    last = (f"YOUR LAST QUESTION: {json.dumps(L['said'][-1], ensure_ascii=False)}. Do not ask it again in any words "
            "this turn: if the worker did not answer it, save what they did say and ask about a different missing "
            "fact, one fact per question.\n") if L["said"] and not L.get("calculated") else ""
    return (f"GOAL: {GOAL}\nFACTS SO FAR: {json.dumps(L['facts'], ensure_ascii=False)}\n{calc}\n"
            f"STILL MISSING FOR calculate: {need}\n"
            f"ALREADY ASKED ABOUT: {', '.join(sorted(asked)) or 'nothing'}\n"
            f"ASK NEXT ABOUT: {_TOPIC.get(nxt, nxt)}{'' if fresh or not miss else ' (asked before and still not answered: first check WORKER below, it may answer it; if not, ask it once more as a short plain follow-up, no apology)'}\n"
            f"MADE SO FAR: {made}\n"
            f"YOUR LAST LINES: {json.dumps(L['said'][-4:], ensure_ascii=False)}\n{last}"
            f"SESSION LANGUAGE: {words}\nTODAY: {date.today().isoformat()}\nWORKER: {text}")


def _post(messages, deadline):
    """The model's next tool call. Providers in order; a 429 (rate limit) is retried twice on the same provider."""
    import agent
    import agent_llm
    for url, key, model in agent_llm.providers():
        if url == agent_llm.ANTHROPIC_URL:
            continue
        for wait in (0, 2, 5):
            left = deadline - time.monotonic()
            if left <= 1:
                break
            time.sleep(min(wait, max(0, left - 2)))
            try:
                resp = httpx.post(url, headers={"Authorization": f"Bearer {key}"}, timeout=min(left, 20),
                                  json={"model": agent.agent_model(url, model), "temperature": 0.2, "max_tokens": 600,
                                        "messages": messages, "tools": TOOLS, "tool_choice": "required",
                                        "parallel_tool_calls": False})
                resp.raise_for_status()
                body = resp.json()
                return body["choices"][0]["message"], body.get("usage") or {}
            except (httpx.HTTPError, KeyError, ValueError) as e:
                status = getattr(getattr(e, "response", None), "status_code", None)
                _post.last_error = f"{type(e).__name__}{f' {status}' if status else ''} @ {url.split('/')[2]}"
                if status != 429:
                    break
    raise RuntimeError(f"no provider ({getattr(_post, 'last_error', 'none configured')})")


def turn(session, text, chat=None):
    """One worker turn. `chat(messages)` -> (assistant message, usage) is the model (a scripted one in tests).
    Returns {agent_text, action, facts, done, ...} for the page."""
    import conversation as c
    L = loop(session)
    deadline = time.monotonic() + TURN_DEADLINE_S        # one deadline for the whole turn, not per model call
    chat = chat or (lambda m: _post(m, deadline))
    if not L["messages"]:
        L["messages"].append({"role": "system", "content": SYSTEM})
        if session.get("last_agent_text"):
            L["messages"].append({"role": "assistant", "content": session["last_agent_text"]})
    c.record_turn(session, text, session["state"], action="loop")
    L["messages"].append({"role": "user", "content": _user_message(session, text)})
    tools_used = []
    for step in range(MAX_STEPS):
        msg, _usage = chat(L["messages"])
        calls = msg.get("tool_calls") or []
        L["messages"].append({"role": "assistant", "content": msg.get("content"), "tool_calls": calls[:1]} if calls
                             else {"role": "assistant", "content": msg.get("content") or ""})
        if not calls:                                    # plain text: treat it as the question to the worker
            return _out(session, msg.get("content") or "", "ask", tools_used)
        call = calls[0]
        name = call["function"]["name"]
        try:
            args = json.loads(call["function"].get("arguments") or "{}")
        except ValueError:
            args = {}
        tools_used.append(name)
        line = str(args.get("question") or args.get("message") or "").strip()
        if name in ENDS_TURN and not line:              # cut off or empty: never show the worker a blank line
            L["messages"].append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(
                {"ok": False, "error": "your line was empty or cut off; say it again in one short sentence, no links"})})
            continue
        if name in ENDS_TURN:
            if name == "ask":
                L.setdefault("asked", []).append(str(args.get("about") or "other"))
            L["messages"].append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps({"ok": True})})
            if name == "done":
                session["state"] = c.DONE
            return _out(session, line, name, tools_used)
        try:
            result = run_tool(session, name, args)
        except Exception as e:  # noqa: BLE001 - a tool's failure goes back to the model, never a crash
            result = {"ok": False, "error": type(e).__name__}
            if name == "calculate":
                L["calculated"] = False
        L["messages"].append({"role": "tool", "tool_call_id": call["id"],
                              "content": json.dumps(result, ensure_ascii=False)[:3000]})
    L["cap_hit"] = L.get("cap_hit", 0) + 1
    return _out(session, "Maaf kijiye, mujhse gadbad ho gayi. Ek baar phir boliye?", "cap", tools_used)


def _out(session, line, action, tools_used):
    import conversation as c
    L = loop(session)
    L["said"].append(line)
    session["last_agent_text"] = line
    if session["turns"]:
        session["turns"][-1]["loop_tools"] = tools_used
    out = {"agent_text": line, "speak_text": line, "action": action, "facts": dict(L["facts"]),
           "done": action == "done", "state": session["state"], "case": session.get("case"),
           "needs_assistance": False, "line_lang": session.get("language", "hi"), "tools": tools_used}
    for k in ("whatsapp_url", "reference_id", "complaint", "contacts"):
        if L.get(k):
            out[k] = L[k]
    if L.get("complaint"):
        out["escalation_draft"] = L["complaint"]
    if session.get("case") and L.get("calculated"):
        out["case_data"] = session["case"]
    if session["node_path"][-1] != session["state"]:
        session["node_path"].append(session["state"])
    return out
