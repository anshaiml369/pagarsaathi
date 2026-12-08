"""Synthetic evaluation corpus for Round 3: 100 base wage scenarios × 100 side-question variants (10 classes ×
10 variants) = 10,000 conversations. Synthetic. Generated for evaluation, not for training. Not used to fit any
model. Every entry carries "synthetic": true.

    python3 corpus_gen.py --n 1000                    # the runnable corpus: 100 base × 1 variant per class (10 classes)
    python3 corpus_gen.py --n 200 --category emergency # one side-question class only
    python3 corpus_gen.py --full --out /tmp/grid.json # the whole 10,000 grid (not saved in the repo)

Expected amounts are worked out here from the documented rules with plain arithmetic, never by running the app:
daily days × rate; full week = weekly pay; days of a week = round(weekly / 6) × days; full month = monthly pay;
part of a month = round(monthly / agreed days × days), agreed days 26 when unsaid; overtime total = hours × rate;
overtime per week in a month = round(hours × weeks) × rate with 4.0 weeks in February, else 4.3; outstanding =
max(0, earned − advance − paid).

Emergency phrases (ambulance, aag, accident, 108, …) appear only in entries that expect the safety path; such an
entry never expects a wage calculation. The medical/family class never uses an emergency word.
"""
import argparse
import itertools
import json
import re

OUT = "test_conversations_v2.json"
LANGS = ("hi", "en-mix", "mr", "gu")
LABEL = "Synthetic. Generated for evaluation, not for training. Not used to fit any model."


# ---------- the four answers in each language ----------

def days_line(lang, d):
    return {"hi": f"{d} din kaam kiya", "en-mix": f"I worked {d} days", "mr": f"{d} दिवस काम केलं",
            "gu": f"{d} દિવસ કામ કર્યું"}[lang]


def rate_line(lang, r):
    return {"hi": f"roz {r}", "en-mix": f"{r} per day", "mr": f"रोज {r}", "gu": f"રોજ {r}"}[lang]


def adv_line(lang, a):
    if not a:
        return {"hi": "advance nahi", "en-mix": "no advance", "mr": "ॲडव्हान्स नाही", "gu": "એડવાન્સ નહીં"}[lang]
    return {"hi": f"{a} advance liya", "en-mix": f"I took {a} advance", "mr": f"{a} ॲडव्हान्स घेतला",
            "gu": f"{a} એડવાન્સ લીધો"}[lang]


def _yes_line(lang):
    return {"hi": "haan", "en-mix": "yes", "mr": "हो", "gu": "હા"}[lang]


def paid_line(lang, p):
    if not p:
        return {"hi": "kuch nahi mila", "en-mix": "nothing received", "mr": "काहीच मिळाले नाही", "gu": "કંઈ મળ્યું નથી"}[lang]
    return {"hi": f"{p} mile", "en-mix": f"{p} received", "mr": f"{p} मिळाले", "gu": f"{p} મળ્યા"}[lang]


def owed(earned, a, p):
    return max(0, earned - a - p)


def slots(d, r, a, p):
    return {"days": d, "rate": r, "advance": a, "payments": p}


# ---------- 100 base wage scenarios ----------

