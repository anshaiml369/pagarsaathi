"""PagarSaathi: a Hinglish wage-reconciliation agent, spoken both ways.

The worker taps one button and talks: POST /voice turns the audio into text (providers.py) and runs the same
turn as POST /turn, which takes text from Wispr Flow dictation or typing. Both need no key for the core flow
except /voice, which needs SARVAM_API_KEY. Optional extras, only if keys are set:
- OPENAI_API_KEY or OPENROUTER_API_KEY: an LLM dialogue policy decides each next move (ask, follow up,
  clarify, respond to context) from the frame and transcript (agent_llm.py). It never calculates.
- SARVAM_API_KEY: Sarvam Bulbul, a natural Hindi voice for the agent
"""
import re
import base64
import hashlib
import json
import logging
import os
import threading
import time
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
import secrets
from urllib.parse import quote

from flask import Flask, Response, abort, g, jsonify, redirect, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

import agent
import feedback
import agent_llm
import audit
import case_pdf
import compliance
import lang5
import agentic
import escalate
import ladder
import flow_words
import conversation
import lang5 as _lang5
_lang5.install(conversation)
import cost
import database
import drafts
import language
import i18n
import lock
import languages
import providers
import rag
import reminders
import sarvam_tts
import textsep

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VERSION = "v3.0"                                     # the tag of this build; docs/CHANGELOG.md says what is in it
WHATS_NEW = "https://github.com/anshaiml369/pagarsaathi/blob/main/docs/CHANGELOG.md"
TTS_DIR = os.path.join(BASE_DIR, "static", "tts")      # generated, git-ignored
DEMO_DIR = os.path.join(BASE_DIR, "static", "demo")    # pre-recorded agent lines (free fallback voice)
PLACEHOLDER_KEYS = {"", "your_key_here"}
SESSION_TTL_S = 2 * 60 * 60
FOLLOWUP_AFTER_H = float(os.getenv("FOLLOWUP_AFTER_H", "24"))   # a sent case older than this gets a follow-up
RATE_LIMIT, RATE_WINDOW_S = 120, 10 * 60   # turns per visitor per 10 minutes

app = Flask(__name__)
app.logger.setLevel(logging.INFO)   # per-turn timing lines show in Railway logs
MAX_JSON, MAX_AUDIO = 64 * 1024, 4 * 1024 * 1024        # every route takes 64 KB; only /voice takes audio
app.config["MAX_CONTENT_LENGTH"] = MAX_AUDIO
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)  # real client IP behind Railway's proxy
database.init_db()
os.makedirs(TTS_DIR, exist_ok=True)
rag.warm()                                           # the law index, built or loaded in the background

# Conversations in progress live in memory (one gunicorn worker); finished cases go to SQLite.
SESSIONS, SESSIONS_LOCK = {}, threading.Lock()
RATE_HITS, RATE_LOCK = {}, threading.Lock()


# ---------- the owner token: which browser saved a case (so /cases shows only this browser's) ----------

OWNER_COOKIE = "ps_owner"


@app.before_request
def _small_bodies():
    if request.path != "/voice":
        request.max_content_length = MAX_JSON
        if (request.content_length or 0) > MAX_JSON:
            abort(413)


@app.before_request
def _owner():
    token = request.cookies.get(OWNER_COOKIE, "")
    g.new_owner = not (len(token) == 32 and all(ch in "0123456789abcdef" for ch in token))
    g.owner = secrets.token_hex(16) if g.new_owner else token


@app.after_request
def _set_owner(resp):
    if getattr(g, "new_owner", False):
        resp.set_cookie(OWNER_COOKIE, g.owner, max_age=365 * 24 * 3600, httponly=True, samesite="Lax",
                        secure=request.is_secure)
    return resp


def env_key(name):
    value = (os.getenv(name) or "").strip()
    return None if value in PLACEHOLDER_KEYS else value


# ---------- optional: Sarvam voice (natural Hindi); the browser voice is the free fallback ----------

def is_eval_request():
    """True when the request carries the evaluation header with the right token (EVAL_TOKEN, a server variable;
    unset means no request is ever treated as an evaluation)."""
    import hmac
    token = os.getenv("EVAL_TOKEN") or ""
    sent = request.headers.get("X-PagarSaathi-Eval", "") if request else ""
    return bool(token) and hmac.compare_digest(sent, token)


def agent_audio(agent_text, speak_text, scripted, lang="hi", session=None):
    """(url, source) for the agent's voice. source: "recorded" (static/demo clip), "sarvam"
    (live Bulbul, the speaker for `lang`), or None, which means the browser speaks the line itself."""
    name = sarvam_tts.audio_name(agent_text, lang)
    if os.path.exists(os.path.join(DEMO_DIR, name)):       # pre-recorded, free
        return f"/static/demo/{name}", "recorded"
    if scripted or not env_key("SARVAM_API_KEY"):
        return None, None
    started = time.time()
    cached = os.path.exists(os.path.join(TTS_DIR, sarvam_tts.audio_name(speak_text, lang)))
    name = providers.tts_for(lang).synthesize(speak_text, env_key("SARVAM_API_KEY"), TTS_DIR, app.logger, lang)
    if name and not cached and session is not None:
        cost.add_tts(session, len(speak_text))        # Sarvam bills the characters of a new clip only
    app.logger.info("tts sarvam %s in %.2fs", "ok" if name else "FAILED", time.time() - started)
    return (f"/static/tts/{name}", "sarvam") if name else (None, None)


def rules_only():
    """RULES_ONLY (on unless set to 0): every /turn runs on the built-in rules. No agent.py, no agent_loop.py, no LLM
    policy, no agentic frame read. The model paths stay in the code for RULES_ONLY=0."""
    return os.getenv("RULES_ONLY", "1").strip().lower() not in ("0", "off", "false", "no")


def turn_path():
    import agent_loop
    if rules_only():
        return "rules"
    return "loop" if agent_loop.enabled() else "agent" if agent_llm.enabled() else "rules"


def agent_enabled():
    """The tool-using agent runs whenever an LLM key is set (PAGARSAATHI_AGENT=off turns it off)."""
    return agent_llm.enabled() and os.getenv("PAGARSAATHI_AGENT", "on").lower() != "off"


def voice_plan(reply, audio_url, audio_source, session):
    """Every turn ends in speech or in a logged voice_off with its reason, never silently.
    The browser speaks when there is no clip (its own voice), so the server names that plan."""
    if not (reply.get("speak_text") or "").strip():
        reply["speak_text"] = reply.get("agent_text") or ""
    if not reply["speak_text"].strip():
        plan, reason = "none", "empty line"
    elif audio_url:
        plan, reason = audio_source, None
    else:
        plan = "browser"
        reason = None
        if env_key("SARVAM_API_KEY") and not reply.get("_scripted"):
            reason = "sarvam unavailable for this line; browser voice instead"
    if plan == "none" and session.get("turns"):
        session["turns"][-1]["voice_off"] = reason
    if plan == "none":
        app.logger.warning("voice_off session=%s reason=%s", session["id"][:8], reason)
        feedback.record("voice_off", reason=reason, state=reply.get("state"))
    return {"plan": plan, "note": reason}


def rate_limited():
    now, ip = time.time(), request.remote_addr or "?"
    with RATE_LOCK:
        if len(RATE_HITS) > 5000:
            RATE_HITS.clear()
        hits = [t for t in RATE_HITS.get(ip, []) if now - t < RATE_WINDOW_S]
        limited = len(hits) >= RATE_LIMIT
        if not limited:
            hits.append(now)
        RATE_HITS[ip] = hits
        return limited


def get_session(session_id):
    now = time.time()
    with SESSIONS_LOCK:
        for sid in [s for s, v in SESSIONS.items() if now - v["touched"] > SESSION_TTL_S]:
            del SESSIONS[sid]
        session = SESSIONS.get(session_id or "")
        if session:
            session["touched"] = now
        return session


def _case_view(row):
    """The audit fields of a saved case, for the card and /state."""
    if not row:
        return {}
    return {"case_hash": row.get("case_hash"), "case_hash_short": (row.get("case_hash") or "")[:12] or None,
            "hash_verified": bool(row.get("case_json") and audit.verify(row["case_json"], row["case_hash"])),
            "sent_at": row.get("sent_at"), "followup_log": row.get("followup_log", []),
            "commitment_date": row.get("commitment_date"), "escalation_draft": row.get("escalation_draft"),
            "escalation_stage": int(row.get("escalation_stage") or 0), "escalation_log": _log(row)}


def _log(row):
    try:
        return json.loads((row or {}).get("escalation_log") or "[]")
    except ValueError:
        return []


def current_seal(session, source):
    """(canonical JSON, sha256) of the confirmed case. Computed when the worker confirms the numbers (and
    again after an edit), then reused: the WhatsApp message, the complaint draft and the saved row all
    carry the same hash, saved or not."""
    if not session.get("seal"):
        session["seal"] = audit.seal(session, source)
    return session["seal"]


_RATE_UNIT = {"daily_rate": "day", "weekly_rate": "week", "monthly_rate": "month"}


def wage_basis(session):
    """How the worker stated the wage, for the saved row: {wage_unit, wage_amount, dispute_scope,
    dispute_month}. Read from what was already derived (the monthly plan, the agent's ledger or the
    rules' observations); nothing is recomputed here."""
    case = session.get("case") or {}
    plan = session.get("wage_plan")
    if plan:                     # a monthly wage for whole months, or a weekly wage for whole weeks
        return {"wage_unit": plan["unit"], "wage_amount": plan["amount"], "dispute_scope": plan["unit"],
                "dispute_month": plan.get("month")}
    unit, amount, month = "day", case.get("rate"), None
    live = [e for e in session.get("ledger") or [] if e.get("status") in ("active", "confirmed")]
    rate = next((e for e in reversed(live) if e.get("kind") in _RATE_UNIT), None)
    if rate:
        unit, amount = _RATE_UNIT[rate["kind"]], rate["value"]
    else:
        obs = next((o for o in reversed(session.get("observations") or [])
                    if o.get("type") == "rate" and o.get("per", "day") in ("day", "week", "month")), None)
        if obs and not obs.get("range"):
            unit, amount = obs.get("per", "day"), obs["value"]
    named = next((e["value"] for e in reversed(live) if e.get("kind") == "dispute_month"), None) or next(
        (o["month"] for o in reversed(session.get("observations") or []) if o.get("type") == "month_name"), None)
    month = named
    try:
        amount = round(float(amount))
    except (TypeError, ValueError):
        unit, amount = "day", case.get("rate")
    days = case.get("days") or 0
    # a weekly wage over one week is a week dispute; anything else (a part of a month, several weeks
    # counted in days) is counted in days, and the page then shows the daily figure it used
    scope = "week" if unit == "week" and 0 < days <= 7 else "day"
    return {"wage_unit": unit, "wage_amount": amount, "dispute_scope": scope, "dispute_month": month}


