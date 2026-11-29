"""Review queue for failures (Phase 67): rejected tool calls, agent fallbacks, repeated questions,
voice-off turns. One JSON line per event, with NO worker words and no names: only what failed,
which tool or kind, the language and the reason. A person reviews the queue; nothing here trains
or changes the agent automatically (see scripts/train_amount_model.py for the approved-data path).
"""
import json
import os
import threading
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_LOCK = threading.Lock()
ALLOWED = {"tool", "kind", "error", "language", "reason", "state", "source", "path"}


def path():
    return os.getenv("FEEDBACK_PATH") or os.path.join(BASE_DIR, "eval", "feedback", "queue.jsonl")


def record(event, **detail):
    row = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": event,
           **{k: (str(v)[:160] if v is not None else None) for k, v in detail.items() if k in ALLOWED}}
    try:
        with _LOCK:
            os.makedirs(os.path.dirname(path()), exist_ok=True)
            with open(path(), "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass                                   # the queue is best-effort; a turn never fails because of it
    return row


def read():
    try:
        with open(path(), encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    except OSError:
        return []