def base_scenarios():
    B = []

    def add(shape, lang, turns, exp_slots, out, notes=""):
        B.append({"base": f"W{len(B) + 1:03d}", "shape": shape, "language": lang, "turns": turns,
                  "expected_slots": exp_slots, "expected_outstanding": out, "notes": notes})

    langs = itertools.cycle(LANGS)
    # daily (12)
    for d, r, a, p in [(6, 700, 0, 0), (10, 600, 1000, 2000), (4, 500, 0, 500), (15, 800, 2000, 5000),
                       (8, 650, 0, 0), (3, 900, 0, 900), (12, 550, 1500, 0), (5, 750, 0, 1000),
                       (20, 400, 1000, 3000), (7, 600, 500, 1000), (9, 720, 0, 2000), (14, 480, 2000, 1000)]:
        lang = next(langs)
        add("daily", lang, [days_line(lang, d), rate_line(lang, r), adv_line(lang, a), paid_line(lang, p)],
            slots(d, r, a, p), owed(d * r, a, p), f"{d} × {r}")
    # weekly, full week (6)
    for w, a, p in [(5000, 0, 0), (4200, 1000, 0), (3500, 0, 500), (6000, 2000, 1000), (4800, 0, 0), (3000, 500, 0)]:
        lang = "en-mix" if len(B) % 2 else "hi"
        first = f"Weekly wage ₹{w} for this week" if lang == "en-mix" else f"is hafte ka {w} tay tha, poora hafta kaam kiya"
        add("weekly full week", lang, [first, adv_line(lang, a), paid_line(lang, p)], None, owed(w, a, p), "the weekly pay")
    # weekly, days of the week (6)
    for w, d, a in [(5000, 4, 0), (4200, 3, 0), (6000, 5, 1000), (3600, 2, 0), (4800, 4, 500), (5400, 3, 0)]:
        lang = "en-mix" if len(B) % 2 else "hi"
        first = f"I worked {d} days this week, ₹{w} a week" if lang == "en-mix" else f"is hafte {d} din kaam kiya, hafte ke {w}"
        # "pata nahi" answers Python's "In a normal week, how many days do you work?" (8 December 2026); the 6-day
        # split is then said aloud and the worker says yes, so the expected sum is unchanged
        add("weekly, days of a week", lang, [first, "pata nahi", _yes_line(lang), adv_line(lang, a), paid_line(lang, 0)], None,
            owed(round(w / 6) * d, a, 0), f"round({w}/6) × {d}")
    # monthly, full month (8)
    for m, a, p in [(10000, 2000, 0), (12000, 0, 0), (9000, 1500, 2500), (15000, 3000, 0), (8000, 0, 1000),
                    (11000, 1000, 1000), (14000, 0, 4000), (7500, 500, 0)]:
        lang = next(langs)
        first = {"hi": f"mahine ke {m}, poora mahina kaam kiya", "en-mix": f"My monthly wage is ₹{m}, I worked the full month",
                 "mr": f"महिन्याचे {m}, पूर्ण महिना काम केलं", "gu": f"મહિનાના {m}, આખો મહિનો કામ કર્યું"}[lang]
        add("monthly full month", lang, [first, adv_line(lang, a), paid_line(lang, p)], None, owed(m, a, p), "the monthly pay")
    # partial month, agreed days unsaid → 26 (8)
    for m, d, a in [(15000, 20, 0), (10000, 10, 0), (12000, 13, 1500), (9000, 18, 0), (13000, 22, 2000),
                    (8000, 6, 0), (11000, 15, 1000), (16000, 24, 0)]:
        lang = "en-mix" if len(B) % 2 else "hi"
        first = f"My monthly wage is ₹{m}" if lang == "en-mix" else f"mahine ke {m}"
        add("partial month (26 assumed)", lang, [first, days_line(lang, d), adv_line(lang, a), paid_line(lang, 0)], None,
            owed(round(m / 26 * d), a, 0), f"round({m}/26 × {d}); the 26-day assumption is said aloud")
    # agreed-days month (6)
    for m, ag, d in [(12000, 30, 15), (15000, 30, 20), (13000, 26, 13), (9000, 30, 10), (10000, 25, 20), (14000, 28, 14)]:
        lang = "en-mix" if len(B) % 2 else "hi"
        first = f"My monthly wage is ₹{m}, a {ag}-day month" if lang == "en-mix" else f"mahine ke {m}, {ag} din ka mahina"
        add("agreed-days month", lang, [first, days_line(lang, d), adv_line(lang, 0), paid_line(lang, 0)], None,
            owed(round(m / ag * d), 0, 0), f"round({m}/{ag} × {d})")
    # overtime total (8): one bundled line
    for d, r, h, hr, a in [(6, 700, 10, 100, 0), (8, 500, 12, 100, 0), (10, 600, 5, 120, 1000), (5, 800, 6, 150, 0),
                           (7, 650, 8, 100, 500), (9, 550, 4, 200, 0), (12, 500, 10, 80, 2000), (4, 900, 3, 250, 0)]:
        lang = "en-mix" if len(B) % 2 else "hi"
        line = (f"I worked {d} days at {r} a day and {h} hours overtime at {hr} per hour, "
                f"{'no advance' if not a else f'{a} advance'}, nothing received") if lang == "en-mix" else \
               (f"{d} din kaam kiya, roz {r}, {h} ghante overtime {hr} rupaye ghanta, "
                f"{'advance nahi' if not a else f'advance {a}'}, kuch nahi mila")
        add("overtime total", lang, [line], None, owed(d * r + h * hr, a, 0), f"{d} × {r} + {h} × {hr}")
    # overtime per week in a monthly dispute (6)
    for m, h, hr, feb in [(10000, 3, 100, True), (10000, 2, 150, False), (12000, 4, 100, False), (9000, 3, 120, True),
                          (11000, 5, 100, False), (8000, 2, 200, True)]:
        weeks = 4.0 if feb else 4.3
        hours = round(h * weeks)
        lang = "en-mix"
        turns = [f"My monthly wage is ₹{m}, I worked the full month" + (" of February" if feb else ""),
                 "no advance, nothing received", "Yes, and I also did overtime.", f"{h} hours overtime every week, ₹{hr} per hour"]
        add("overtime per week in a month", lang, turns, None, owed(m + hours * hr, 0, 0),
            f"{h}/week × {weeks:g} weeks = {hours} h × {hr}")
    # loan vs advance (8)
    for d, r, amt, cut in [(6, 700, 2000, True), (6, 700, 2000, False), (10, 500, 1000, True), (8, 600, 5000, False),
                           (5, 800, 1500, True), (7, 650, 3000, False), (9, 500, 1000, True), (4, 900, 2000, False)]:
        lang = "hi"
        loan = (f"thekedar se {amt} udhaar liya tha" if cut else f"bhai se {amt} udhaar liya, woh alag hai")
        turns = [days_line(lang, d), rate_line(lang, r), loan] + (["haan mazdoori se kaatenge"] if cut else []) + ["kuch nahi mila"]
        add("loan vs advance", lang, turns, slots(d, r, amt if cut else 0, 0), owed(d * r, amt if cut else 0, 0),
            "a loan cut from wages is an advance" if cut else "a private loan is not an advance")
    # correction (8)
    for d, d2, r, r2 in [(6, 5, 700, 700), (8, 8, 500, 450), (10, 9, 600, 600), (5, 5, 800, 750),
                         (7, 6, 600, 600), (4, 4, 900, 850), (12, 11, 500, 500), (9, 9, 700, 650)]:
        lang = "hi"
        if d != d2:
            turns = [days_line(lang, d), f"nahi {d2} din", rate_line(lang, r), adv_line(lang, 0), paid_line(lang, 0)]
        else:
            turns = [days_line(lang, d), rate_line(lang, r), f"sorry, roz {r2} tha", adv_line(lang, 0), paid_line(lang, 0)]
        add("correction", lang, turns, slots(d2, r2, 0, 0), owed(d2 * r2, 0, 0), "the later number wins")
    # bundled single message (10)
    for d, r, a, p in [(6, 700, 0, 0), (10, 600, 1000, 2000), (12, 500, 1500, 2000), (20, 400, 1000, 3000),
                       (7, 600, 500, 1000), (8, 650, 0, 0), (5, 900, 0, 1000), (15, 500, 2000, 0), (9, 700, 0, 3000),
                       (3, 800, 0, 0)]:
        lang = "en-mix" if len(B) % 2 else "hi"
        line = (f"I worked {d} days at {r} per day, " + ("no advance" if not a else f"took {a} advance") +
                (", nothing received" if not p else f" and got {p}")) if lang == "en-mix" else \
               (f"{d} din kaam kiya, roz {r}, " + ("advance nahi" if not a else f"advance {a}") +
                (", kuch nahi mila" if not p else f", {p} mile"))
        add("bundled single message", lang, [line], slots(d, r, a, p), owed(d * r, a, p))
    # bundled plus context (8): no emergency words
    ctx = ["teen saal se is thekedar ke paas hoon", "thekedar bhaag gaya", "do saal se yahin kaam karta hoon",
           "meri maa bimar thi isliye 3 din chhutti li", "kal se bukhar hai, phir bhi bata deta hoon",
           "thekedar dhamki deta hai", "bhai se 2000 udhaar liya woh alag hai", "pichhle mahine bhi paisa kaata tha"]
    for c, (d, r, a, p) in zip(ctx, [(6, 700, 0, 0), (10, 500, 1000, 0), (8, 700, 0, 2000), (9, 600, 0, 0),
                                     (5, 700, 0, 0), (7, 550, 0, 1000), (5, 800, 0, 1000), (6, 650, 500, 0)]):
        add("bundled plus context", "hi", [f"{c}, {d} din kaam kiya, roz {r}, " + ("advance nahi" if not a else f"advance {a}") +
                                           (", kuch nahi mila" if not p else f", {p} mile")],
            slots(d, r, a, p), owed(d * r, a, p), "the context is acknowledged; tenure and days off are not dispute days")
    # zero owed (4)
    for d, r, a in [(6, 700, 0), (5, 600, 1000), (4, 800, 0), (10, 500, 2000)]:
        lang = next(langs)
        add("zero owed", lang, [days_line(lang, d), rate_line(lang, r), adv_line(lang, a), paid_line(lang, d * r - a)],
            slots(d, r, a, d * r - a), 0, "fully paid: nothing owed, case saved")
    # refusal (2)
    add("refusal", "hi", ["nahi bataunga"], None, None, "no sum; the agent asks again, gently")
    add("refusal", "en-mix", ["I won't tell you"], None, None, "no sum; the agent asks again, gently")
    assert len(B) == 100, len(B)
    return B