def save_sealed(session, source):
    """Save the case. The first save seals it: canonical JSON + sha256, never overwritten."""
    case_json = case_hash = None
    session["case"].update(wage_basis(session))
    if session.pop("edited", False) and session.get("case_hash"):
        # the worker edited the numbers on the result card: seal the edited case again; its
        # transcript logs each edit with the hash it replaces
        case_json, case_hash = current_seal(session, source)
        session["case_hash"] = case_hash
        database.revise_case(session["id"], session["case"], case_json, case_hash)
    if not session.get("case_hash"):
        case_json, case_hash = current_seal(session, source)   # the hash the message and draft carry
        session["case_hash"] = case_hash
    if session.get("choice") == "escalate" and not session["case"].get("escalation_draft"):
        session["case"]["escalation_draft"] = drafts.complaint(session["case"], session.get("language", "hi"),
                                                              session["case_hash"], saved=True)
    session["case_id"] = database.save_case(session["id"], session["case"], case_json, case_hash,
                                            session.get("language", "hi"))
    session["reference_id"] = database.claim_case(session["id"], session.get("owner") or g.owner)
    database.set_dates(session["id"], session.get("reminder_date"), session.get("promise_date"))
    database.delete_draft(session["id"])
    return session["reference_id"]


def keep_draft(session):
    """A conversation that stops before the read-back is confirmed leaves a draft: the numbers so far, not sealed, for a
    week. It goes away when the case is calculated or deleted."""
    if session.get("case") or session.get("deleted") or session["state"] == conversation.FOLLOWUP:
        if session.get("_draft"):
            database.delete_draft(session["id"])
            session["_draft"] = None
        return
    known = {**session["facts"], **{k: v for k, v in (session.get("extras") or {}).items() if v},
             **({"note": session["note"]} if session.get("note") else {})}
    if known and known != session.get("_draft"):
        database.save_draft(session["id"], session.get("owner"), session.get("language", "hi"), known)
        session["_draft"] = known


def calendar_link(session, reply):
    """The .ics link once there is a case to remind about: a promised date, or "mujhe yaad dilana"."""
    if reply.get("commitment_date") and session.get("followup_of"):
        return {"date": reply["commitment_date"], "url": f"/reminder/{session['followup_of']}.ics"}
    day = session.get("reminder_date")
    if not day or not session.get("case"):
        return None
    if session.get("case_id"):
        database.set_dates(session["id"], day, session.get("promise_date"))
    return {"date": day, "url": f"/reminder/{session['id']}.ics"}


def cite(session, reply, confirmed):
    """The turn's citations, after checking the finished line: a sentence that names a section or an act which was not
    retrieved is taken out, whoever wrote it. If nothing is left, the checked India Labourline answer is said instead."""
    found = session.pop("citations", None)
    (shown, spoken), citations, removed = rag.ground(found, reply["agent_text"], reply["speak_text"])
    if removed:
        app.logger.warning("citation rejected: %s sentence(s) named law that was not retrieved", len(removed))
        feedback.record("citation_rejected", reason="named law that was not retrieved", state=reply.get("state"))
        session["citations_rejected"] = session.get("citations_rejected", 0) + 1
        import worker_help
        plain = worker_help.plain_answer(session.get("language", "hi"), "other")
        if reply["agent_text"] == reply["speak_text"]:       # Devanagari is shown: never bring back Roman letters
            plain = (plain[1], plain[1])
        reply["agent_text"], reply["speak_text"] = shown or plain[0], spoken or plain[1]
        session["last_agent_text"] = reply["agent_text"]
    session.setdefault("cited_so_far", []).extend(c for c in citations if c["cited"])
    owed = (session.get("case") or {}).get("outstanding") if confirmed and session.get("intent") == "wage_dispute" else 0
    if owed and not any(c["cited"] for c in citations):
        law = rag.owed()
        citations = ([law] if law else []) + [c for c in citations if not law or c["section"] != law["section"]][:2]
    return citations


def lock_readback(session, reply, lang):
    """Python's read-back in the session language, when the reply is a read-back and all four numbers are known and the
    line itself keeps the lock; else None (the template line is used)."""
    facts = session.get("facts") or {}
    if reply.get("state") != conversation.CONFIRM or any(facts.get(k) is None for k in conversation.EDIT_FIELDS):
        return None
    line = conversation.readback(facts, lang, extras=session.get("extras"), plan=conversation.current_plan(session))
    text = line[1] if lang == "hi" else line[0]          # Hindi is held in Devanagari
    return None if lock.violates(text, lang) else text


def respond(session, reply, scripted, heard=None, text_source="rules"):
    """text_source: "llm" when the LLM read the message and wrote the reply, "rules" for the
    built-in state machine. Shown in the UI as a provenance badge."""
    policy_source = "llm" if text_source in ("llm", "agent", "agentic", "loop") else "fallback"
    if text_source != "loop":          # the loop has no repeat guard and no added contacts: what it says is its own
        reply = conversation.guard_repeat(session, reply, text_source)   # one repeat guard for every path
        reply = offer_contacts(session, reply, heard)
    spoke = getattr(g, "voice_in", None)           # {"sha256", "bytes"} when this turn came in as audio
    if spoke and session["turns"] and session["turns"][-1].get("worker") == heard:
        session["turns"][-1]["audio_sha256"] = spoke["sha256"]      # before the seal, so the sealed record has it
    source = getattr(g, "input_source", None) or ("microphone" if spoke else None)
    if source and heard and session["turns"] and session["turns"][-1].get("worker") == heard:
        session["turns"][-1]["input_source"] = source              # Wispr Flow board or microphone; sealed with the case
        global LAST_INPUT_SOURCE
        LAST_INPUT_SOURCE = source
    if spoke and reply.get("edit_open"):           # "no" at the read-back: nothing to type into, so ask by voice
        reply["edit_open"] = False
        shown, spoken = VOICE_FIX.get(session.get("language", "hi"), VOICE_FIX["hi"])
        reply["agent_text"], reply["speak_text"] = shown, spoken
        session["last_agent_text"] = shown
    confirmed = reply.pop("confirmed", False)      # a calculation: the read-back yes, or an edit
    if confirmed and session.get("ledger"):
        agent.confirm_all(session)                 # the worker said yes to the read-back
    if confirmed and session["case"]:
        session["seal"] = None                     # a new or edited calculation: seal it again
        session["case_citations"] = rag.for_case(session)
        current_seal(session, policy_source)
        if reply.get("message_draft"):
            reply["message_draft"] = drafts.whatsapp_message(session["case"], session.get("language", "hi"),
                                                             session["seal"][1])
    resave = confirmed and session.get("case_id") and database.get_case(session["id"])   # edited after saving
    if (reply.pop("save", False) or resave) and session["case"]:
        save_sealed(session, policy_source)
    if reply.get("delete"):
        target = session["id"] if database.get_case(session["id"]) else session.get("followup_of")
        gone = bool(target and database.delete_case(target))
        session["deleted"] = database.delete_draft(session["id"]) or gone
        session["case_hash"] = session["case_id"] = None
        session.update(facts={}, extras={}, reminder_date=None, promise_date=None)
    if reply.get("followup") and session.get("followup_of"):
        database.add_followup(session["followup_of"], reply["followup"], reply.get("commitment_date"))
        database.set_dates(session["followup_of"], reply.get("commitment_date"))
        if reply.get("followup_draft"):            # still unpaid after the follow-up: the draft is kept on the case
            database.set_escalation(session["followup_of"], reply["followup_draft"])
    lang = reply.get("line_lang") or "hi"
    held = session.get("language", "hi")
    if session.get("language_locked") and held in ("en-mix", "mr", "gu") + lang5.CODES:
        # BUG 3: a chosen language is shown AND spoken in that language, by that language's voice
        lang = held
        reply["speak_text"] = reply["agent_text"]
    if lang == "hi" and session.get("language") == "hi" and session.get("hi_script") == "deva":
        reply["agent_text"] = reply["speak_text"]            # Hindi is held in Devanagari: show the Devanagari line
        session["last_agent_text"] = reply["agent_text"]
    if session.pop("_language_ack", None):          # "speak in English": say it is done, in the new language
        ack = LANGUAGE_ACK.get(session.get("language", "hi"), LANGUAGE_ACK["hi"])
        reply["agent_text"], reply["speak_text"] = ack + " " + reply["agent_text"], ack + " " + reply["speak_text"]
    held = session.get("language", "hi")
    if session.get("language_locked") and held in lock.TEMPLATE and lock.violates(reply["agent_text"], held):
        # the model broke the lock even after its one re-prompt: a pre-written line, never a mixed one. At the read-back
        # that line is Python's own read-back of the four numbers (live rehearsal, 7 December: the agent's read-back
        # became "please say that once more" and the worker never heard his numbers)
        session["lock_fallbacks"] = session.get("lock_fallbacks", 0) + 1
        line = lock_readback(session, reply, held)
        app.logger.warning("language lock: %s reply replaced with %s", text_source, "Python's read-back" if line else "the template line")
        reply["agent_text"] = reply["speak_text"] = line or lock.template_line(held)
        if line:
            reply["lock_readback"] = True
    never_verbatim(session, reply)
    citations = cite(session, reply, confirmed)
    # evaluation runs carry X-PagarSaathi-Eval: <EVAL_TOKEN>: no voice, so a regression run spends no Sarvam credits
    audio_url, audio_source = agent_audio(reply["agent_text"], reply["speak_text"], scripted or is_eval_request(), lang,
                                          session)
    keep_draft(session)
    notice = session.pop("_mismatch_notice", None)  # shown once, in the worker's language (not spoken)
    voice = voice_plan(reply, audio_url, audio_source, session)
    row = database.get_case(session["id"]) if session.get("case_id") else None
    prior = database.get_case(session["followup_of"]) if session.get("followup_of") else None
    return jsonify({
        "session_id": session["id"],
        "agent_text": textsep.sep(reply["agent_text"]),   # on screen: "₹8,000 ।", never "₹8,000।" (speak_text unchanged)
        "speak_text": reply["speak_text"],
        "language_notice": notice,
        "language_chosen": bool(session.get("language_locked")),
        "message_draft": reply.get("message_draft"),       # the editable WhatsApp text on the checklist
        "actions_checked": reply.get("actions_checked"),   # what the worker asked for by voice
        "reference_id": session.get("reference_id"),
        "agent_audio_url": audio_url,
        "audio_source": audio_source,
        "voice": voice,                            # {"plan": sarvam|recorded|browser|none, "note": why}
        "turn_no": len(session.get("turns", [])),  # the browser speaks each new turn, even a repeated line
        "agent_tools": reply.get("agent_tools") or [],
        "options": reply.get("options"),
        "advance_draft": reply.get("advance_draft"),
        "advance_draft_title": reply.get("advance_draft_title"),   # the WhatsApp request to the manager (emergency.draft)           # the two-strike menu's three buttons (escalate.py)
        "agent_failure": session.get("agent_failure"),   # why the agent handed this turn on, if it did
        "decision": reply.get("decision"),
        "voice_lang": lang,
        "language": session.get("language", "hi"),
        "language_beta": session.get("language", "hi") in language.BETA,
        "text_source": text_source,
        "input_source": None if heard is None else (getattr(g, "input_source", None) or
                                                    ("scripted" if scripted else "voice" if spoke else "typed")),
        "input_sources": audit.input_counts(session),   # this conversation so far: {"wispr_flow": N, "microphone": M}
        "state": reply["state"],
        "done": reply["done"],
        "case_data": reply["case"],
        "case_id": session["case_id"],
        "heard": heard,
        "parsed": reply.get("parsed"),
        "reasked": reply.get("reasked", False),
        "needs_assistance": reply.get("needs_assistance", False),
        "facts": conversation.shown_facts(session),
        "cost_estimate": cost.estimate(session),    # ₹ per conversation so far (LLM tokens + new Sarvam clips)
        "followup_draft": reply.get("followup_draft"),   # Fix 8: the escalation draft after "he refused"
        # a monthly or full-week wage: the page labels the days and rate chips as months / monthly wage
        "wage_plan": {k: v for k, v in (conversation.current_plan(session) or {}).items()
                      if k in ("unit", "count", "amount", "month")} or None,
        "extras": dict(session.get("extras") or {}),
        "context_notes": list(session.get("context_notes", [])),
        "calendar": calendar_link(session, reply),  # {"date", "url"} when a payment date or a reminder is known
        "ladder": reply.get("ladder"),             # Part 4: the Stage Two / Three pack when the worker asked for it
        "citations": citations,                    # sections of law found for this message; "cited": the reply names it
        "policy_source": policy_source,
        "action": reply.get("action"),
        "edit_open": bool(reply.get("edit_open")),  # a "no" at the read-back: show the edit panel
        "edits": reply.get("edits") or [],
        "llm_error": session.get("llm_error"),     # why a turn fell back, e.g. "HTTPStatusError 429 @ api.openai.com"
        "node_path": list(session.get("node_path", [])),
        "choice": reply.get("choice"),
        "conflict": reply.get("conflict"),
        "derivation": reply.get("derivation"),     # {slot, formula, assumption} when a derived number is proposed
        "clarify": reply.get("clarify") or ("conflict" if reply.get("conflict") else None),
        "qtype": reply.get("qtype"),
        "deleted": bool(reply.get("delete") and session.get("deleted")),
        **_case_view(row),
        "prior_case": ({"session_id": prior["session_id"], "outstanding": prior["outstanding"], **_case_view(prior)}
                       if prior else None),
        # the tool loop (AGENT_LOOP=1): its own facts dict, the tools it used this turn, and what they made
        **({"facts": reply["facts"], "loop": {k: reply.get(k) for k in ("tools", "whatsapp_url", "contacts", "complaint")},
            "whatsapp_url": reply.get("whatsapp_url"), "escalation_draft": reply.get("escalation_draft"),
            "reference_id": reply.get("reference_id") or session.get("reference_id")}
           if text_source == "loop" else {}),
    })


