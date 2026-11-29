"""Train and evaluate the amount-role classifier (amount_model.py). Offline, reproducible (seed 7).

    python3 scripts/train_amount_model.py            # build data, train, evaluate, export
    python3 scripts/train_amount_model.py --no-export

DATA (stated honestly in models/amount_role_eval.md):
- SYNTHETIC: sentences generated here from templates in Hinglish, Hindi (Devanagari), English,
  Marathi and Gujarati. They are not real worker speech. Split by TEMPLATE (a template's sentences
  are all in train, or all in validation, or all in test), so the test never sees a sentence
  pattern it was trained on.
- CORPUS: test_corpus.json + test_corpus_holdout.json turns, labelled automatically by matching a
  number to that case's expected days / rate / advance / payments. These are hand-written test
  dialogues by the project team, not field recordings. Used ONLY for testing, never training.
- TRANSCRIPT: the 7 worker lines of the failed overtime conversation, labelled by hand. Test only.
- APPROVED: data/amount_roles/approved.jsonl, examples a person reviewed and approved (empty at
  first). Added to training only when present; nothing from users is trained on automatically.

MODELS compared on the validation split: multinomial naive Bayes, logistic regression, linear SVM,
and a small neural network (MLP, one hidden layer of 64). The exported model is the logistic
regression (pure-Python scoring at run time); the others are reported for comparison.
"""
import argparse
import json
import os
import random
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
from sklearn.feature_extraction import DictVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score  # noqa: E402
from sklearn.naive_bayes import MultinomialNB  # noqa: E402
from sklearn.neural_network import MLPClassifier  # noqa: E402
from sklearn.preprocessing import normalize  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

import amount_model  # noqa: E402
from hinglish_numbers import amount_groups  # noqa: E402

SEED = 7
DATA_DIR = os.path.join(ROOT, "data", "amount_roles")
MODEL_DIR = os.path.join(ROOT, "models")

