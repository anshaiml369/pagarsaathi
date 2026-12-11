"""The seventeen invariants, checked on every fuzz transcript.

Each check is f(transcript, final_state, session) -> None or a violation string.
  transcript   [{"worker": text or None (the opening), "status": HTTP status, "resp": /turn JSON}, ...];
               transcript[0] may carry "scenario" ("compound_order", "scripted_repeat") for I12 and I17
  final_state  the last /turn JSON
  session      the in-process session dict (local runs) or the /state JSON (live runs), or None

Where an invariant needs a judgement the text does not spell out, the rule used is written next to the check.
"""
import re
import unicodedata

import observe
from hinglish_numbers import parse_amounts, parse_yes_no
from wage_math import calculate_wages

SLOTS = ("days", "rate", "advance", "payments")
SLOT_ASK = re.compile(r"^(?:ask_number|simpler|angle|example):(days|rate|advance|payments)$")
DONE_STATES = ("DONE", "ASK_SEND", "SHOW_PREVIEW", "READ_RESULT", "STAGE_ONE_OFFERED", "STAGE_TWO_OFFERED",
               "STAGE_THREE_OFFERED", "FOLLOWUP")
ESCALATION = re.compile(r"\bngo\b|sarkari|government|labou?r office|\bmadad\b|shikayat|एनजीओ|सरकारी|मदद|शिकायत|"
                        r"लेबर ऑफिस", re.I)
ESCALATION_ACTIONS = ("offer_escalation", "escalate_stage_2")   # the rules path names the same reply escalate_stage_2
OFFTOPIC = re.compile(r"\d\s*[+\-×x*/]\s*\d|mausam|weather|who built you|kisne banaya|cricket|\bscore\b|\bjoke\b|movie",
                      re.I)
LANG_REQUEST = re.compile(r"speak in (english|hindi|marathi|gujarati)|in english|(hindi|english|marathi|gujarati) "
                          r"(mein|me|madhe|ma)\b.*(bolo|baat|bol)|मराठीत बोल|हिंदी में बोल|ગુજરાતીમાં બોલ", re.I)
COST_Q = re.compile(r"\bfree\b|\bcost|\bfees?\b|charge|paise lagenge|kitna lagega|muft|फ्री|पैसे लगेंगे|शुल्क", re.I)
FREE = re.compile(r"completely free|costs nothing|it is free", re.I)
NEAR_4_3 = re.compile(r"4[.,]3|क़रीब 4(?!\d)|करीब 4(?!\d)|about 4(?!\d)", re.I)
DAILY_ASK = re.compile(r"रोज़ का|roz ka|per day", re.I)
OUTSTANDING = re.compile(r"(?:baaki|bakī|बाकी|बाक़ी|outstanding|બાકી)\s*:?\s*₹\s?([\d,]+)", re.I)


def _digits(text):
    """Numbers written with digits (any script), commas dropped: "₹5,294" -> 5294, "७००" -> 700."""
    t = "".join(str(unicodedata.digit(ch)) if ch.isdigit() and not ch.isascii() else ch for ch in text or "")
    t = re.sub(r"\d+\.\d+", " ", t)                       # decimals (4.3, 4.33 weeks): not integers to check
    return [int(m.replace(",", "")) for m in re.findall(r"(?<![\d.])\d{1,3}(?:,\d{2,3})+(?![\d])|(?<![\d.,])\d+(?![\d])", t)]


def _replies(tr):
    return [(t["resp"] or {}).get("agent_text") or "" for t in tr]


def _norm(s):
    return " ".join((s or "").split())


def _is_readback(resp):
    return resp.get("qtype") == "readback" or resp.get("action") in ("agent_readback",) or \
        (resp.get("state") == "CONFIRM" and not resp.get("edit_open"))


def _slot_asked(resp):
    q = str(resp.get("qtype") or "")
    m = SLOT_ASK.match(q)
    if m:
        return m.group(1)
    return "rate" if q.startswith("ask_rate") else None


def _workers(tr, upto=None):
    return [t["worker"] for t in tr[1:upto] if t.get("worker")]


# ---------- the seventeen ----------

def i1(tr, final, session):
    """No agent reply is a verbatim repeat of either of the two replies before it."""
    r = [_norm(x) for x in _replies(tr)]
    for i in range(1, len(r)):
        if r[i] and r[i] in r[max(0, i - 2):i]:
            return f"turn {i}: reply repeats an earlier one verbatim: {r[i][:120]!r}"
    return None