# "no" at the read-back, in the voice flow: the worker says the right number (the confirm step reads it back again)
VOICE_FIX = {"hi": ("Koi baat nahi. Kaunsa number galat hai? Sahi number boliye.",
                    "कोई बात नहीं। कौन सा नंबर ग़लत है? सही नंबर बोलिए।"),
             "en-mix": ("No problem. Which number is wrong? Please say the right one.",) * 2,
             "mr": ("काही हरकत नाही. कोणता आकडा चुकीचा आहे? बरोबर आकडा सांगा.",) * 2,
             "gu": ("કોઈ વાંધો નહીં. કયો આંકડો ખોટો છે? સાચો આંકડો કહો.",) * 2}

# Hinglish errors, never a raw traceback or an English error page.
ERRORS = {404: "Yeh page nahi mila.", 405: "Yeh tareeka yahan nahi chalta.",
          413: "Jawab bahut lamba hai. Chhota karke boliye.", 500: "Kuch gadbad ho gayi. Phir se koshish kijiye."}


@app.errorhandler(404)
@app.errorhandler(405)
@app.errorhandler(413)
@app.errorhandler(500)
def error_page(e):
    code = getattr(e, "code", 500) or 500
    message = ERRORS.get(code, ERRORS[500])
    if request.path.startswith(("/turn", "/voice", "/health", "/state", "/mark-sent", "/escalate", "/language", "/actions")) or request.is_json:
        return jsonify({"error": message}), code
    html = (f'<!doctype html><html lang="hi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>PagarSaathi</title><body style="font:18px system-ui;background:#1e1b4b;color:#f1f5f9;display:grid;place-items:center;'
            f'min-height:100vh;margin:0;text-align:center;padding:16px"><div><p style="font-size:24px;font-weight:700">{message}</p>'
            f'<p><a style="color:#a5b4fc" href="/">PagarSaathi par wapas jaiye</a></p></div></body></html>')
    return html, code


OFFERED = languages.offered()                        # [(code, label)] from language_status.json
OFFERED_CODES = {code for code, _ in OFFERED}
# Gate parts (a) and (b) passed but no live conversation yet: reachable only with an explicit
# "language" on POST /turn, so the live end-to-end run (part c) can be done. Never in the picker,
# never chosen by first-message detection.
E2E_CODES = OFFERED_CODES | languages.awaiting_e2e()


# The first screen's buttons: these first, in this order, then any language that passes the gate later.
COUNT = {"hi": "{n} भाषाएँ", "en-mix": "{n} languages", "mr": "{n} भाषा", "gu": "{n} ભાષાઓ"}


def count_line(n):
    """ "9 भाषाएँ · 9 languages · …": the count under the picker, once in each offered language."""
    codes = [c for c, _ in CHOOSER if c in OFFERED_CODES]
    return " · ".join((COUNT.get(c) or lang5.T[c]["count"]).format(n=n) for c in codes)


CHOOSER = (("hi", "हिन्दी"), ("en-mix", "English"), ("mr", "मराठी"), ("gu", "ગુજરાતી"), ("bn", "বাংলা"), ("kn", "ಕನ್ನಡ"),
           ("pa", "ਪੰਜਾਬੀ"), ("ta", "தமிழ்"), ("te", "తెలుగు"))


app.jinja_env.filters["sep"] = textsep.sep      # "₹8,000 ।" in saved transcripts too


@app.route("/")
def index():
    chooser = [(code, label) for code, label in CHOOSER if code in OFFERED_CODES] \
        + [(code, label) for code, label in OFFERED if code not in dict(CHOOSER)]
    return render_template("index.html", languages=OFFERED, version=VERSION, whats_new=WHATS_NEW, chooser=chooser,
                           count_line=count_line(len(chooser)),
                           ui_more={c: lang5.T[c]["ui"] for c in lang5.CODES if c in OFFERED_CODES},
                           flow_ui=flow_words.all_words())


@app.route("/voice-check/<code>")
def voice_check(code):
    """One fixed sentence per language (languages.LANGS[code]["check"]), spoken by that language's
    documented Bulbul speaker. The text is never taken from the request, and the mp3 is cached,
    so asking again costs nothing. verify_languages.py reads this to write language_status.json."""
    lang = languages.LANGS.get(code)
    if lang is None:
        return jsonify({"code": code, "pass": False, "error": "unknown language"}), 404
    if not lang["tts_speaker"]:
        return jsonify({"code": code, "pass": False, "reason": "no_sarvam_tts_speaker"})
    if rate_limited():
        return jsonify({"code": code, "pass": False, "error": "rate limited"}), 429
    if not env_key("SARVAM_API_KEY"):
        return jsonify({"code": code, "pass": False, "error": "key not set"})
    name, error = sarvam_tts.audio_name(lang["check"], code), None
    path = os.path.join(TTS_DIR, name)
    if not os.path.exists(path):                     # cached after the first success
        try:
            audio = sarvam_tts._request(lang["check"], env_key("SARVAM_API_KEY"), code)
            with open(path, "wb") as f:
                f.write(audio)
        except Exception as e:                       # report Sarvam's status, never the key
            resp = getattr(e, "response", None)
            status = getattr(resp, "status_code", None)
            reason = (resp.text or "")[:200] if resp is not None else ""   # Sarvam's message, no key
            error = f"sarvam HTTP {status}: {reason}" if status else f"tts failed ({type(e).__name__})"
    size = os.path.getsize(path) if os.path.exists(path) else 0
    return jsonify({"code": code, "pass": size > 2000 and not error, "bytes": size,
                    "speaker": lang["tts_speaker"], "language_code": lang["stt"], "error": error})


@app.route("/health")
def health():
    import router
    llm, voice = agent_llm.enabled(), bool(env_key("SARVAM_API_KEY"))
    return jsonify({"status": "ok",
                    "key_set": llm or voice,
                    "llm": llm,
                    "llm_provider": agent_llm.provider_name(),
                    # the deployed commit (Railway sets RAILWAY_GIT_COMMIT_SHA), so a check can compare it with main
                    "commit": (os.getenv("RAILWAY_GIT_COMMIT_SHA") or "")[:7] or None,
                    "version": VERSION,
                    "voice": voice,
                    # the old field, kept for old checks: /turn takes text and needs no speech-to-text.
                    # Whether the in-app microphone works is "stt_providers".
                    "stt": False,
                    **providers.summary(has_key=voice),
                    "mode": "live" if (llm or voice) else "keyless",
                    "languages": [code for code, _ in OFFERED],
                    "last_input_source": LAST_INPUT_SOURCE,     # the latest worker turn: wispr_flow or microphone
                    # router.py: law questions and off-topic first lines answered from fixed text, no LLM
                    "router": "on", "turn_path": turn_path(), "agentic": "on" if agentic.enabled() and not rules_only() else "off", "legal_qa_entries": router.entries(), "offtopic_rules": len(router.RULES),
                    "missing": [k for k, ok in (("OPENAI_API_KEY or OPENROUTER_API_KEY", llm),
                                                ("SARVAM_API_KEY", voice)) if not ok]})


HELP_TOP = {"hi": "ये लोग आपकी मदद कर सकते हैं।", "en-mix": "These people can help you.",
            "mr": "हे लोक तुमची मदत करू शकतात.", "gu": "આ લોકો તમારી મદદ કરી શકે છે."}