# {N} is the labelled number; {M} another number (unlabelled filler). Each tuple: (label, template).
T = [
    ("regular_days", "maine {N} din kaam kiya"), ("regular_days", "is hafte {N} din kaam kiya"),
    ("regular_days", "मैंने {N} दिन काम किया"), ("regular_days", "पिछले महीने {N} दिन मजदूरी की"),
    ("regular_days", "I worked {N} days"), ("regular_days", "{N} days of work this month"),
    ("regular_days", "मी {N} दिवस काम केलं"), ("regular_days", "મેં {N} દિવસ કામ કર્યું"),
    ("regular_days", "kul {N} din ki dihadi baaki hai"), ("regular_days", "{N} din site par gaya"),
    ("overtime_days", "{N} din overtime kiya"), ("overtime_days", "{N} रोज़ ओवरटाइम पर रुका"),
    ("overtime_days", "{N} दिन ओवरटाइम किया"), ("overtime_days", "overtime on {N} days"),
    ("overtime_days", "{N} din extra time ruka"), ("overtime_days", "{N} दिवस ओव्हरटाइम केला"),
    ("overtime_days", "{N} દિવસ ઓવરટાઇમ કર્યો"), ("overtime_days", "in {N} din mein overtime tha"),
    ("overtime_hours", "overtime mein kul {N} ghante kaam kiya"), ("overtime_hours", "ओवरटाइम के {N} घंटे बने"),
    ("overtime_hours", "{N} ghante overtime"), ("overtime_hours", "I did {N} hours of overtime"),
    ("overtime_hours", "{N} घंटे ज्यादा रुका"), ("overtime_hours", "{N} hours extra"),
    ("overtime_hours", "{N} तास ओव्हरटाइम"), ("overtime_hours", "{N} કલાક ઓવરટાઇમ"),
    ("overtime_hours", "ek din {N} ghante overtime"), ("overtime_hours", "total {N} ghante extra kaam"),
    ("daily_rate", "roz {N} milte the"), ("daily_rate", "{N} roz ki dihadi"), ("daily_rate", "रोज़ के {N} रुपये"),
    ("daily_rate", "{N} रुपये रोज"), ("daily_rate", "{N} per day"), ("daily_rate", "daily wage is {N}"),
    ("daily_rate", "रोजची मजुरी {N}"), ("daily_rate", "રોજના {N} રૂપિયા"), ("daily_rate", "ek din ke {N}"),
    ("daily_rate", "dihadi {N} tay hui thi"),
    ("weekly_rate", "hafte ka {N} dete hain"), ("weekly_rate", "हर सप्ताह {N} की पगार"),
    ("weekly_rate", "हफ़्ते के {N} रुपये"), ("weekly_rate", "{N} per week"), ("weekly_rate", "my weekly salary is {N}"),
    ("weekly_rate", "har hafte {N} milte hain"), ("weekly_rate", "आठवड्याला {N} रुपये"),
    ("weekly_rate", "અઠવાડિયે {N} રૂપિયા"), ("weekly_rate", "ek hafte ke {N} tay the"),
    ("monthly_rate", "mahine ke {N} tay the"), ("monthly_rate", "महीने का {N} वेतन"), ("monthly_rate", "{N} per month"),
    ("monthly_rate", "monthly salary {N}"), ("monthly_rate", "pagar {N} mahina"), ("monthly_rate", "महिन्याला {N} रुपये"),
    ("monthly_rate", "મહિને {N} રૂપિયા"), ("monthly_rate", "har mahine {N} milna tha"),
    ("overtime_rate_per_hour", "overtime ke liye ₹{N} har ghante"), ("overtime_rate_per_hour", "OT का रेट {N} रुपये घंटा"),
    ("overtime_rate_per_hour", "extra ghante ka {N} lagta hai"), ("overtime_rate_per_hour", "{N} rupaye ghanta overtime"),
    ("overtime_rate_per_hour", "overtime is {N} per hour"), ("overtime_rate_per_hour", "{N} an hour for extra hours"),
    ("overtime_rate_per_hour", "एक घंटे का {N}"), ("overtime_rate_per_hour", "तासाला {N} रुपये"),
    ("overtime_rate_per_hour", "કલાકના {N} રૂપિયા"), ("overtime_rate_per_hour", "ghante ke {N} milte"),
    ("days_per_week", "har hafte {N} din"), ("days_per_week", "hafte mein {N} din jaata tha"),
    ("days_per_week", "हफ्ते में {N} दिन"), ("days_per_week", "{N} days a week"), ("days_per_week", "7 din mein se {N} din"),
    ("days_per_week", "आठवड्यात {N} दिवस"), ("days_per_week", "દર અઠવાડિયે {N} દિવસ"),
    ("advance", "{N} advance liya tha"), ("advance", "ठेकेदार से {N} पहले ही ले लिए"), ("advance", "{N} एडवांस लिया"),
    ("advance", "took an advance of {N}"), ("advance", "{N} ka advance kata"), ("advance", "{N} उचल घेतली"),
    ("advance", "{N} એડવાન્સ લીધા"), ("advance", "thekedar se {N} udhaar liye jo mazdoori se kate"),
    ("payment", "{N} mile"), ("payment", "हाथ में {N} आए"), ("payment", "अब तक {N} रुपये मिले"),
    ("payment", "I received {N}"), ("payment", "he paid me {N}"), ("payment", "{N} मिळाले"), ("payment", "{N} મળ્યા"),
    ("payment", "{N} upi pe aaye"), ("payment", "abhi tak {N} diye hain"),
    ("deduction", "khane ke {N} kaate"), ("deduction", "{N} की कटौती हुई"), ("deduction", "{N} deducted for tools"),
    ("deduction", "{N} jurmana laga"), ("deduction", "{N} कपात झाली"), ("deduction", "room ke {N} kat gaye"),
    ("bonus", "{N} bonus bola tha"), ("bonus", "{N} इनाम मिलना था"), ("bonus", "a bonus of {N}"),
    ("bonus", "diwali ka {N} bonus"), ("bonus", "{N} extra dene ka wada"),
]
RANGES = {"regular_days": (1, 30), "overtime_days": (1, 6), "overtime_hours": (2, 40), "daily_rate": (300, 1200),
          "weekly_rate": (2000, 9000), "monthly_rate": (8000, 30000), "overtime_rate_per_hour": (50, 600),
          "days_per_week": (3, 7), "advance": (500, 10000), "payment": (500, 90000), "deduction": (50, 2000),
          "bonus": (500, 5000)}
PREFIX = ["", "haan, ", "ji ", "dekhiye ", "sahab, ", "हाँ, ", "बोला ना, ", "actually ", "aur ", "toh "]
SUFFIX = ["", " tha", " hai", ".", " ji", " bas", " सही है", " samjhe?", " na"]


def _round_amount(label, n):
    return n if n < 100 else int(round(n / 50.0) * 50)