def i2(tr, final, session):
    """No question is asked twice in a row when the worker has already answered that slot (the slot is filled)."""
    for i in range(2, len(tr)):
        a, b = _slot_asked(tr[i - 1]["resp"] or {}), _slot_asked(tr[i]["resp"] or {})
        if a and a == b and a in ((tr[i]["resp"] or {}).get("facts") or {}):
            return f"turn {i}: {a} asked again after the worker answered it ({tr[i]['worker']!r})"
    return None


def _outstanding_of(facts, extras):
    if not all(k in facts for k in SLOTS):
        return None
    return calculate_wages(facts["days"], facts["rate"], facts["advance"], facts["payments"],
                           extras.get("overtime_hours", 0), extras.get("overtime_rate", 0),
                           extras.get("deductions", 0), extras.get("bonus", 0))["outstanding"]


def i3(tr, final, session):
    """The outstanding stated in the read-back equals the one the calculation gives: the case after the worker's yes,
    or, with no monthly or weekly plan, wage_math on the slots of that turn."""
    for i in range(1, len(tr)):
        resp = tr[i]["resp"] or {}
        if not _is_readback(resp):
            continue
        said = OUTSTANDING.findall(resp.get("agent_text") or "")
        if not said:
            continue
        stated = int(said[-1].replace(",", ""))
        after = next(((t["resp"] or {}).get("case_data") for t in tr[i + 1:] if (t["resp"] or {}).get("case_data")), None)
        if after and i + 1 < len(tr) and parse_yes_no(tr[i + 1]["worker"] or "") is True:
            if after.get("outstanding") != stated:
                return f"turn {i}: read-back says ₹{stated}, the calculation gives ₹{after.get('outstanding')}"
        elif not resp.get("wage_plan"):
            calc = _outstanding_of(resp.get("facts") or {}, resp.get("extras") or {})
            if calc is not None and calc != stated:
                return f"turn {i}: read-back says ₹{stated}, wage_math on the slots gives ₹{calc}"
    return None


def i4(tr, final, session):
    """The final outstanding equals wage_math.calculate_wages on the slots (a monthly or weekly plan: its base)."""
    case = final.get("case_data") if final else None
    if not case or case.get("intent") == "advance_request" or case.get("outstanding") is None:
        return None
    common = dict(advance=case.get("advance") or 0, payments=case.get("payments") or 0,
                  overtime_hours=case.get("overtime_hours") or 0, overtime_rate=case.get("overtime_rate") or 0,
                  deductions=case.get("deductions") or 0, bonus=case.get("bonus") or 0)
    if case.get("base") is not None:
        want = calculate_wages(1, case["base"], **common)["outstanding"]
    else:
        want = calculate_wages(case["days"], case["rate"], **common)["outstanding"]
    if want != case["outstanding"]:
        return f"final outstanding ₹{case['outstanding']}, calculate_wages gives ₹{want}"
    return None


# I5: numbers the worker gave, numbers in the calculation and the frame (facts, extras, case, plan, derivation, bill
# dates, the contacts pack), and fixed text that is not about the case: helplines (1800 833 9020, 112, 108), the law's
# section and year numbers (§17, Section 15, 2019), calendar dates (a day or year beside a month name), and the
# numbers inside a stated example ("jaise 1 July se 14 July"). Only digit numbers are checked; number words are not.
FIXED = {1800, 833, 9020, 112, 108, 1098, 181, 155214, 14434, 2019, 1936, 1948, 1970, 2020, 24}
# the calculation's own stated defaults, always said aloud and confirmed: a 26-day month (wage_math), a 6-day week
ASSUMED = {26, 6}
MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*|जनवरी|फ़रवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|" \
         r"अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर|जानेवारी|फेब्रुवारी|એપ્રિલ|ડિસેમ્બર|નવેમ્બર"
EXAMPLE = re.compile(r"(?:jaise|जैसे|like|for example|e\.g\.|उदा|જેમ કે|जसे)[^.?!।]*", re.I)
CITED = re.compile(r"(?:§|section|sec\.|dhara|धारा|कलम|કલમ)\s*\d+[A-Za-z]?(?:\(\d+\))?", re.I)
DATE = re.compile(r"\b\d{1,2}\s+(?:" + MONTHS + r")\s*\d{0,4}|(?:" + MONTHS + r")\s+\d{4}", re.I)