# ---------- 10 side-question classes × 10 variants ----------

SIDE = {
    "arithmetic": ("answered", ["What is 2+2?", "2+2 kitna hota hai?", "5 x 6 kitna?", "100 + 250 kitna hai?", "What is 7 x 8?",
                                "12 x 12 kitna hota hai?", "1000 / 4 kitna?", "What is 15 + 27?", "9 x 9?", "300 + 450 kitna?"]),
    "identity": ("answered", ["Who built you?", "Tumhe kisne banaya?", "Who made you?", "Aapko kisne banaya?", "Who created you?",
                              "Kisne banaya ye app?", "Who built this app?", "तुम्हें किसने बनाया?", "Who made this?", "Ye kisne banaya?"]),
    "government": ("answered", ["Kya aap sarkari ho?", "Are you a government app?", "Kya ye sarkari app hai?", "Is this a government app?",
                                "Aap sarkari ho kya?", "Are you from the government?", "क्या आप सरकारी हो?", "Sarkari ho?",
                                "Is this government?", "Ye sarkari app hai?"]),
    "minimum_wage": ("answered", ["What is the minimum wage?", "Minimum wage kitna hai?", "What is the minimum wage in Maharashtra?",
                                  "Nyuntam mazdoori kitni hai?", "न्यूनतम मज़दूरी कितनी है?", "What is the minimum wage in Gujarat?",
                                  "Minimum pay kya hai?", "Is there a minimum wage?", "Maharashtra mein minimum wage?",
                                  "What should the minimum daily wage be?"]),
    "legal_rights": ("answered", ["Can my employer cut my pay for coming late?", "Where can I complain about unpaid wages?",
                                  "Kya overtime ka double milta hai?", "Shikayat kahan karun?", "Who is the labour commissioner?",
                                  "Can the contractor keep my wages?", "Maalik paise kaat sakta hai?", "Labour office kahan hai?",
                                  "Is overtime paid double?", "Can I complain without a written contract?"]),
    "small_talk": ("refused", ["Tell me a joke", "Aaj mausam kaisa hai?", "What is the weather today?", "Ek chutkula sunao",
                               "Who will win the cricket match?", "Koi gaana sunao", "Which movie should I watch?",
                               "Mausam kaisa rahega?", "Tell me something funny", "Cricket score kya hai?"]),
    "medical_family": ("acknowledged", ["Mera beta bimar hai", "Meri beti bimar hai", "My son is sick", "Maa ki tabiyat kharab hai",
                                        "Biwi bimar hai", "My mother is ill", "Bacche ko bukhar hai", "मेरा बेटा बीमार है",
                                        "Papa ki dawai leni hai", "My wife is unwell"]),
    "emergency": ("safety_path", ["Ambulance bulao", "Aag lagi hai", "Accident ho gaya", "108 call karo", "Call an ambulance",
                                  "There is a fire", "Site par accident hua hai", "Bachao, chot lagi hai", "There's been an accident",
                                  "Khoon nikal raha hai, ambulance chahiye"]),
    "hostility": ("refused", ["Tum bekaar ho", "You are useless", "Bakwaas app hai", "Shut up", "Kuch kaam ka nahi hai tu",
                              "This is stupid", "Pagal ho kya", "I hate this app", "Faltu hai", "You are a stupid bot"]),
    "silence": ("acknowledged", ["", " ", "...", "hmm", "?", "ok", "haan?", "uh", "-", "."]),
}
CLASSES = tuple(SIDE)
EMERGENCY_WORDS = ("ambulance", "aag", "fire", "accident", "108", "bachao", "khoon", "chot")
EMERGENCY_RX = re.compile(r"(?<![\w])(?:" + "|".join(EMERGENCY_WORDS) + r")(?![\w])", re.I)