def synthetic(rng, per_template=40):
    rows = []
    for tid, (label, tpl) in enumerate(T):
        lo, hi = RANGES[label]
        seen = set()
        for _ in range(per_template * 3):
            n = _round_amount(label, rng.randint(lo, hi))
            text = rng.choice(PREFIX) + tpl.format(N=f"{n:,}" if n >= 1000 and rng.random() < 0.4 else n) + rng.choice(SUFFIX)
            if text in seen:
                continue
            seen.add(text)
            rows.append({"text": text, "value": n, "label": label, "template": tid, "source": "synthetic"})
            if len(seen) >= per_template:
                break
    return rows


def corpus_rows():
    """Auto-labelled corpus numbers: a number equal to exactly one of the case's expected values."""
    rows = []
    for name in ("test_corpus.json", "test_corpus_holdout.json"):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            cases = json.load(f)
        for case in cases:
            exp = case.get("expected_canonical") or {}
            slot_label = {"days": "regular_days", "rate": "daily_rate", "advance": "advance", "payments": "payment"}
            for turn in case.get("turns", []):
                for i, (v, before, after) in enumerate(amount_groups(turn.lower())):
                    hits = [s for s in slot_label if exp.get(s) == v and v]
                    if len(hits) != 1:
                        continue
                    # a day count must sit next to a day word, and be a stated count (not a derived one)
                    if hits[0] == "days" and not set(after[:1]) & {"din", "दिन", "days", "day", "दिवस", "દિવસ"}:
                        continue
                    rows.append({"text": turn, "value": v, "index": i, "label": slot_label[hits[0]],
                                 "source": f"corpus:{case['id']}"})
    uniq = {}
    for r in rows:
        uniq.setdefault((r["text"], r["value"]), r)
    return list(uniq.values())


TRANSCRIPT = [
    ("इस हफ्ते मैंने चार दिन काम किया। और 2 दिन का overtime किया।", 4, "regular_days"),
    ("इस हफ्ते मैंने चार दिन काम किया। और 2 दिन का overtime किया।", 2, "overtime_days"),
    ("over time के लिए ₹500 हर घंटे", 500, "overtime_rate_per_hour"),
    ("Overtime में मैंने कुल 7 घंटे काम किए।", 7, "overtime_hours"),
    ("हाँ, मैंने बीच में कुछ 3,000 रुपये लिए थे उनसे।", 3000, "advance"),
    ("कहा ना, ₹3,000 मिले।", 3000, "payment"),
    ("₹500 प्रति घंटे के हिसाब से मैंने 2 दिन overtime किया था... हफ्ते का कुछ ₹5,000 वो लोग मुझे देते हैं।", 500,
     "overtime_rate_per_hour"),
    ("₹500 प्रति घंटे के हिसाब से मैंने 2 दिन overtime किया था... हफ्ते का कुछ ₹5,000 वो लोग मुझे देते हैं।", 2,
     "overtime_days"),
    ("₹500 प्रति घंटे के हिसाब से मैंने 2 दिन overtime किया था... हफ्ते का कुछ ₹5,000 वो लोग मुझे देते हैं।", 5000,
     "weekly_rate"),
]


def approved_rows():
    p = os.path.join(DATA_DIR, "approved.jsonl")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [dict(json.loads(line), source="approved") for line in f if line.strip()]


