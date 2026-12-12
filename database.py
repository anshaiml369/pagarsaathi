"""SQLite store for finished wage cases (stdlib sqlite3). Local file only; no third-party analytics."""
import json
import os
import sqlite3
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VOLUME_DIR = "/data"      # the Railway persistent volume (mounted at /data); cases survive a redeploy there


def resolve_db_path(env=None, volume_dir=VOLUME_DIR):
    """DB_PATH (or the older DATABASE_PATH) if set; else /data/pagarsaathi.db when /data exists and is
    writable (Railway volume); else ./pagarsaathi.db next to the code (local dev, Docker without /data)."""
    env = os.environ if env is None else env
    explicit = env.get("DB_PATH") or env.get("DATABASE_PATH")
    if explicit:
        return explicit
    if os.path.isdir(volume_dir) and os.access(volume_dir, os.W_OK):
        return os.path.join(volume_dir, "pagarsaathi.db")
    return os.path.join(BASE_DIR, "pagarsaathi.db")


DB_PATH = resolve_db_path()

SCHEMA = """
CREATE TABLE IF NOT EXISTS wage_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL UNIQUE,
    days INTEGER NOT NULL,
    rate INTEGER NOT NULL,
    advance INTEGER NOT NULL,
    payments INTEGER NOT NULL,
    expected INTEGER NOT NULL,
    received INTEGER NOT NULL,
    outstanding INTEGER NOT NULL,
    payment_request TEXT,
    created_at TEXT NOT NULL
)
"""
# Added for the audit layer. Older databases get them through ALTER TABLE in init_db().
EXTRA_COLUMNS = {
    "case_hash": "TEXT", "case_json": "TEXT", "sent_at": "TEXT", "followup_log": "TEXT",
    "commitment_date": "TEXT", "escalation_draft": "TEXT", "language": "TEXT",
    # the action checklist: who saved it (browser owner token), a readable id, and what was done
    "owner": "TEXT", "reference_id": "TEXT", "actions_taken": "TEXT",
    # how the wage was stated: day | week | month, the amount as said, the dispute period (day | week | month)
    # and the named month (1-12), so /case/<ref> shows "Monthly wage ₹10,000", never "Days 1, Rate ₹10,000"
    "wage_unit": "TEXT DEFAULT 'day'", "wage_amount": "INTEGER", "dispute_scope": "TEXT", "dispute_month": "INTEGER",
    # an emergency advance request (intent "advance_request"); wage cases leave these empty
    "intent": "TEXT", "requested_amount": "INTEGER", "emergency_reason": "TEXT", "manager_name": "TEXT",
    # Fix 3: a monthly wage for part of a month (monthly ÷ agreed days × days worked)
    "agreed_days": "INTEGER", "days_worked": "INTEGER",
    # "mujhe yaad dilana" or a promised date: the day in the calendar file
    "reminder_date": "TEXT",
    "escalation_stage": "INTEGER DEFAULT 0",          # Part 4: 0 none, 1 the three actions, 2 labour office, 3 court draft
    "escalation_log": "TEXT",                         # JSON list: [{stage, at, ngo, department, calendar}]
}
# An unfinished conversation: only the numbers heard so far, never sealed, kept DRAFT_DAYS days.
DRAFTS_SCHEMA = """
CREATE TABLE IF NOT EXISTS draft_cases (
    session_id TEXT PRIMARY KEY,
    owner TEXT,
    language TEXT,
    facts TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
"""
DRAFT_DAYS = 7
# The language each conversation was held in, written when the worker chooses it.
SESSIONS_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    session_id TEXT PRIMARY KEY,
    language TEXT NOT NULL,
    how TEXT NOT NULL,
    changed_at TEXT NOT NULL
)
"""


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.execute(SCHEMA)
        conn.execute(SESSIONS_SCHEMA)
        conn.execute(DRAFTS_SCHEMA)
        have = {r["name"] for r in conn.execute("PRAGMA table_info(wage_cases)")}
        for name, kind in EXTRA_COLUMNS.items():
            if name not in have:                      # the guard: a column that already exists is skipped
                conn.execute(f"ALTER TABLE wage_cases ADD COLUMN {name} {kind}")


def save_case(session_id, case, case_json=None, case_hash=None, language=None):
    """Insert the case, or update it (e.g. when the payment request is added). The hash and the
    canonical JSON are written once and never overwritten. Returns the row id."""
    with connect() as conn:
        conn.execute(
            """INSERT INTO wage_cases (session_id, days, rate, advance, payments, expected, received,
                                       outstanding, payment_request, created_at, case_json, case_hash,
                                       language, escalation_draft, wage_unit, wage_amount, dispute_scope,
                                       dispute_month, intent, requested_amount, emergency_reason, manager_name,
                                       agreed_days, days_worked)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(session_id) DO UPDATE SET
                   payment_request = excluded.payment_request,
                   wage_unit = excluded.wage_unit, wage_amount = excluded.wage_amount,
                   dispute_scope = excluded.dispute_scope, dispute_month = excluded.dispute_month,
                   escalation_draft = COALESCE(excluded.escalation_draft, escalation_draft),
                   case_json = COALESCE(case_json, excluded.case_json),
                   case_hash = COALESCE(case_hash, excluded.case_hash)""",
            (session_id, case["days"], case["rate"], case["advance"], case["payments"], case["expected"],
             case["received"], case["outstanding"], case.get("payment_request"), now_iso(), case_json,
             case_hash, language, case.get("escalation_draft"), case.get("wage_unit") or "day",
             case.get("wage_amount", case["rate"]), case.get("dispute_scope") or "day", case.get("dispute_month"),
             case.get("intent") or "wage_dispute", case.get("requested_amount"), case.get("emergency_reason"),
             case.get("manager_name"), case.get("agreed_days"), case.get("days_worked")),
        )
        return conn.execute("SELECT id FROM wage_cases WHERE session_id = ?", (session_id,)).fetchone()["id"]


def set_language(session_id, language, how):
    """how: "chosen" (the chooser), "requested" ("speak in English"), "detected" (no choice yet)."""
    with connect() as conn:
        conn.execute("""INSERT INTO conversations (session_id, language, how, changed_at) VALUES (?, ?, ?, ?)
                        ON CONFLICT(session_id) DO UPDATE SET language = excluded.language, how = excluded.how,
                        changed_at = excluded.changed_at""", (session_id, language, how, now_iso()))


def get_language(session_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM conversations WHERE session_id = ?", (session_id,)).fetchone()
    return dict(row) if row else None


def claim_case(session_id, owner):
    """Give a saved case its owner and its readable id (PS-<year>-<row id, 4 digits>). Returns the id."""
    with connect() as conn:
        row = conn.execute("SELECT id, created_at, reference_id FROM wage_cases WHERE session_id = ?",
                           (session_id,)).fetchone()
        if row is None:
            return None
        ref = row["reference_id"] or f"PS-{row['created_at'][:4]}-{row['id']:04d}"
        conn.execute("UPDATE wage_cases SET reference_id = ?, owner = COALESCE(owner, ?) WHERE session_id = ?",
                     (ref, owner, session_id))
    return ref


def set_reference(session_id, reference_id):
    """Only for the compliance samples ("SAMPLE-1")."""
    with connect() as conn:
        conn.execute("UPDATE wage_cases SET reference_id = ? WHERE session_id = ?", (reference_id, session_id))


def set_dates(session_id, reminder_date=None, commitment_date=None):
    with connect() as conn:
        conn.execute("UPDATE wage_cases SET reminder_date = COALESCE(?, reminder_date), commitment_date = COALESCE(?, commitment_date) "
                     "WHERE session_id = ?", (reminder_date, commitment_date, session_id))


def set_stage(session_id, stage, event=None):
    """The ladder stage of a saved case (never lowered), with one entry in its history."""
    import json
    with connect() as conn:
        row = conn.execute("SELECT escalation_stage, escalation_log FROM wage_cases WHERE session_id = ?", (session_id,)).fetchone()
        if not row:
            return None
        log = json.loads(row["escalation_log"] or "[]")
        if event:
            log.append(event)
        new = max(int(row["escalation_stage"] or 0), int(stage))
        conn.execute("UPDATE wage_cases SET escalation_stage = ?, escalation_log = ? WHERE session_id = ?",
                     (new, json.dumps(log, ensure_ascii=False), session_id))
        return new


def save_draft(session_id, owner, language, facts):
    """The numbers of a conversation that has not been confirmed. No hash, no transcript. Old drafts are removed here."""
    cutoff = datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - DRAFT_DAYS * 86400, timezone.utc).isoformat(timespec="seconds")
    with connect() as conn:
        conn.execute("DELETE FROM draft_cases WHERE updated_at < ?", (cutoff,))
        conn.execute("""INSERT INTO draft_cases (session_id, owner, language, facts, updated_at) VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(session_id) DO UPDATE SET language = excluded.language, facts = excluded.facts,
                        updated_at = excluded.updated_at""", (session_id, owner, language, json.dumps(facts), now_iso()))


def get_draft(session_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM draft_cases WHERE session_id = ?", (session_id,)).fetchone()
    return {**dict(row), "facts": json.loads(row["facts"])} if row else None


def list_drafts(owner):
    if not owner:
        return []
    with connect() as conn:
        rows = conn.execute("SELECT * FROM draft_cases WHERE owner = ? ORDER BY updated_at DESC", (owner,)).fetchall()
    return [{**dict(r), "facts": json.loads(r["facts"])} for r in rows]


def delete_draft(session_id):
    with connect() as conn:
        return conn.execute("DELETE FROM draft_cases WHERE session_id = ?", (session_id,)).rowcount > 0


def record_actions(session_id, actions, payment_request=None, escalation_draft=None):
    with connect() as conn:
        conn.execute("""UPDATE wage_cases SET actions_taken = ?, payment_request = COALESCE(?, payment_request),
                        escalation_draft = COALESCE(?, escalation_draft) WHERE session_id = ?""",
                     (json.dumps(actions), payment_request, escalation_draft, session_id))


def list_cases(owner):
    """The saved cases of one browser (owner token), newest first. No owner: nothing."""
    if not owner:
        return []
    with connect() as conn:
        rows = conn.execute("SELECT * FROM wage_cases WHERE owner = ? AND reference_id IS NOT NULL "
                            "ORDER BY id DESC", (owner,)).fetchall()
    return [_row(r) for r in rows]


def get_by_reference(reference_id, owner):
    if not owner:
        return None
    with connect() as conn:
        row = conn.execute("SELECT * FROM wage_cases WHERE reference_id = ? AND owner = ?",
                           (reference_id, owner)).fetchone()
    return _row(row) if row else None


def _row(row):
    out = dict(row)
    out["followup_log"] = json.loads(out.get("followup_log") or "[]")
    out["actions_taken"] = json.loads(out.get("actions_taken") or "[]")
    out["wage_unit"] = out.get("wage_unit") or "day"          # rows saved before the column: a daily wage
    out["dispute_scope"] = out.get("dispute_scope") or "day"
    if out.get("wage_amount") is None:
        out["wage_amount"] = out.get("rate")
    return out


def revise_case(session_id, case, case_json, case_hash):
    """The worker edited the numbers on the result card: the case is recalculated and sealed again.
    The new record's transcript holds every edit (field, old, new) and the hash it replaces."""
    with connect() as conn:
        conn.execute(
            """UPDATE wage_cases SET days = ?, rate = ?, advance = ?, payments = ?, expected = ?, received = ?,
                   outstanding = ?, payment_request = NULL, escalation_draft = NULL, sent_at = NULL,
                   case_json = ?, case_hash = ?, wage_unit = ?, wage_amount = ?, dispute_scope = ?, dispute_month = ?
               WHERE session_id = ?""",
            (case["days"], case["rate"], case["advance"], case["payments"], case["expected"], case["received"],
             case["outstanding"], case_json, case_hash, case.get("wage_unit") or "day",
             case.get("wage_amount", case["rate"]), case.get("dispute_scope") or "day", case.get("dispute_month"),
             session_id))