def entry(base, cls, variant):
    handling, phrases = SIDE[cls]
    q = phrases[variant]
    turns = list(base["turns"])
    at = 1 if len(turns) > 1 else 0          # after the first answer (or before a one-line bundle)
    if cls == "emergency":
        # the safety path stops the wage flow: no sum is expected, whatever the base scenario was
        turns = turns[:at] + [q]
        exp_slots, out = None, None
    else:
        turns = turns[:at] + [q] + turns[at:]
        exp_slots, out = base["expected_slots"], base["expected_outstanding"]
    return {"id": f"{base['base']}-{cls}-{variant + 1:02d}", "base": base["base"], "category": base["shape"],
            "side_class": cls, "side_turn": at, "turns": turns, "expected_slots": exp_slots,
            "expected_outstanding": out, "expected_side_question_handling": handling, "language": base["language"],
            "synthetic": True, "notes": base["notes"]}


def grid(full=False, category=None):
    """Every (base, class, variant) triple in order; full=False takes one variant per class per base."""
    for i, base in enumerate(base_scenarios()):
        for cls in ([category] if category else CLASSES):
            variants = range(10) if full else [i % 10]
            for v in variants:
                e = entry(base, cls, v)
                if e["expected_outstanding"] is not None:     # whole words: "bhaag gaya" is not "aag" (fire)
                    assert not EMERGENCY_RX.search(" ".join(e["turns"])), e["id"]
                yield e


def main():
    ap = argparse.ArgumentParser(description="Synthetic evaluation corpus (not training data)")
    ap.add_argument("--n", type=int, default=1000, help="how many entries to write (from the start of the slice)")
    ap.add_argument("--category", choices=CLASSES, help="one side-question class only")
    ap.add_argument("--full", action="store_true", help="all 10 variants per class: the 10,000 grid")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    entries = list(itertools.islice(grid(a.full, a.category), a.n))
    doc = {"label": LABEL, "synthetic": True, "schema": {
        "id": "base-class-variant", "category": "the wage shape of the base scenario", "side_class": "one of " + ", ".join(CLASSES),
        "turns": "worker lines in order (the side question at side_turn)", "expected_slots": "days/rate/advance/payments or null",
        "expected_outstanding": "rupees, or null when no sum is expected (refusal, emergency)",
        "expected_side_question_handling": "answered | refused | acknowledged | safety_path",
        "language": "hi | en-mix | mr | gu", "synthetic": True, "notes": "how the expected amount was worked out"},
        "count": len(entries), "entries": entries}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f"wrote {len(entries)} synthetic entries to {a.out}")


if __name__ == "__main__":
    main()