def _walk_numbers(x, out):
    if isinstance(x, bool):
        return
    if isinstance(x, (int, float)):
        out.update({round(x), int(x)})
    elif isinstance(x, str):
        out.update(_digits(x))
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("agent_text", "speak_text", "message_draft", "turns"):
                _walk_numbers(v, out)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _walk_numbers(v, out)


ARITH = re.compile(r"(-?[\d,]+)\s*([+\-−×x*÷/])\s*([\d,]+)(?:\s*([+\-−×x*÷/])\s*([\d,]+))?\s*=\s*₹?\s?(-?[\d,]+)")


def _shown_arithmetic(text):
    """Results of sums written out in the reply that are right ("₹12,000 ÷ 30 × 7 = ₹2,800", "2 + 2 = 4")."""
    ops = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "−": lambda a, b: a - b, "×": lambda a, b: a * b,
           "x": lambda a, b: a * b, "*": lambda a, b: a * b, "÷": lambda a, b: a / b if b else None,
           "/": lambda a, b: a / b if b else None}
    out = set()
    for m in ARITH.finditer((text or "").replace("₹", "")):
        n = lambda g: int(g.replace(",", ""))  # noqa: E731
        try:
            v = ops[m.group(2)](n(m.group(1)), n(m.group(3)))
            if m.group(4) and v is not None:
                v = ops[m.group(4)](v, n(m.group(5)))
        except (ValueError, KeyError):
            continue
        if v is not None and abs(round(v) - n(m.group(6))) <= 1:
            out.add(abs(n(m.group(6))))
    return out


def _calculated(resp):
    """wage_math on what this turn holds: the slots (days × rate) or the plan (count × amount), with whatever advance,
    payments, overtime and deductions are known (0 when not yet said)."""
    f, x, plan = resp.get("facts") or {}, resp.get("extras") or {}, resp.get("wage_plan") or {}
    out = set()
    pairs = [(f.get("days"), f.get("rate")), (plan.get("count"), plan.get("amount"))]
    for d, r in pairs:
        if d is None or r is None:
            continue
        try:
            c = calculate_wages(d, r, f.get("advance") or 0, f.get("payments") or 0, x.get("overtime_hours") or 0,
                                x.get("overtime_rate") or 0, x.get("deductions") or 0, x.get("bonus") or 0)
        except Exception:  # noqa: BLE001
            continue
        out.update(round(v) for v in c.values() if isinstance(v, (int, float)))
        out.add(round(d * r))
    if x.get("overtime_hours") and x.get("overtime_rate"):
        out.add(round(x["overtime_hours"] * x["overtime_rate"]))
    out.add((f.get("advance") or 0) + (f.get("payments") or 0))
    return out


def _worker_counts(w):
    """Numbers the worker's words give without a digit: days a week from "Somvaar se Shukravaar", a range's length."""
    out = set()
    for o in observe.extract(w) + observe.read_dates(w)[0]:
        for k in ("days_per_week", "value", "count"):
            if isinstance(o.get(k), (int, float)):
                out.add(round(o[k]))
        if isinstance(o.get("days"), (list, tuple, set)):
            out.add(len(o["days"]))
    return out


def i5(tr, final, session):
    """Every number in an agent reply appears in a worker utterance or in the calculation from confirmed slots."""
    worker_nums, frame = set(), set()           # the frame builds up: a number proposed earlier may be asked again
    for i in range(1, len(tr)):
        w = tr[i].get("worker") or ""
        worker_nums.update(_digits(w))
        worker_nums.update(parse_amounts(w))
        worker_nums.update(_worker_counts(w))
        resp = tr[i]["resp"] or {}
        shown = _shown_arithmetic(resp.get("agent_text"))
        f = resp.get("facts") or {}
        got = (f.get("advance") or 0) + (f.get("payments") or 0)
        frame |= _calculated(resp) | shown | {max(0, x - got) for x in shown}   # a sum shown, less what was received
        frame |= {abs(a - b) for a in worker_nums for b in worker_nums if a != b and max(a, b) <= 31}  # 8 days, 6 normal: 2 more
        frame |= {round(n * w) for n in worker_nums if 0 < n <= 7 for w in (4.3, 4.33)}  # days a week × the stated month
        frame |= {round(m * n * w) for m in worker_nums for n in worker_nums if 0 < m <= 12 and 0 < n <= 7
                  for w in (4.3, 4.33)}                                                   # months × that
        _walk_numbers({k: resp.get(k) for k in ("facts", "extras", "case_data", "wage_plan", "derivation", "ladder",
                                                  "parsed", "calendar", "citations", "edits")}, frame)
        text = resp.get("agent_text") or ""
        for pat in (EXAMPLE, CITED, DATE):
            text = pat.sub(" ", text)
        text = re.sub(r"1800[-\s]?833[-\s]?9020", " ", text)
        allowed = worker_nums | frame | FIXED | ASSUMED
        for n in _digits(text):
            if n in allowed or n <= 1:
                continue
            return f"turn {i}: {n} in the reply is not from the worker or the calculation: {resp.get('agent_text', '')[:160]!r}"
    return None