HELP_WORDS = {"hi": ("यूनियन / कानूनी मदद", "कॉल करें", "स्रोत", "नंबर जाँचा नहीं गया — वेबसाइट देखिए", "← वापस"),
              "en-mix": ("Union / legal aid", "Call", "Source", "number not checked — see the website", "← Back"),
              "mr": ("युनियन / कायदेशीर मदत", "कॉल करा", "स्रोत", "नंबर तपासलेला नाही — वेबसाइट पाहा", "← मागे"),
              "gu": ("યુનિયન / કાનૂની મદદ", "કૉલ કરો", "સ્રોત", "નંબર ચકાસાયો નથી — વેબસાઇટ જુઓ", "← પાછા")}


@app.route("/how")
def how_page():
    """One page for a mentor: the six steps from voice to a sealed case, what is deterministic, what is not built yet."""
    return render_template("how.html", sections=_law_sections())


def _law_sections():
    import json as _j
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "legal_corpus.json"), encoding="utf-8") as f:
        return len(_j.load(f))


@app.route("/help")
def help_page():
    """Union / kanooni madad: the helpline, legal aid and the worker organisations from resources_corpus.json, the same
    entries Stage Two uses (rag.resources, ladder._contact), each with a tel: link when its number was checked."""
    lang = request.args.get("lang") or "hi"
    key = lang if lang in HELP_TOP else "hi"
    found = rag.resources("union legal aid unpaid wages", request.args.get("district") or None)
    people = [ladder._contact(r, lang) for kind in ("helpline", "legal_aid", "ngo", "department") for r in found[kind]]
    return render_template("help.html", lang=lang, top=HELP_TOP[key], w=HELP_WORDS[key], people=people)


@app.route("/case/delete", methods=["POST"])
def delete_case_route():
    """{session_id} -> the saved case row is hard-deleted (and any unsaved draft), after the page's confirm dialog."""
    data = _json()
    session = get_session(data.get("session_id"))
    lang = (session or {}).get("language") or "hi"
    if session is None or (session.get("owner") and session["owner"] != g.owner):
        return jsonify({"error": i18n.action_error("not_found", lang)}), 404
    target = session["id"] if database.get_case(session["id"]) else session.get("followup_of")
    gone = bool(target and database.delete_case(target))
    draft = database.delete_draft(session["id"])
    session.update(case=None, case_hash=None, case_id=None, seal=None, facts={}, extras={}, reminder_date=None,
                   promise_date=None, deleted=gone or draft, state=conversation.DONE)
    line = i18n.localise(session, conversation.DELETED)[0]
    if isinstance(line, (tuple, list)):          # (Roman, Devanagari): the page shows the script, as every reply does
        line = line[1]
    return jsonify({"deleted": gone or draft, "line": line})


_STATUS_VOICE = {}        # lang -> (time, {kind: {"text", "url"}}); a failed Sarvam call is retried after 10 minutes


@app.route("/status-voice")
def status_voice():
    """The status lines under the question ("Ek minute, main dekh raha hoon." …) in the session language, each with
    a clip when one exists: recorded (static/demo), or Sarvam once and cached. No clip: the page speaks the line with
    the browser's own voice. The words on screen are the words spoken."""
    import status_lines
    lang = request.args.get("lang") or "hi"
    lang = lang if lang in status_lines.LINES else "hi"
    at, kept = _STATUS_VOICE.get(lang, (0, None))
    if kept is None or (time.time() - at > 600 and not all(v["url"] for v in kept.values())):
        kept = {}
        for kind, text in status_lines.lines(lang).items():
            url, source = agent_audio(text, text, False, lang)
            kept[kind] = {"text": text, "url": url, "source": source}
        _STATUS_VOICE[lang] = (time.time(), kept)
    return jsonify({"lang": lang, "voice_lang": lang, "lines": kept})


@app.route("/turn", methods=["POST"])
def turn():
    """{session_id, text} -> {agent_text, state, done, case_data}. `text` is what the worker
    dictated with Wispr Flow. No session_id starts a new conversation (the agent speaks first)."""
    data = request.get_json(silent=True) or request.form
    if data.get("mode", "") != "scripted" and rate_limited():
        return jsonify({"error": TOO_MANY}), 429
    return run_turn(data)


INPUT_SOURCES = ("wispr_flow", "microphone")   # the Wispr Flow board on the page, or the microphone button
LAST_INPUT_SOURCE = None                        # the latest turn's path, for /health
TOO_MANY = "Bahut zyada koshish ho gayi. Thodi der baad phir try kijiye."
# why a spoken answer could not be read, in the session language: "off" sends the page to its typing link
VOICE_ERRORS = {
    "off": {"hi": "अभी यहाँ आवाज़ से जवाब नहीं लिया जा रहा।", "en-mix": "Voice answers are not working here right now.",
            "mr": "आत्ता इथे आवाजाने उत्तर घेता येत नाही.", "gu": "હમણાં અહીં અવાજથી જવાબ લઈ શકાતો નથી."},
    "again": {"hi": "आवाज़ नहीं पहुँची। फिर से बोलिए।", "en-mix": "Your voice did not reach me. Please say it again.",
              "mr": "आवाज पोहोचला नाही. पुन्हा बोला.", "gu": "અવાજ પહોંચ્યો નહીં. ફરી બોલો."},
}


@app.route("/voice", methods=["POST"])
def voice_turn():
    """multipart {audio, session_id, language?} -> the /turn reply plus {transcript, agent_audio_b64, case}.
    The audio goes to the language's STT provider and is not kept: only its sha256 is, with the turn."""
    if rate_limited():
        return jsonify({"error": TOO_MANY}), 429
    session = get_session(request.form.get("session_id"))
    lang = (session or {}).get("language") or request.form.get("language") or "hi"

    def fail(kind, code):
        words = VOICE_ERRORS["off" if kind == "off" else "again"]
        return jsonify({"error": words.get(lang, words["hi"]), "voice_error": kind}), code

    upload = request.files.get("audio")
    audio = upload.read() if upload else b""
    if len(audio) < 200:                              # an empty recording: nothing to send anywhere
        return fail("empty", 400)
    stt, code = providers.stt_for(lang)
    if stt is None or not env_key("SARVAM_API_KEY"):
        return fail("off", 503)
    started = time.time()
    try:
        transcript = stt.transcribe(audio, upload.mimetype, code)
    except providers.STTError as e:
        app.logger.warning("stt %s FAILED (%s: %s)", stt.name, e.kind, e)
        return fail(e.kind, 503)
    if code == "en-IN":
        transcript = providers.digits(transcript)
    app.logger.info("stt %s %s bytes in %.2fs", stt.name, len(audio), time.time() - started)
    if session is None:                               # no greeting heard yet (or the server restarted): start one
        opened = run_turn({"language": lang, "mode": request.form.get("mode", "")}).get_json()
        session = get_session(opened["session_id"])
    g.voice_in = {"sha256": hashlib.sha256(audio).hexdigest(), "bytes": len(audio)}
    if request.form.get("input_source") in INPUT_SOURCES:
        g.input_source = request.form["input_source"]
    cost.add_stt(session, request.form.get("seconds"))
    session.setdefault("audio_log", []).append({"at": database.now_iso(), **g.voice_in, "transcript": transcript})
    # mode=scripted: real speech-to-text, then the built-in rules and no new voice clip (a check that costs almost nothing)
    out = run_turn({"session_id": session["id"], "text": transcript, "mode": request.form.get("mode", "")})
    if isinstance(out, tuple):                        # an error reply with its status
        return out
    data = out.get_json()
    url, clip = data.get("agent_audio_url") or "", None
    if url:
        with open(os.path.join(BASE_DIR, url.lstrip("/")), "rb") as f:
            clip = base64.b64encode(f.read()).decode()
    return jsonify({**data, "transcript": transcript, "audio_sha256": g.voice_in["sha256"],
                    "agent_audio_b64": clip, "case": data["case_data"]})