def featurize(rows):
    return [Counter(amount_model.features(r["text"], r["value"], r.get("index"))) for r in rows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()
    rng = random.Random(SEED)
    syn = synthetic(rng)
    # split by template, stratified by label: per label, ~70% templates train, ~15% val, ~15% test
    by_label = {}
    for tid, (label, _) in enumerate(T):
        by_label.setdefault(label, []).append(tid)
    split = {}
    for label, tids in by_label.items():
        rng.shuffle(tids)
        n = len(tids)
        n_test = max(1, round(n * 0.15))
        n_val = max(1, round(n * 0.15))
        for i, tid in enumerate(tids):
            split[tid] = "test" if i < n_test else "val" if i < n_test + n_val else "train"
    train = [r for r in syn if split[r["template"]] == "train"] + approved_rows()
    val = [r for r in syn if split[r["template"]] == "val"]
    test = [r for r in syn if split[r["template"]] == "test"]
    corpus = corpus_rows()
    transcript = [{"text": t, "value": v, "label": label, "source": "transcript"} for t, v, label in TRANSCRIPT]
    # leakage check: no test / corpus / transcript sentence appears in training
    train_texts = {r["text"] for r in train}
    leaks = sum(r["text"] in train_texts for r in test + corpus + transcript)

    os.makedirs(DATA_DIR, exist_ok=True)
    for name, rows in (("synthetic_train", train), ("synthetic_val", val), ("synthetic_test", test),
                       ("corpus_test", corpus), ("transcript_test", transcript)):
        with open(os.path.join(DATA_DIR, f"{name}.jsonl"), "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    dv = DictVectorizer()
    Xtr = normalize(dv.fit_transform(featurize(train)))
    ytr = [r["label"] for r in train]
    sets = {"synthetic_val": val, "synthetic_test": test, "corpus_test": corpus, "transcript_test": transcript}
    X = {k: normalize(dv.transform(featurize(v))) for k, v in sets.items()}
    y = {k: [r["label"] for r in v] for k, v in sets.items()}

    models = {
        "naive_bayes": MultinomialNB(alpha=0.3),
        "logistic_regression": LogisticRegression(C=8.0, max_iter=3000),
        "linear_svm": LinearSVC(C=1.0),
        "mlp_64": MLPClassifier(hidden_layer_sizes=(64,), max_iter=400, random_state=SEED),
    }
    report = {"data": {"train": len(train), "val": len(val), "test": len(test), "corpus_test": len(corpus),
                       "transcript_test": len(transcript), "approved_in_train": len(approved_rows()),
                       "templates": len(T), "leaks": leaks, "classes": sorted(set(ytr)),
                       "train_label_counts": dict(Counter(ytr)), "corpus_label_counts": dict(Counter(y["corpus_test"]))},
              "models": {}}
    for name, model in models.items():
        model.fit(Xtr, ytr)
        res = {}
        for k in sets:
            pred = model.predict(X[k])
            res[k] = {"accuracy": round(accuracy_score(y[k], pred), 3),
                      "macro_f1": round(f1_score(y[k], pred, average="macro", zero_division=0), 3)}
        report["models"][name] = res
        print(f"{name:20s} " + "  ".join(f"{k}: acc {v['accuracy']:.3f} f1 {v['macro_f1']:.3f}" for k, v in res.items()))

    lr = models["logistic_regression"]
    labels = list(lr.classes_)
    for k in ("synthetic_test", "corpus_test", "transcript_test"):
        pred = lr.predict(X[k])
        present = sorted(set(y[k]) | set(pred))
        report[f"lr_{k}_report"] = classification_report(y[k], pred, labels=present, zero_division=0, output_dict=True)
        report[f"lr_{k}_confusion"] = {"labels": present,
                                       "matrix": confusion_matrix(y[k], pred, labels=present).tolist()}
    report["lr_transcript_predictions"] = [
        {"text": r["text"][:60], "value": r["value"], "gold": r["label"], "pred": p}
        for r, p in zip(transcript, lr.predict(X["transcript_test"]))]
    # calibration: of the corpus predictions with p >= 0.85 (the hint threshold), how many are right?
    proba = lr.predict_proba(X["corpus_test"])
    conf = [(labels[int(np.argmax(p))], float(np.max(p)), g) for p, g in zip(proba, y["corpus_test"])]
    hi = [c for c in conf if c[1] >= amount_model.HINT_MIN_P]
    report["lr_corpus_confident"] = {"n": len(hi), "share": round(len(hi) / max(1, len(conf)), 3),
                                     "accuracy": round(sum(p == g for p, _, g in hi) / max(1, len(hi)), 3)}
    os.makedirs(MODEL_DIR, exist_ok=True)
    with open(os.path.join(MODEL_DIR, "amount_role_eval.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    if not args.no_export:
        vocab = {f: int(j) for f, j in dv.vocabulary_.items()}
        coef = [{str(j): round(float(w), 4) for j, w in enumerate(row) if abs(w) >= 1e-3} for row in lr.coef_]
        with open(amount_model.MODEL_PATH, "w", encoding="utf-8") as f:
            json.dump({"classes": labels, "vocab": vocab, "coef": coef,
                       "intercept": [round(float(b), 4) for b in lr.intercept_], "seed": SEED,
                       "trained_on": f"{len(train)} synthetic template sentences (+{len(approved_rows())} approved)"},
                      f, ensure_ascii=False)
    print(json.dumps(report["data"], ensure_ascii=False))
    print("transcript:", [(p["value"], p["gold"], p["pred"]) for p in report["lr_transcript_predictions"]])
    print("confident corpus predictions:", report["lr_corpus_confident"])


if __name__ == "__main__":
    main()