def set_escalation(session_id, draft):
    with connect() as conn:
        conn.execute("UPDATE wage_cases SET escalation_draft = ? WHERE session_id = ?", (draft, session_id))


def mark_sent(session_id, at=None):
    """The worker tapped Send: store when. Returns the stored time, or None if there is no case."""
    at = at or now_iso()
    with connect() as conn:
        cur = conn.execute("UPDATE wage_cases SET sent_at = ? WHERE session_id = ?", (at, session_id))
    return at if cur.rowcount else None


def add_followup(session_id, entry, commitment_date=None):
    case = get_case(session_id)
    if not case:
        return None
    log = case["followup_log"] + [entry]
    with connect() as conn:
        conn.execute("UPDATE wage_cases SET followup_log = ?, commitment_date = COALESCE(?, commitment_date) "
                     "WHERE session_id = ?", (json.dumps(log, ensure_ascii=False), commitment_date, session_id))
    return get_case(session_id)


def delete_case(session_id):
    """Hard delete: the row is gone. Returns True if a row was deleted."""
    with connect() as conn:
        cur = conn.execute("DELETE FROM wage_cases WHERE session_id = ?", (session_id,))
    return cur.rowcount > 0


def get_case(session_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM wage_cases WHERE session_id = ?", (session_id,)).fetchone()
    if not row:
        return None
    return _row(row)


def get_by_reference_public(reference_id):
    """Read-only, for /verify: the case with this reference, whoever saved it. The page decides what to show."""
    with connect() as conn:
        row = conn.execute("SELECT * FROM wage_cases WHERE reference_id = ?", (reference_id,)).fetchone()
    return _row(row) if row else None