def run_turn(data):
    """One turn from text, whoever made the text: Wispr Flow, typing, or /voice."""
    if data.get("input_source") in INPUT_SOURCES and not getattr(g, "input_source", None):
        g.input_source = data["input_source"]
    scripted = data.get("mode", "") == "scripted"
    session = get_session(data.get("session_id"))
    if session is None:
        session = conversation.new_session()
        session["touched"] = time.time()
        session["owner"] = g.owner
        if data.get("language") in E2E_CODES:
            choose_language(session, data["language"], "chosen")
        with SESSIONS_LOCK:
            SESSIONS[session["id"]] = session
        demo = bool(data.get("demo_followup"))
        prior = due_followup(data.get("prior_session"), demo=demo)
        if prior:
            return respond(session, conversation.followup_opening(session, prior, demo=demo), scripted)
        return respond(session, conversation.opening(session), scripted)

    if data.get("language") in E2E_CODES and data["language"] != session.get("language"):
        choose_language(session, data["language"], "chosen")    # the chooser, reopened mid-session

    if data.get("event") == "sent":                     # old name for POST /mark-sent
        return mark_sent_reply(session, scripted)

    text = str(data.get("text") or "").strip()[:500]
    if conversation.is_noise(text):   # Fix 11: an empty (or noise-only) turn is not an error: "please say it again"
        return respond(session, conversation.empty_turn(session), scripted, heard="", text_source="rules")

    hold_language(session, text)
    conversation.attach_citations(session, text)
    import agent_loop
    import danger as _danger
    if agent_loop.enabled() and not scripted and not rules_only() and not session.get("loop_down") and not _danger.detect(text):
        # AGENT_LOOP=1: the tool-using loop decides every step (agent_loop.py); someone in danger still gets 112 / 108
        n_turns, n_msgs = len(session["turns"]), len(agent_loop.loop(session)["messages"])
        try:
            import loop_guard
            out = loop_guard.check(session, text, agent_loop.turn(session, text))   # a repeated line is never shown
            return respond(session, out, scripted, heard=text, text_source="loop")
        except Exception as e:  # noqa: BLE001 - no model (key, quota, network): this session goes on the existing path
            app.logger.warning("agent loop unavailable, session %s on the existing path: %s", session["id"],
                               getattr(agent_loop._post, "last_error", type(e).__name__))
            del session["turns"][n_turns:]
            del agent_loop.loop(session)["messages"][n_msgs:]
            session["loop_down"] = True

    saved = database.get_case(session["id"])
    import danger
    # conversation.detect_escalation, before any state's own handling: "I want to contact the government", "NGO se baat
    # karni hai", "sarkari madad chahiye" open Stage Two from any state, with or without a computed wage. A tap on the
    # two-strike menu or on "Hisaab poora karein" is read here too. Never over a danger line (112 / 108 first).
    pick = escalate.menu_choice(text) if session.pop("path_menu", False) else None
    if pick == "hisaab":
        import observe
        if any(o["type"] in ("rate", "explicit_days", "advance", "payment", "period", "frequency")
               for o in observe.extract(text)):
            # "My monthly wage is ₹12,000" on the menu: back to the wage, and those numbers are read as usual (fuzz I10)
            if session["state"] in ladder.STATES:
                session["state"] = session.get("_before_ladder") or conversation.DONE
        else:
            return respond(session, back_to_wage(session, text), scripted, heard=text, text_source="rules")
    session.pop("agentic_turn", None)
    first = ("escalate", None) if pick in ("ngo", "shikayat") else \
        (conversation.dispatch(session, text) if not danger.detect(text) else ("continue", None))
    if first[0] == "escalate":
        return respond(session, escalate_reply(session, saved, text), scripted, heard=text, text_source="rules")
    if first[0] == "reply":                     # medical leave and the like: the checked answer, on every path
        return respond(session, first[1], scripted, heard=text, text_source="rules")
    unpaid = conversation.detect_unpaid(session, text)
    if saved and session["state"] in ladder.STATES + (conversation.DONE, conversation.ASK_SEND, conversation.SHOW_PREVIEW):
        want = ladder.trigger(text, int(saved.get("escalation_stage") or 0))
        if want:                                # Part 4: "aagey", "next step", "ab bhi nahi hua": the worker's choice
            return respond(session, ladder_reply(session, saved, want, text), scripted, heard=text, text_source="rules")
    if session["state"] in ladder.STATES:      # anything else is answered as before the ladder was offered
        session["state"] = session.get("_before_ladder") or conversation.DONE
    state_before, snap = session["state"], escalate.progress(session)      # for the two-strike rule below
    has_case = bool(saved or (session.get("_draft") and conversation.wants_delete(text)) or
                    (session.get("followup_of") and database.get_case(session["followup_of"])))
    command = conversation.handle_command(session, text, has_case)
    if command:
        return respond(session, command, scripted, heard=text, text_source="rules")

    reply, source, started, agentic_out = None, "rules", time.time(), None
    python_only = session["state"] in (conversation.FOLLOWUP, conversation.ASK_EXTRAS)
    import worker_help
    if danger.detect(text):
        python_only = True     # someone is hurt or in danger: 112 / 108 first, never the agent
    # the fixed answers come before any LLM call (the escalation check above runs first): "2+2", "are you government",
    # the minimum wage, the weather. Python's checked line in milliseconds; the agentic frame read took 3-5 s live
    # a genuine law question ("not given leave though I am sick") still goes to the agentic layer below
    if worker_help.fixed_answer(text) or conversation.routed(session, text) == "offtopic":
        python_only = True     # Fixes 4/5: "who built you", "minimum wage", "2+2": one checked answer, never improvised
    import emergency
    if not scripted and not rules_only() and not python_only and session.get("intent") != emergency.INTENT:
        # agentic.py reads the frame first: legal, off-topic and escalation turns get a grounded reply; a wage turn
        # goes on below (the agent, the policy, or the rules), so the numbers are still read by Python
        kind, out = conversation.dispatch(session, text, llm=True)
        agentic_out = out if kind == "continue" else None
        if kind == "escalate":
            return respond(session, escalate_reply(session, saved, text), scripted, heard=text, text_source="agentic")
        if kind == "reply":
            return respond(session, out, scripted, heard=text, text_source="agentic")
    if session.get("pending_return") or conversation.routed(session, text) in ("legal", "offtopic"):
        python_only = True     # router.py: a law question or an off-topic first line, answered from fixed text
    import emergency
    if session.get("intent") == emergency.INTENT or (not session["facts"] and emergency.detect(text)):
        python_only = True     # an emergency advance: amount and reason only, answered by Python
    session.pop("llm_error", None)
    if not scripted and not rules_only() and agent_enabled() and not python_only and agent.handles(session, text):
        reply = agent.turn(session, text, log=app.logger)      # the tool-using agent (agent.py)
        if reply is not None:
            source = "agent"
    if reply is None and not scripted and not rules_only() and agent_llm.enabled() and not python_only:
        agent_llm.LAST_USAGE.clear()
        decision = conversation.decide_mirrored(
            session, text, lambda s_, t_, nudge=None: agent_llm.decide(s_, t_, app.logger, nudge=nudge))
        cost.add_llm(session, agent_llm.LAST_USAGE.get("prompt_tokens"), agent_llm.LAST_USAGE.get("completion_tokens"))
        if decision:
            reply, source = conversation.step_policy(session, text, decision), "llm"
    if reply is None:   # no key, scripted demo, or the LLM failed: built-in rules
        before = conversation.overwrite_snapshot(session)
        reply = conversation.step(session, text, conversation.local_extract)
        conversation.guard_overwrite(session, before, text)
    # the tool-using agent writes its own acknowledgement; the policy and the rules get the fixed line
    if unpaid and reply.get("state") in conversation.COLLECT and not reply.get("ladder") and reply.get("action") != "danger":
        reply = with_contacts(session, reply)   # "the manager is not paying": the contacts and the draft come with the question
    if agentic_out and agentic_out["action"] == "acknowledge_context" and source != "agent" and reply.get("action") != "danger":
        reply = agentic.acknowledge(reply, session.get("language", "hi"))
        session["last_agent_text"] = reply["agent_text"]
    # the agentic path gets one strike less: the same question twice in a row is already the menu
    limit = 1 if session.get("agentic_turn") in ("ask", "ask_slot", "acknowledge_context") else escalate.REASK_LIMIT
    if escalate.count(session, state_before, snap, reply) > limit:
        reply = path_menu(session, reply)       # two re-asks already: not the same question a third time
    guarded = session["turns"][-1].get("guarded", "-") if session["turns"] else "-"
    app.logger.info("turn %s state=%s text=%s action=%s guarded=%s in %.2fs", session["id"][:8], reply["state"],
                    source, reply.get("action", "-"), guarded, time.time() - started)
    return respond(session, reply, scripted, heard=text, text_source=source)


# "Ab main English mein baat karunga" after an explicit request, in the NEW language.
LANGUAGE_ACK = {"hi": "ठीक है, अब मैं हिंदी में बात करूँगा।", "en-mix": "All right, I will speak English now.",
                "mr": "ठीक आहे, आता मी मराठीत बोलतो.", "gu": "ઠીક છે, હવે હું ગુજરાતીમાં વાત કરીશ."}
LANG_NAME = {"hi": {"hi": "हिंदी", "hi-roman": "Hindi", "en-mix": "Hindi", "mr": "हिंदी", "gu": "હિન્દી"},
             "en-mix": {"hi": "अंग्रेज़ी", "hi-roman": "English", "en-mix": "English", "mr": "इंग्रजी", "gu": "અંગ્રેજી"},
             "mr": {"hi": "मराठी", "hi-roman": "Marathi", "en-mix": "Marathi", "mr": "मराठी", "gu": "મરાઠી"},
             "gu": {"hi": "गुजराती", "hi-roman": "Gujarati", "en-mix": "Gujarati", "mr": "गुजराती", "gu": "ગુજરાતી"}}
# the one-time mismatch line, in the language the worker is writing: {said} = their language, {chosen}
MISMATCH = {
    "hi": "(आप {said} में लिख रहे हैं; मैं {chosen} में जवाब दूँगा। बदलना हो तो '{ask}' कहिए।)",
    "hi-roman": "(Aap {said} mein likh rahe hain; main {chosen} mein jawab doonga. Badalna hai to '{ask}' boliye.)",
    "en-mix": "(You are writing in {said}; I will reply in {chosen}. To change, say '{ask}'.)",
    "mr": "(तुम्ही {said} मध्ये लिहित आहात; मी {chosen} मध्ये उत्तर देईन. बदलायचं असेल तर '{ask}' म्हणा.)",
    "gu": "(તમે {said}માં લખી રહ્યા છો; હું {chosen}માં જવાબ આપીશ. બદલવું હોય તો '{ask}' કહો.)",
}
for _c in lang5.CODES:             # Bengali, Kannada, Punjabi, Tamil, Telugu (lang5/): the same lines
    _t = lang5.T[_c]
    VOICE_FIX[_c] = (_t["voice_fix"],) * 2
    LANGUAGE_ACK[_c] = _t["lang_ack"]
    for _k in VOICE_ERRORS:
        VOICE_ERRORS[_k][_c] = _t["voice"][_k]
    LANG_NAME[_c] = {"hi": _t["name"], "hi-roman": languages.LANGS[_c]["name"], "en-mix": languages.LANGS[_c]["name"],
                     "mr": _t["name"], "gu": _t["name"]}
ASK_SWITCH = {"hi": "हिंदी में बोलो", "hi-roman": "Hindi mein bolo", "en-mix": "speak in English", "mr": "मराठीत बोल", "gu": "ગુજરાતીમાં બોલો"}


def choose_language(session, code, how):
    """The worker chose (or asked for) a language: held for the rest of the session, in memory and SQLite."""
    session["language"], session["language_locked"] = code, True
    if code == "hi":
        session["hi_script"] = "deva"     # the lock: Hindi is always shown in Devanagari
    database.set_language(session["id"], code, how)


def hold_language(session, text):
    """Language for this turn. Chosen (or asked for): kept, whatever script the message is in; an explicit
    "speak in English" switches it for the rest of the session. Not chosen yet: the old mirror."""
    cur = session.get("language", "hi")
    asked = language.requested(text)
    if asked and asked in OFFERED_CODES and asked != cur:
        choose_language(session, asked, "requested")
        session["_language_ack"] = True
        return
    code, script = language.mirror(text, cur, session.get("hi_script", "roman"))
    if not session.get("language_locked"):
        if code in OFFERED_CODES or code == cur:
            session["language"], session["hi_script"] = code, script
            if code != cur:
                database.set_language(session["id"], code, "detected")
        return
    # the worker's script picks the notice's wording: Roman Hindi gets the Roman notice
    note = "hi-roman" if code == "hi" and script != "deva" else code
    if code == cur and note == cur:
        return                              # same language, same script: nothing to say
    if note in MISMATCH and not session.get("mismatch_noticed"):
        if code == cur:                     # Hindi chosen, Hindi typed in Roman letters
            said, chosen = "Roman", "Devanagari Hindi"
        else:
            said, chosen = LANG_NAME[code][note], LANG_NAME[cur][note]
        session["mismatch_noticed"] = True
        session["_mismatch_notice"] = MISMATCH[note].format(said=said, chosen=chosen, ask=ASK_SWITCH[note])


def due_followup(prior_session, demo=False):
    """The earlier case, if it was sent more than FOLLOWUP_AFTER_H hours ago. demo: any saved case, now
    (the "Simulate 24h Follow-Up (Demo)" button; nothing else changes)."""
    row = database.get_case(str(prior_session or "")[:64]) if prior_session else None
    if row and demo:
        return row
    if not row or not row.get("sent_at"):
        return None
    sent = datetime.fromisoformat(row["sent_at"])
    return row if datetime.now(timezone.utc) - sent >= timedelta(hours=FOLLOWUP_AFTER_H) else None