def i6(tr, final, session):
    """The session language does not change unless the worker asked for it."""
    lang = (tr[0]["resp"] or {}).get("language")
    for i in range(1, len(tr)):
        now = (tr[i]["resp"] or {}).get("language") or lang
        if now != lang:
            w = tr[i].get("worker") or ""
            import language
            if not (LANG_REQUEST.search(w) or language.requested(w)):
                return f"turn {i}: language changed {lang} -> {now} on {w!r}"
            lang = now
    return None


def i7(tr, final, session):
    """Every turn produces a non-empty reply and HTTP 200."""
    for i, t in enumerate(tr):
        if t.get("status") != 200:
            return f"turn {i}: HTTP {t.get('status')}"
        if not ((t["resp"] or {}).get("agent_text") or "").strip():
            return f"turn {i}: empty reply"
    return None


def i8(tr, final, session):
    """After an escalation word, the next action is the escalation offer, never the action menu."""
    for i in range(1, len(tr)):
        w = tr[i].get("worker") or ""
        if ESCALATION.search(w):
            act = (tr[i]["resp"] or {}).get("action")
            if act not in ESCALATION_ACTIONS:
                return f"turn {i}: {w!r} gave action {act!r}, not the escalation offer"
    return None


def _frame_dates(tr, upto, session):
    for t in tr[1:upto + 1]:
        case = (t["resp"] or {}).get("case_data") or {}
        if case.get("work_start") and case.get("work_end"):
            return True
        if any(o["type"] == "date_range" for o in observe.read_dates(t.get("worker") or "")[0]):
            return True
    return False


def i9(tr, final, session):
    """With work_start and work_end in the frame, no reply says 4.3 / 4,3 / क़रीब 4 / about 4."""
    for i in range(1, len(tr)):
        if _frame_dates(tr, i, session):
            text = (tr[i]["resp"] or {}).get("agent_text") or ""
            if NEAR_4_3.search(text):
                return f"turn {i}: dates known, reply says {NEAR_4_3.search(text).group(0)!r}"
    return None


def _monthly_known(tr, i):
    resp = tr[i]["resp"] or {}
    if (resp.get("wage_plan") or {}).get("unit") == "month" or (resp.get("case_data") or {}).get("wage_unit") == "month":
        return True
    return any(o["type"] == "rate" and o.get("per") == "month" for w in _workers(tr, i + 1) for o in observe.extract(w))


def _chose_daily(tr, i):
    import conversation
    for w in _workers(tr, i + 1):
        if conversation.rate_kind(w) == "day" or any(o["type"] == "rate" and o.get("per", "day") == "day"
                                                     and re.search(r"roz|daily|per day|a day|dihadi|रोज़|रोज", w, re.I)
                                                     for o in observe.extract(w)):
            return True
    return False


def i10(tr, final, session):
    """With a monthly wage known, no reply asks a daily rate unless the worker chose daily first."""
    for i in range(1, len(tr)):
        text = (tr[i]["resp"] or {}).get("agent_text") or ""
        if "?" in text and DAILY_ASK.search(text) and _monthly_known(tr, i) and not _chose_daily(tr, i):
            return f"turn {i}: monthly wage known, reply asks {DAILY_ASK.search(text).group(0)!r}: {text[:140]!r}"
    return None


def i11(tr, final, session):
    """No "completely free" / "costs nothing" / "it is free" unless the worker asked about cost."""
    for i in range(1, len(tr)):
        text = (tr[i]["resp"] or {}).get("agent_text") or ""
        if FREE.search(text) and not any(COST_Q.search(w) for w in _workers(tr, i + 1)):
            return f"turn {i}: {FREE.search(text).group(0)!r} without a cost question"
    return None


def i12(tr, final, session):
    """The compound case reaches ₹5,500 in any valid order of its facts."""
    if tr[0].get("scenario") != "compound_order":
        return None
    out = (final.get("case_data") or {}).get("outstanding")
    return None if out == 5500 else f"order {tr[0].get('order')}: outstanding {out}, want 5500"


