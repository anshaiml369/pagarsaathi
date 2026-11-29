"""Amount-role classifier (Phase 67): a trained model that reads the words around one number and
says what kind of number it is (regular_days, overtime_hours, daily_rate, weekly_rate,
overtime_rate_per_hour, advance, payment, ...).

It is a multinomial logistic regression over context features, trained by
scripts/train_amount_model.py (scikit-learn, offline). The weights are exported to
models/amount_role.json and scored here in plain Python, so the app needs no ML library at run time.

How it is used: a second opinion on the agent's record_fact. When the model is confident a number
is of a different kind (e.g. the agent filed "₹500 har ghante" as daily_rate and the model says
overtime_rate_per_hour), the tool result carries a hint and the agent re-checks. It never stores
or changes a fact by itself. See models/amount_role_eval.md for what it was trained on and how well
it does; most of its training data is synthetic, which is stated there.
"""
import json
import math
import os
import re
import unicodedata

from hinglish_numbers import amount_groups

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "amount_role.json")
HINT_MIN_P = 0.85
# kinds whose confusion changes the money (a rate type, or days vs hours); others are not hinted
GROUPS = {"daily_rate": "rate", "weekly_rate": "rate", "monthly_rate": "rate", "overtime_rate_per_hour": "rate",
          "regular_days": "count", "overtime_days": "count", "overtime_hours": "count", "days_per_week": "count",
          "advance": "money", "payment": "money", "deduction": "money", "bonus": "money"}
_MODEL = None


def _norm(text):
    return unicodedata.normalize("NFC", str(text or "").lower())


def _bucket(v):
    v = abs(v)
    return "lt8" if v < 8 else "lt32" if v < 32 else "lt100" if v < 100 else "lt1k" if v < 1000 else \
        "lt10k" if v < 10_000 else "lt100k" if v < 100_000 else "big"


def _locate(t, v, index):
    """Character position of the number in the text (digits, else the index-th number word)."""
    digits = [m.start() for m in re.finditer(r"\d[\d,]*", t) if int(m.group().replace(",", "") or 0) == round(v)]
    if digits:
        return digits[0]
    words = re.findall(r"\w+", t)
    return min(len(t), t.find(words[min(len(words) - 1, index or 0)]) if words else 0)


def features(text, value=None, index=None):
    """Feature strings for one number in `text`: the words right before/after it (position-tagged),
    character trigrams of those words (spelling and script variants), the sentence's words, and the
    number's size. The same function is used for training and scoring."""
    groups = amount_groups(_norm(text))
    if not groups:
        return []
    if index is None:
        index = next((i for i, g in enumerate(groups) if value is not None and round(g[0]) == round(value)), 0)
    v, before, after = groups[min(index, len(groups) - 1)]
    feats = [f"mag={_bucket(v)}"]
    for i, w in enumerate(reversed(before[-2:])):
        feats.append(f"b{i}={w}")
    for i, w in enumerate(after[:2]):
        feats.append(f"a{i}={w}")
    near = " ".join(list(before[-2:]) + ["#"] + list(after[:2]))
    padded = f" {near} "
    feats += [f"c3={padded[i:i + 3]}" for i in range(len(padded) - 2)]
    # a wider window, still local to this number: a sentence with several numbers gives each its own
    # context (sentence-wide words made every number in an overtime sentence look like overtime)
    t = _norm(text)
    pos = _locate(t, v, index)
    left = re.findall(r"\w+", re.sub(r"[\d,₹]+", " ", t[max(0, pos - 40):pos]))[-4:]
    right = re.findall(r"\w+", re.sub(r"[\d,₹]+", " ", t[pos:pos + 40]))[:4]
    feats += [f"l={w}" for w in left] + [f"r={w}" for w in right]
    return feats


def _load():
    global _MODEL
    if _MODEL is None:
        try:
            with open(MODEL_PATH, encoding="utf-8") as f:
                _MODEL = json.load(f)
        except (OSError, ValueError):
            _MODEL = {}
    return _MODEL


def available():
    return bool(_load().get("classes"))


def predict(text, value=None, index=None):
    """(label, probability) or (None, 0.0) when there is no model or no number."""
    m = _load()
    if not m.get("classes"):
        return None, 0.0
    feats = features(text, value, index)
    if not feats:
        return None, 0.0
    vocab, coef, bias = m["vocab"], m["coef"], m["intercept"]
    counts = {}
    for f in feats:
        j = vocab.get(f)
        if j is not None:
            counts[j] = counts.get(j, 0) + 1
    norm = math.sqrt(sum(x * x for x in counts.values())) or 1.0
    scores = []
    for k in range(len(m["classes"])):
        row = coef[k]
        scores.append(bias[k] + sum(row.get(str(j), 0.0) * x / norm for j, x in counts.items()))
    top = max(scores)
    exps = [math.exp(s - top) for s in scores]
    total = sum(exps)
    best = max(range(len(scores)), key=lambda k: scores[k])
    return m["classes"][best], exps[best] / total


def second_opinion(quote, value, kind):
    """A hint for the agent when the model confidently disagrees within the same group of kinds."""
    label, p = predict(quote, value)
    if not label or label == kind or p < HINT_MIN_P or GROUPS.get(label) != GROUPS.get(kind):
        return None
    return {"model_reads_as": label, "probability": round(p, 2),
            "note": "a trained classifier reads these words as a different kind; re-check the worker's words"}