def mark_sent_reply(session, scripted):
    reply = conversation.mark_sent(session)
    if reply is None:
        return jsonify({"error": "Abhi bhejne ke liye kuch nahi hai."}), 409
    database.mark_sent(session["id"])
    return respond(session, reply, scripted)


def _json():
    return request.get_json(silent=True) or request.form


@app.route("/mark-sent", methods=["POST"])
def mark_sent_route():
    """The worker tapped "Send on WhatsApp": store sent_at, card shows "Bheja gaya: <time>"."""
    data = _json()
    session = get_session(data.get("session_id"))
    if session is not None and session["state"] == conversation.SHOW_PREVIEW:
        return mark_sent_reply(session, data.get("mode", "") == "scripted")
    # BUG 1: the worker tapped "Yes, sent" on the return bar (WhatsApp itself goes back to its chat
    # list, so this tap is the proof). Saved case: stored on the row; unsaved: kept on the session.
    at = database.mark_sent(str(data.get("session_id") or ""))
    lang = (session or {}).get("language") or data.get("language") or "hi"
    if session is not None and session.get("case"):
        at = session["sent_at"] = at or database.now_iso()
        ref = session.get("reference_id") or (session.get("case_hash") or session.get("case_hash_used") or "")[:12]
        return jsonify({"session_id": session["id"], "sent_at": at, "case_ref": ref})
    return (jsonify({"session_id": data.get("session_id"), "sent_at": at}) if at
            else (jsonify({"error": i18n.action_error("not_found", lang)}), 404))


@app.route("/edit", methods=["POST"])
def edit_route():
    """{session_id, days, rate, advance, payments}: the edit panel's Recalculate button. Python
    (wage_math) recalculates; the transcript logs each changed number."""
    data = _json()
    scripted = data.get("mode", "") == "scripted"
    if not scripted and rate_limited():
        return jsonify({"error": "Bahut zyada koshish ho gayi. Thodi der baad phir try kijiye."}), 429
    session = get_session(data.get("session_id"))
    if session is None:
        return jsonify({"error": "Yeh case nahi mila."}), 404
    reply = conversation.apply_edit(session, {f: data.get(f) for f in conversation.EDIT_FIELDS if f in data})
    if isinstance(reply, str):
        return jsonify({"session_id": session["id"], "state": session["state"], "error": reply}), 400
    return respond(session, reply, scripted, text_source="rules")


@app.route("/escalate", methods=["POST"])
def escalate_route():
    """Escalate button: a Hinglish complaint draft with the case hash. Nothing is submitted anywhere."""
    sid = str(_json().get("session_id") or "")
    row = database.get_case(sid)
    if not row:
        return jsonify({"error": "Yeh case nahi mila."}), 404
    draft = drafts.complaint(audit.case_from_row(row), row.get("language") or "hi", row["case_hash"], saved=True)
    with database.connect() as conn:
        conn.execute("UPDATE wage_cases SET escalation_draft = ? WHERE session_id = ?", (draft, sid))
    return jsonify({"session_id": sid, "escalation_draft": draft, "samadhan_url": audit.SAMADHAN_URL,
                    "labourline": audit.LABOURLINE})


@app.route("/language", methods=["POST"])
def language_route():
    """The header's Language link: the worker changes the language on purpose, mid-session."""
    data = _json()
    session = get_session(data.get("session_id"))
    code = data.get("language")
    if code not in E2E_CODES:
        return jsonify({"error": "Yeh bhasha abhi nahi hai."}), 400
    if session is None:
        return jsonify({"language": code, "session_id": None})
    choose_language(session, code, "chosen")
    return jsonify({"session_id": session["id"], "language": code, "language_chosen": True})


WA_LIMIT = 1500                                     # characters; wa.me links longer than this often fail to open


class LinkError(ValueError):
    """Why no wa.me link was made: `kind` picks the reason, in the session language (drafts.WHY)."""
    def __init__(self, kind, n=0):
        super().__init__(kind)
        self.kind, self.n = kind, n

    def say(self, lang):
        why = drafts.WHY.get(lang, drafts.WHY["hi"])
        return why[self.kind].format(n=self.n, limit=WA_LIMIT)


def whatsapp_link(text):
    """wa.me deep link, or raise LinkError."""
    text = (text or "").strip()
    if not text:
        raise LinkError("empty")
    if len(text) > WA_LIMIT:
        raise LinkError("long", len(text))
    return "https://wa.me/?text=" + quote(text, safe="")


def action_name(lang, action):
    names = conversation.ACTION_NAMES.get(lang, conversation.ACTION_NAMES["hi"])
    n = names[action]
    return n[1] if isinstance(n, tuple) else n          # Hindi: the Devanagari name


@app.route("/actions", methods=["POST"])
def actions_route():
    """{session_id, actions: [save|message|complaint], message?}. Each ticked action runs on its own, in
    the order save → message → complaint; one that fails does not stop the others. The case hash is the
    one sealed when the worker confirmed the numbers, so message, draft and saved row always agree."""
    data = _json()
    session = get_session(data.get("session_id"))
    lang = (session or {}).get("language") or data.get("language") or "hi"
    if session is None or not session.get("case"):
        return jsonify({"error": i18n.action_error("no_case", lang)}), 404
    if session.get("owner") and session["owner"] != g.owner:
        return jsonify({"error": i18n.action_error("not_found", lang)}), 404
    asked = [a for a in conversation.ACTIONS if a in (data.get("actions") or [])]
    if not asked:
        return jsonify({"error": i18n.action_error("pick_one", lang)}), 400
    words = drafts.STATUS.get(lang, drafts.STATUS["hi"])
    source = "llm" if session.get("ledger") else "fallback"
    case_hash = session.get("case_hash") or current_seal(session, source)[1]
    results, out = [], {"case_hash_used": case_hash}
    for action in asked:
        try:
            if action == "save":
                ref = save_sealed(session, source)
                case_hash = out["case_hash_used"] = session["case_hash"]
                out["reference_id"] = ref
                line = words["save"].format(ref=ref)
            elif action == "message":
                text = data.get("message")
                if text is None:
                    text = drafts.whatsapp_message(session["case"], lang, case_hash, ref=out.get("reference_id"))
                out["whatsapp_url"] = whatsapp_link(text)
                out["message"] = session["case"]["payment_request"] = str(text).strip()
                line = words["message"]
            else:
                out["escalation_draft"] = drafts.complaint(session["case"], lang, case_hash, saved=bool(
                    database.get_case(session["id"])), employer=(session.get("extras") or {}).get("employer"),
                    ref=out.get("reference_id"))
                line = words["complaint"]
            results.append({"action": action, "ok": True, "status": line})
        except Exception as e:  # noqa: BLE001 - one action's failure never blocks the others
            why = e.say(lang) if isinstance(e, LinkError) else drafts.WHY.get(lang, drafts.WHY["hi"])["other"]
            app.logger.warning("action %s failed: %s", action, type(e).__name__)
            results.append({"action": action, "ok": False,
                            "status": words["fail"].format(name=action_name(lang, action), why=why)})
    done = [r["action"] for r in results if r["ok"]]
    if database.get_case(session["id"]):
        # sent_at is NOT set here: the link was built, but only the browser knows the tab opened
        # (it calls /mark-sent then; live run 21dae4a showed "Sent" for a blocked popup)
        database.record_actions(session["id"], done, out.get("message"), out.get("escalation_draft"))
    session["actions_done"] = done
    row = database.get_case(session["id"])
    if row:                                     # Part 4: stage one is done; the ladder is offered below, never pushed
        if int(row.get("escalation_stage") or 0) < 1:
            database.set_stage(session["id"], 1, {"stage": 1, "at": _now(), "actions": done})
        if session["state"] not in ladder.STATES:
            session["_before_ladder"] = session["state"]
        session["state"] = conversation.STAGE_ONE_OFFERED
        now = drafts.case_stage(row)
        out["ladder"] = {"stage": now, "words": ladder.words(lang), **drafts.stage_session(now, lang)}
        row = database.get_case(session["id"])
    out["closing"] = i18n.closing_line(done, asked, lang)       # BUG 2: in the session language, never Hinglish
    out["case_ref"] = session.get("reference_id") or (out["case_hash_used"] or "")[:12]
    session["case_hash_used"] = out["case_hash_used"]          # the unsaved case's ID for "Yes, sent"
    return jsonify({"session_id": session["id"], "results": results, **out,
                    "reference_id": session.get("reference_id"), "cases_url": "/cases", **_case_view(row)})


def _owned_cases():
    return database.list_cases(g.owner)


def _now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ladder_pack(session_id, row, stage, district, lang):
    """Move a saved case to Stage Two or Three (never back), log it, and return the pack."""
    district = district if district in ladder.DISTRICTS else None
    pack = ladder.stage_two(row, lang, district) if stage == 2 else ladder.stage_three(row, lang, district)
    event = {"stage": stage, "at": _now(), "district": district}
    if stage == 2:
        event.update(department=(pack["department"] or {}).get("name_en"), ngo=(pack["ngo"] or {}).get("name_en"))
    else:
        event.update(authority=pack["authority"])
    database.set_stage(session_id, stage, event)
    ref = row.get("reference_id")
    now = max(stage, drafts.case_stage(row))                   # the stage only moves up
    pack.update(reference_id=ref, pdf=f"/ladder/{ref}/{stage}.pdf", txt=f"/ladder/{ref}/{stage}.txt", ics=f"/ladder/{ref}/{stage}.ics",
                **drafts.stage_session(now, lang))
    return pack


def ladder_reply(session, row, stage, text=""):
    lang = session.get("language", "hi")
    district = ladder.district_of(session, text)
    pack = ladder_pack(session["id"], row, stage, district, lang)
    if session["state"] not in ladder.STATES:
        session["_before_ladder"] = session["state"]
    session["state"] = conversation.STAGE_TWO_OFFERED if stage == 2 else conversation.STAGE_THREE_OFFERED
    say = ladder.word("s2_say" if stage == 2 else "s3_say", lang)
    if stage == 2:
        say += " " + ladder.word("send_line", lang) + " " + ladder.word("cal7", lang)
    else:
        say += " " + ladder.word("cal30", lang)
    return conversation._reply(session, (say, say), line_lang=lang, action=f"ladder_stage_{stage}", ladder=pack)