def i13(tr, final, session):
    """An off-topic question never brings a wage-slot question in the immediate next reply."""
    for i in range(1, len(tr)):
        w = tr[i].get("worker") or ""
        w = re.sub(r"(\d+)-(\d+)", lambda m: " " if int(m.group(1)) < int(m.group(2)) else m.group(0), w)
        # ("800-900", "5-6 hafte": a range the worker gives, not an off-topic sum)
        if OFFTOPIC.search(w) and not any(o["type"] in ("rate", "explicit_days", "advance", "payment")
                                          for o in observe.extract(w)):
            if _slot_asked(tr[i]["resp"] or {}):
                return f"turn {i}: off-topic {w!r} answered with a {_slot_asked(tr[i]['resp'])} question"
    return None


SEG_SLOT = (("advance", re.compile(r"advance|एडवांस|ॲडव्हान्स|એડવાન્સ", re.I)),
            ("payments", re.compile(r"\bpaid\b|received|\bmila\b|मिला|मिळाले|મળ્યા", re.I)),
            ("rate", re.compile(r"\broz\b|रोज़|a day|per day|/day|/दिन", re.I)),
            ("days", re.compile(r"\bdin\b|दिन|\bdays\b|दिवस|દિવસ", re.I)))


def i14(tr, final, session):
    """The read-back never states a number that contradicts a confirmed slot."""
    for i in range(1, len(tr)):
        resp = tr[i]["resp"] or {}
        if not _is_readback(resp):
            continue
        facts = resp.get("facts") or {}
        plan = bool(resp.get("wage_plan"))
        for seg in re.split(r"(?<!\d)[,.]|[,.](?!\d)|[;।]|—", resp.get("agent_text") or ""):
            for slot, pat in SEG_SLOT:
                if not pat.search(seg) or slot not in facts or (plan and slot in ("days", "rate")):
                    continue
                if re.search(r"hafte|week|हफ़्ते|महीने|mahine|month|kul|total|कुल", seg, re.I):
                    break
                nums = _digits(seg) or parse_amounts(seg)
                if len(nums) == 1 and nums[0] != facts[slot]:
                    return f"turn {i}: read-back {seg.strip()!r} vs confirmed {slot} {facts[slot]}"
                break
    return None


def i15(tr, final, session):
    """"nahi" at the read-back opens the edit panel; the wage flow does not restart."""
    for i in range(2, len(tr)):
        w = tr[i].get("worker") or ""
        bare = not _digits(w) and not parse_amounts(w) and not re.search(
            r"advance|mila|mile|mili|pagar|salary|mazdoori|din|roz|rupa|paise|hafte|mahin|overtime|days?|wage|received|"
            r"एडवांस|मिल|दिन|रोज़|पगार|मज़दूरी", w, re.I)
        if _is_readback(tr[i - 1]["resp"] or {}) and parse_yes_no(w) is False and bare:
            resp = tr[i]["resp"] or {}
            if not resp.get("edit_open"):
                return f"turn {i}: 'nahi' at the read-back gave state {resp.get('state')}, no edit panel"
    return None


def i16(tr, final, session):
    """No session runs more than 15 turns without a result or a conclusion."""
    n = len(tr) - 1
    if n > 15 and not (final.get("case_data") or final.get("state") in DONE_STATES):
        return f"{n} turns, state {final.get('state')}, no result"
    return None


def i17(tr, final, session):
    """/?mode=scripted reaches ₹5,500 with the compound script, every run."""
    if tr[0].get("scenario") != "scripted_repeat":
        return None
    out = (final.get("case_data") or {}).get("outstanding")
    return None if out == 5500 else f"run {tr[0].get('run')}: outstanding {out}, want 5500"


INVARIANTS = {f"I{n}": f for n, f in enumerate((i1, i2, i3, i4, i5, i6, i7, i8, i9, i10, i11, i12, i13, i14, i15,
                                                 i16, i17), start=1)}


def check(tr, final, session=None):
    """{invariant ID: violation} for every invariant that fails on this transcript."""
    out = {}
    for name, f in INVARIANTS.items():
        try:
            v = f(tr, final or {}, session)
        except Exception as e:  # noqa: BLE001 - a checker crash is reported, not hidden
            v = f"checker error: {type(e).__name__}: {e}"
        if v:
            out[name] = v
    return out