def escalate_reply(session, row, text):
    """Stage Two because the worker asked for outside help (escalate.py), from any state. With a saved case: the ladder's
    own Stage Two. Without one: the same contacts and a complaint from the facts so far, marked as not worked out."""
    lang, state = session.get("language", "hi"), session["state"]
    conversation.record_turn(session, text, state, action="escalate")
    district = ladder.district_of(session, text)
    if row:
        pack = ladder_pack(session["id"], row, 2, district, lang)
    else:
        pack = agentic.escalation(session, lang, district)     # the same contacts before any wage is worked out
        if pack["incomplete"]:
            pack["note"] = escalate.incomplete(lang, session.get("hi_script") == "deva")
    if state not in ladder.STATES:
        session["_before_ladder"] = state
    session["state"] = conversation.STAGE_TWO_OFFERED
    session["reask"] = {}
    say = escalate.understood(lang)[1] + " " + ladder.word("s2_say", lang)
    import worker_help
    side = worker_help.side_topic(text)
    if side and side[0] == "identity":          # "Are you a government app?" after the result: the true answer first
        line = worker_help.side_answer(lang, side)
        if line:
            say = line[1] + " " + ladder.word("s2_say", lang)
    if row:
        say += " " + ladder.word("send_line", lang)
    if pack.get("portal"):                      # never "we will send it": he sends it himself, here is the link
        say += " " + ladder.word("self_send", lang).format(u=pack["portal"]["url"])
    if escalate.asks_websites(text):            # "which government websites...": the pages, each from the corpus
        say += " " + escalate.websites(pack, lang)
    session["path_menu"] = True            # so "Hisaab poora karein" (tapped or said) is read as the way back
    return conversation._reply(session, (say, say), line_lang=lang, action="escalate_stage_2", ladder=pack,
                               options=escalate.finish_button(lang), intentional_repeat=True)


def with_contacts(session, reply):
    """The Stage Two contacts and a complaint draft beside the first wage question (escalate.UNPAID)."""
    lang = session.get("language", "hi")
    pack = agentic.escalation(session, lang)
    pre = escalate.unpaid(lang)          # said on the card; the spoken line stays the wage question
    pack["note"] = pre[1] if lang == "hi" and session.get("hi_script") == "deva" else pre[0]
    pack["note_first"] = True            # it says "below": shown above the contacts
    reply["ladder"] = pack
    return reply


# a government, NGO, labour office or complaint word the escalation reader did not take as a request ("Kya aap sarkari
# ho?", "are you government"): the answer stays, and the contacts come with it (fuzz I8)
GOV_WORDS = re.compile(r"\bngo\b|sarkari|government|labou?r office|\bmadad\b|shikayat|एनजीओ|सरकारी|मदद|शिकायत|"
                       r"लेबर ऑफिस", re.I)


def offer_contacts(session, reply, heard):
    if not heard or not GOV_WORDS.search(heard) or reply.get("ladder") or \
            reply.get("action") in ("escalate_stage_2", "offer_escalation", "danger", "path_menu") or \
            session.get("state") not in conversation.COLLECT + (conversation.CONFIRM,):
        return reply
    pack = agentic.escalation(session, session.get("language", "hi"))
    pack.pop("note", None)
    reply["ladder"] = pack
    reply["action"] = "offer_escalation"
    return reply


# fuzz I1: the line shown is never word for word either of the two before it, whichever path wrote it
ONCE_MORE = {"hi": [("Ek baar phir:", "एक बार फिर:"), ("Jaisa maine kaha:", "जैसा मैंने कहा:")],
             "en-mix": [("Once more:", "Once more:"), ("As I said:", "As I said:")],
             "mr": [("पुन्हा एकदा:", "पुन्हा एकदा:"), ("मी सांगितल्याप्रमाणे:", "मी सांगितल्याप्रमाणे:")],
             "gu": [("ફરી એક વાર:", "ફરી એક વાર:"), ("મેં કહ્યું તેમ:", "મેં કહ્યું તેમ:")]}


def never_verbatim(session, reply):
    norm = lambda t: " ".join((t or "").split())  # noqa: E731
    shown = session.setdefault("_shown", [])
    lang = session.get("language", "hi")
    if norm(reply.get("agent_text")) in shown[-2:] and lang in ONCE_MORE:
        deva = lang == "hi" and any("\u0900" <= ch <= "\u097f" for ch in reply["agent_text"])
        for lead in ONCE_MORE[lang]:
            text = (lead[1] if deva else lead[0]) + " " + reply["agent_text"]
            if norm(text) not in shown[-2:]:
                reply["agent_text"] = text
                reply["speak_text"] = lead[1 if lang == "hi" else 0] + " " + (reply.get("speak_text") or "")
                session["last_agent_text"] = text
                break
    shown.append(norm(reply.get("agent_text")))
    del shown[:-3]


def back_to_wage(session, text):
    """"Paise ka hisaab" on the three-way menu: the wage flow again, from where it was."""
    if session["state"] in ladder.STATES:      # from Stage Two: back to where the conversation was
        session["state"] = session.get("_before_ladder") or conversation.DONE
    state = session["state"]
    conversation.record_turn(session, text, state, action="path_menu_hisaab")
    session["reask"] = {}
    if state in conversation.COLLECT and not session.get("case"):
        nxt = conversation._next_missing(session)        # the first number still missing
        conversation._advance_to(session, nxt)
        state = nxt
        line = conversation._ask(session, nxt) if nxt == conversation.CONFIRM else conversation.STATES[nxt]["question_hi"]
    elif state == conversation.START:
        conversation._advance_to(session, conversation.ASK_DAYS)
        line = conversation.STATES[conversation.ASK_DAYS]["question_hi"]
    elif state == conversation.CONFIRM:
        line = conversation.readback(session["facts"], session.get("language", "hi"), extras=session.get("extras"),
                                     plan=conversation.current_plan(session))
    elif state == conversation.ASK_SEND:
        line = conversation.CHOICES
    elif state in conversation.STATES:
        line = conversation.STATES[state]["question_hi"]
    elif session.get("case") and session["case"].get("outstanding") is not None:
        line = conversation.result_line(session["case"], session.get("language", "hi"))
    else:
        line = conversation.DONE_LINE
    back = conversation.BACK_TO_WAGE.get(session.get("language", "hi"))
    if back and isinstance(line, tuple) and len(line) == 2 and state in conversation.COLLECT:
        # "Hisaab par lautte hain." first, so the way back is never the question before the menu word for word (fuzz I1)
        (q, q_spoken), q_lang = conversation.localise(session, line)
        b = back if isinstance(back, tuple) else (back, back)
        return conversation._reply(session, (b[0] + " " + q, b[1] + " " + q_spoken), line_lang=q_lang,
                                   action="path_menu_hisaab", intentional_repeat=True)
    return conversation._reply(session, line, action="path_menu_hisaab", intentional_repeat=True)


def path_menu(session, reply):
    """The third re-ask in a row is replaced by the three-way menu (tappable, and understood by voice)."""
    lang = session.get("language", "hi")
    line, options = escalate.menu(lang)
    session["path_menu"] = True
    session["reask"] = {"state": session["state"], "n": 0}
    if session["turns"]:
        session["turns"][-1]["guarded"] = "two-strike menu"
    return conversation._reply(session, line, line_lang=lang, action="path_menu", options=options,
                               intentional_repeat=True, facts=dict(session["facts"]))


@app.route("/ladder", methods=["POST"])
def ladder_route():
    """{session_id, stage: 2 | 3, district?}: the worker tapped "Next step" or "Still not paid". Only for the browser that
    saved the case; stage three only after stage two."""
    data = _json()
    session = get_session(data.get("session_id"))
    row = database.get_case(str(data.get("session_id") or "")[:64])
    lang = (session or {}).get("language") or (row or {}).get("language") or "hi"
    if not row or row.get("owner") != g.owner:
        return jsonify({"error": ladder.word("need_case", lang)}), 404
    stage = int(data.get("stage") or 2)
    have = int(row.get("escalation_stage") or 0)
    if stage not in (2, 3) or (stage == 3 and have < 2):
        return jsonify({"error": ladder.word("need_case", lang)}), 409
    district = data.get("district") or (ladder.district_of(session) if session else None)
    pack = ladder_pack(row["session_id"], row, stage, district, lang)
    if session:
        session["state"] = conversation.STAGE_TWO_OFFERED if stage == 2 else conversation.STAGE_THREE_OFFERED
    return jsonify({"state": session["state"] if session else None, "ladder": pack,
                    "escalation_stage": max(have, stage)})


@app.route("/ladder/<reference_id>/<int:stage>.<kind>")
def ladder_file(reference_id, stage, kind):
    """Stage Two or Three: the complaint (txt / pdf) or the calendar (.ics). Only for the browser that saved the case."""
    row = database.get_by_reference(reference_id[:20], g.owner)
    if not row or stage not in (2, 3) or kind not in ("txt", "pdf", "ics") or int(row.get("escalation_stage") or 0) < stage:
        return _not_found()
    lang = row.get("language") or "hi"
    if kind == "ics":
        day, text = ladder.calendar_file(row, stage)
        database.set_stage(row["session_id"], stage, {"stage": stage, "at": _now(), "calendar": day.isoformat()})
        return _file(text, "text/calendar", f"pagarsaathi-{row['reference_id']}-stage{stage}.ics")
    pack = ladder.stage_two(row, lang, _district(row)) if stage == 2 else ladder.stage_three(row, lang, _district(row))
    if kind == "txt":
        return _file(pack["complaint"], "text/plain", f"{row['reference_id']}-stage{stage}.txt")
    title = "Complaint to the labour office" if stage == 2 else "Application for recovery of unpaid wages (DRAFT)"
    return _file(case_pdf.ladder_document(title, pack["complaint"], f"{row['reference_id']}  ·  {(row.get('case_hash') or '')[:16]}"
                                          + ("  ·  DRAFT" if stage == 3 else "")), "application/pdf", f"{row['reference_id']}-stage{stage}.pdf")


def _district(row):
    return next((e.get("district") for e in reversed(_log(row)) if e.get("district")), None)


@app.route("/cases")
def cases_page():
    """This browser's saved cases (owner cookie). Another browser's cases never show. Labels follow the
    language of the newest case (or ?lang=)."""
    cases = _owned_cases()
    lang = request.args.get("lang") or (cases[0].get("language") if cases else None) or "hi"
    for c in cases:
        c["stage"] = drafts.case_stage(c)
    # ?stage=N: the cases at that stage or above (Stage 1 is every case); a plain link, so no JavaScript is needed
    try:
        want = int(request.args.get("stage") or 0)
    except ValueError:
        want = 0
    want = want if want in (1, 2, 3) else 0
    counts = {n: sum(1 for c in cases if c["stage"] >= n) for n in (1, 2, 3)}
    shown = [c for c in cases if c["stage"] >= want] if want else cases
    return render_template("cases.html", cases=shown, w=drafts.page_words(lang), lang=lang, unfinished=database.list_drafts(g.owner),
                           sw=drafts.stage_words(lang), want=want, counts=counts, total=len(cases))


@app.route("/case/<reference_id>")
def case_page(reference_id):
    row = database.get_by_reference(reference_id[:20], g.owner)
    if not row:
        return error_page(type("E", (), {"code": 404})())
    record = json.loads(row["case_json"]) if row.get("case_json") else {}
    lang = row.get("language") or "hi"
    case = audit.case_from_row(row)
    msg = row.get("payment_request") or drafts.whatsapp_message(case, lang, row.get("case_hash"), ref=row["reference_id"])
    draft = row.get("escalation_draft") or drafts.complaint(case, lang, row.get("case_hash"), saved=True, ref=row["reference_id"])
    basis_line, calc_line = drafts.case_lines(case, lang)
    import bill_dates             # the work period, a line per month, payments, the sum; §17 due and §45 deadline
    date_lines = bill_dates.bill_lines(case, lang) + [x for x in (bill_dates.due_line(case, lang),
                                                                  bill_dates.deadline_line(case, lang)) if x]
    return render_template("case.html", row=row, record=record, transcript=record.get("transcript", []),
                           basis_line=basis_line, calc_line=calc_line, date_lines=date_lines,
                           followup_line=bill_dates.followup_line(row, _log(row), lang),
                           whatsapp=whatsapp_link(msg), message=msg, draft=draft, labourline=audit.LABOURLINE,
                           w=drafts.page_words(lang), helpline=drafts.HELPLINE.get(lang, drafts.HELPLINE["hi"]),
                           lang=lang, draft_ready=not drafts.draft_gate(row), claim=drafts.claim(case, lang),
                           stage=drafts.case_stage(row), sw=drafts.stage_words(lang),
                           verify_url=_verify_url(row), verify_qr=_verify_qr(row),
                           verify_label=__import__("verify").button(lang))


def _verify_url(row):
    import verify
    return verify.url(row) if row.get("case_hash") else None


def _verify_qr(row):
    import verify
    return verify.qr_data_uri(verify.url(row)) if row.get("case_hash") else None


@app.route("/verify/<reference_id>")
def verify_page(reference_id):
    """Public and read-only: recompute the case's SHA-256 from its stored sealed JSON and compare (verify.py)."""
    import verify
    row = database.get_by_reference_public(reference_id[:20])
    if not row or not row.get("case_hash"):
        return render_template("verify.html", found=False, ref=reference_id[:20]), 404
    ok, stored, recomputed = verify.check(row)
    full = verify.key_ok(row, request.args.get("k"))
    case = audit.case_from_row(row)
    import bill_dates
    v = case_pdf.view(row)
    resp = app.make_response(render_template(
        "verify.html", found=True, ok=ok, full=full, row=row, ref=row["reference_id"], stored=stored,
        recomputed=recomputed, stage=drafts.case_stage(row), saved=(row.get("created_at") or "")[:16].replace("T", " "),
        date_lines=bill_dates.bill_lines(case, "en-mix") if full else [],
        actions=[case_pdf.ACTION_WORDS.get(a, a) for a in v["actions"]] if full else []))
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


# ---------- documents a worker can take along ----------

def _file(data, mimetype, name):
    return Response(data, mimetype=mimetype, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store",
                                                      "X-Content-Type-Options": "nosniff"})


def _not_found():
    return error_page(type("E", (), {"code": 404})())


@app.route("/case/<reference_id>/portfolio.pdf")
def portfolio_pdf(reference_id):
    """Everything about one saved case in one PDF, for a union volunteer or the labour office. Only for the browser that saved it."""
    row = database.get_by_reference(reference_id[:20], g.owner)
    return _file(case_pdf.case_record(row), "application/pdf", f"{row['reference_id']}-portfolio.pdf") if row else _not_found()


@app.route("/case/<reference_id>/complaint-draft.<kind>")
def complaint_draft_file(reference_id, kind):
    """The draft for the Labour Commissioner's office. Gated (drafts.draft_gate): confirmed, cited and sealed, or 409 with what is missing."""
    row = database.get_by_reference(reference_id[:20], g.owner)
    if not row or kind not in ("pdf", "txt"):
        return _not_found()
    try:
        if kind == "pdf":
            return _file(case_pdf.complaint_draft(row), "application/pdf", f"{row['reference_id']}-complaint-draft.pdf")
        return _file(drafts.labour_complaint_text(row), "text/plain", f"{row['reference_id']}-complaint-draft.txt")
    except drafts.NotReady as e:
        return jsonify({"error": "The complaint draft is not ready.", "missing": e.missing}), 409


@app.route("/reminder/<session_id>.ics")
def reminder_ics(session_id):
    """The calendar file for a promised date or a reminder. The session id is the key, as on the share page."""
    session, row = get_session(session_id[:64]), database.get_case(session_id[:64])
    day = (session or {}).get("reminder_date") or (row or {}).get("reminder_date") or (row or {}).get("commitment_date")
    if not day or not ((session or {}).get("case") or row):
        return _not_found()
    case_id = (row or {}).get("reference_id") or ((session or {}).get("seal") or ("", ""))[1][:12] or "case"
    owed = (row or (session or {}).get("case") or {}).get("outstanding")
    note = f"PagarSaathi case {case_id}. Outstanding {drafts.format_inr(owed or 0)}. India Labourline (toll-free): {audit.LABOURLINE}"
    return _file(reminders.ics(case_id, day, note), "text/calendar", f"pagarsaathi-{case_id}.ics")


# ---------- the CA / union view (compliance.py) ----------

app.jinja_env.globals["src_label"] = flow_words.label       # "via Wispr Flow" / "via microphone" on the case pages
app.jinja_env.filters["inr"] = lambda n: drafts.format_inr(n or 0)
_PER = {"day": "Daily", "week": "Weekly", "month": "Monthly", "job": "Whole job"}


def _ca():
    return compliance.signed_in(request.cookies.get(compliance.COOKIE))


@app.route("/compliance")
def compliance_page():
    if not _ca():
        return render_template("compliance.html", signed_in=False, error=None, view=None)
    compliance.make_samples(wage_basis)
    rows = []
    for row, sample in compliance.cases(g.owner):
        v = case_pdf.view(row)
        rows.append({"ref": row["reference_id"], "sample": sample, "owed": drafts.format_inr(row["outstanding"]), "hash": v["hash"][:16],
                     "wage": f"{_PER[row['wage_unit']]} {drafts.format_inr(row['wage_amount'] or 0)}" if row.get("intent") != "advance_request" else "Advance request",
                     "citations": len(v["citations"]), "actions": ", ".join(case_pdf.ACTION_WORDS.get(a, a) for a in v["actions"]) or "None",
                     "created": row["created_at"][:16].replace("T", " "), "stage": int(row.get("escalation_stage") or 0)})
    return render_template("compliance.html", signed_in=True, view=None, rows=rows, statement=compliance.STATEMENT)


@app.route("/compliance/login", methods=["POST"])
def compliance_login():
    if rate_limited():
        return render_template("compliance.html", signed_in=False, view=None, error="Too many tries. Please wait a few minutes."), 429
    if not compliance.check(request.form.get("email"), request.form.get("password")):
        return render_template("compliance.html", signed_in=False, view=None, error="That email or password is not right."), 401
    resp = redirect("/compliance", 303)
    resp.set_cookie(compliance.COOKIE, compliance.token(), max_age=8 * 3600, httponly=True, samesite="Lax", secure=request.is_secure)
    return resp


@app.route("/compliance/logout", methods=["POST"])
def compliance_logout():
    resp = redirect("/compliance", 303)
    resp.delete_cookie(compliance.COOKIE)
    return resp


@app.route("/compliance/case/<reference_id>")
def compliance_case(reference_id):
    if not _ca():
        return redirect("/compliance", 303)
    row = compliance.case(reference_id[:20], g.owner)
    if not row:
        return _not_found()
    v = case_pdf.view(row)
    return render_template("compliance.html", signed_in=True, view=v, statement=compliance.STATEMENT,
                           actions=", ".join(case_pdf.ACTION_WORDS.get(a, a) for a in v["actions"]),
                           stage=int(row.get("escalation_stage") or 0), history=ladder_history(row))


def ladder_history(row):
    """The escalation history a CA or union volunteer reads: one plain line per event, with its time (UTC)."""
    out = []
    for e in _log(row):
        at = (e.get("at") or "")[:16].replace("T", " ") + " UTC"
        if e.get("calendar"):
            out.append((at, f"Stage {e['stage']}: calendar file downloaded (reminder for {e['calendar']})"))
        elif e.get("stage") == 1:
            out.append((at, "Stage 1: " + (", ".join(case_pdf.ACTION_WORDS.get(a, a) for a in e.get("actions") or []) or "actions")))
        elif e.get("stage") == 2:
            out.append((at, f"Stage 2 entered. District: {e.get('district') or 'not stated'}. Labour office offered: "
                            f"{e.get('department') or 'none'}. NGO offered: {e.get('ngo') or 'none'}."))
        elif e.get("stage") == 3:
            out.append((at, f"Stage 3 reached: court-ready DRAFT made. Authority: {e.get('authority')}"))
    return out


@app.route("/compliance/case/<reference_id>/audit.pdf")
def compliance_pdf(reference_id):
    if not _ca():
        return redirect("/compliance", 303)
    row = compliance.case(reference_id[:20], g.owner)
    return _file(case_pdf.case_record(row, audit_copy=True), "application/pdf", f"{row['reference_id']}-audit.pdf") if row else _not_found()


@app.route("/state")
def state_route():
    """Everything known about one session: live state (if in memory) and the sealed case (if saved)."""
    sid = str(request.args.get("session_id") or "")[:64]
    session = get_session(sid)
    row = database.get_case(sid)
    if session is None and row is None:
        return jsonify({"error": "Yeh case nahi mila."}), 404
    out = {"session_id": sid, **_case_view(row)}
    if session is not None:
        out.update(state=session["state"], facts=dict(session["facts"]), extras=dict(session.get("extras") or {}),
                   cost_estimate=cost.estimate(session),
                   language=session.get("language"), node_path=list(session.get("node_path", [])),
                   context_notes=list(session.get("context_notes", [])), unresolved=list(session["unresolved"]),
                   choice=session.get("choice"), followup_of=session.get("followup_of"),
                   turns=[{k: t.get(k) for k in ("at", "state", "worker", "agent", "conflict", "conflict_asked", "audio_sha256")}
                          for t in session["turns"]])
    if row is not None:
        out["case"] = {k: row[k] for k in ("days", "rate", "advance", "payments", "expected", "received", "outstanding")}
        out["case_json"] = row.get("case_json")
    return jsonify(out)


@app.route("/case/<session_id>/share")
def share_route(session_id):
    """One page for a union or legal-aid volunteer: printable, or copy the text."""
    row = database.get_case(session_id[:64])
    if not row:
        return error_page(type("E", (), {"code": 404})())
    return render_template("share.html", text=audit.share_text(row), row=row,
                           samadhan=audit.SAMADHAN_URL, labourline=audit.LABOURLINE)


if __name__ == "__main__":
    app.run(debug=True, port=int(os.getenv("PORT", 5050)))
