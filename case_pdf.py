"""One saved case as a PDF: the audit copy (/compliance), the portfolio a union volunteer takes to the labour office,
and the complaint draft. Built from the stored row only; nothing is recomputed. reportlab, with Mukta and Noto Sans (static/fonts,
SIL Open Font License) and HarfBuzz shaping, so Hindi, Marathi and Gujarati letters join correctly. Bengali, Gurmukhi,
Tamil, Telugu and Kannada are set in Noto Sans for their script (Google Fonts, same licence), word by word (_runs)."""
import io
import re
import os
import unicodedata
from xml.sax.saxutils import escape

import audit
import drafts

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "fonts")
# One font per paragraph, never two in a word: reportlab shapes a word with a single font, so "हफ़्ते:" with the colon from
# another font came out as broken signs. Mukta and Mukta Vaani hold the Indian letters and the Latin ones.
_SCRIPT_FONTS = (("MuktaVaani", "\u0A80", "\u0AFF"), ("Mukta", "\u0900", "\u097F"), ("NotoSansBengali", "\u0980", "\u09FF"),
                 ("NotoSansGurmukhi", "\u0A00", "\u0A7F"), ("NotoSansTamil", "\u0B80", "\u0BFF"), ("NotoSansTelugu", "\u0C00", "\u0C7F"),
                 ("NotoSansKannada", "\u0C80", "\u0CFF"))
# Noto Sans Bengali, Gurmukhi, Tamil, Telugu and Kannada hold only their own script (no Latin letters; Bengali no digits):
# a line in one of them is set in runs, the script's letters in its font and the rest ("PagarSaathi", "₹5,500") in Noto Sans.
_RUN_FONTS = ("NotoSansBengali", "NotoSansGurmukhi", "NotoSansTamil", "NotoSansTelugu", "NotoSansKannada")
_SWAP = {"−": "-", "→": "->", "✓": "", "…": "...", "ﬀ": "ff", "\u00a0": " "}       # for a sign a font does not have
_ready = {}
_NO_FONT = ()                         # every script the app speaks now has a font in static/fonts


def _fonts():
    if not _ready:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        for family in ("NotoSans", "Mukta", "MuktaVaani") + _RUN_FONTS:
            for weight in ("Regular", "Bold"):
                name = family + ("" if weight == "Regular" else "-Bold")
                pdfmetrics.registerFont(TTFont(name, os.path.join(FONTS, f"{family}-{weight}.ttf"), shapable=True))
        for weight in ("Regular", "Bold"):           # Latin inside a shaped line of another script: not shaped again
            pdfmetrics.registerFont(TTFont("NotoSansPlain" + ("" if weight == "Regular" else "-Bold"),
                                           os.path.join(FONTS, f"NotoSans-{weight}.ttf"), shapable=False))
        _ready["fonts"] = {n: set(pdfmetrics.getFont(n).face.charToGlyph) for n in ("NotoSans", "Mukta", "MuktaVaani") + _RUN_FONTS}
    return _ready["fonts"]


def font_for(text):
    """Gujarati text in Mukta Vaani, Hindi and Marathi in Mukta, anything else in Noto Sans."""
    return next((f for f, lo, hi in _SCRIPT_FONTS if any(lo <= ch <= hi and ch not in "।॥" for ch in str(text))), "NotoSans")


def markup(text, bold=False):
    """The text as one run in its font. A letter the font does not have is never drawn as a box: it is swapped or "?"."""
    font = font_for(text)
    has = _fonts()[font]
    if font in _RUN_FONTS:
        return _runs(str(text), font, bold)
    letters = [ch for ch in str(text) if ch.isalpha()]
    missing = [ch for ch in letters if ord(ch) not in has]
    if letters and len(missing) * 2 > len(letters):
        # Bengali, Gurmukhi, Tamil, Telugu, Kannada: no font file in static/fonts yet. Say so instead of a line of "?".
        name = next((n for n, lo, hi in _NO_FONT if lo <= missing[0] <= hi), "this script")
        text = f"({name} text: this PDF has no {name} font yet; the case page and the .txt file show it.)"
    out = "".join(ch if ord(ch) in has or ch == "\n" else _SWAP.get(ch, "" if ch in "\u200b\u200c\u200d\ufeff" else "?") for ch in str(text))
    return f'<font name="{font}{"-Bold" if bold else ""}">{escape(out)}</font>'.replace("\n", "<br/>")


def _runs(text, font, bold):
    """A line of Bengali, Gurmukhi, Tamil, Telugu or Kannada with some Latin or digits in it. reportlab shapes each word
    with one font, so every word gets one font that holds all of it: the script font, or Noto Sans for "PagarSaathi" and
    "₹5,000". A word no single font holds ("নমস্কার," — the Bengali font has no comma) is split, with a thin space at
    the join, so no word is ever shaped with two fonts."""
    fonts = _fonts()
    suffix = "-Bold" if bold else ""
    has = lambda f, ch: ord(ch) in fonts["NotoSans" if f == "NotoSansPlain" else f]          # noqa: E731
    order = (font, "NotoSansPlain", "Mukta")
    pieces = []                                   # (font, text) for each word or space

    def add(f, t):
        if pieces and pieces[-1][0] == f:
            pieces[-1] = (f, pieces[-1][1] + t)
        else:
            pieces.append((f, t))
    for token in re.findall(r"\s+|\S+", text.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")):
        if token.isspace():
            add(pieces[-1][0] if pieces else font, token)
            continue
        token = "".join(ch if any(has(f, ch) for f in order) else _SWAP.get(ch, "?") for ch in token)
        whole = next((f for f in order if all(has(f, ch) for ch in token)), None)
        if whole:
            add(whole, token)
            continue
        parts = []                                # the word cut where its letters change font
        for ch in token:
            f = next(f for f in order if has(f, ch) or f == "NotoSansPlain")
            if parts and parts[-1][0] == f:
                parts[-1][1] += ch
            else:
                parts.append([f, ch])
        for i, (f, t) in enumerate(parts):
            add(f, ("\u2009" if i else "") + t)
    return "".join(f'<font name="{f}{suffix}">{escape(t)}</font>' for f, t in pieces).replace("\n", "<br/>")


def view(row):
    """Everything a page or a PDF shows about a saved case, from its row and its sealed record."""
    import json
    record = json.loads(row["case_json"]) if row.get("case_json") else {}
    lang = row.get("language") or "hi"
    case = audit.case_from_row(row)
    basis, calc = drafts.case_lines(case, lang)
    return {"row": row, "record": record, "lang": lang, "basis": basis, "calc": calc,
            "transcript": record.get("transcript", []), "citations": record.get("citations", []),
            "notes": record.get("context_notes", []), "hash": row.get("case_hash") or "",
            "verified": bool(row.get("case_json") and audit.verify(row["case_json"], row.get("case_hash") or "")),
            "actions": row.get("actions_taken") or []}


ACTION_WORDS = {"save": "Case saved", "message": "WhatsApp message prepared", "complaint": "Complaint draft made"}
LANG_WORDS = {"hi": "Hindi", "mr": "Marathi", "gu": "Gujarati", "en-mix": "English", "bn": "Bengali", "kn": "Kannada",
              "pa": "Punjabi", "ta": "Tamil", "te": "Telugu"}


def _build(title, parts, footer):
    """parts: ("h", text) | ("p", text) | ("b", text) bold | ("kv", [(label, value)]) | ("link", text, url)."""
    import textsep                 # a number never touches its sentence's danda or full stop ("₹8,000 ।")
    parts = [(p[0], textsep.sep(p[1]), *p[2:]) if len(p) >= 2 and isinstance(p[1], str) else p for p in parts]
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    _fonts()
    body = ParagraphStyle("body", fontName="NotoSans", fontSize=10, leading=15, shaping=1, spaceAfter=3)
    head = ParagraphStyle("head", parent=body, fontName="NotoSans-Bold", fontSize=12, leading=17, spaceBefore=9, spaceAfter=3, keepWithNext=1)
    top = ParagraphStyle("top", parent=head, fontSize=17, leading=23, spaceBefore=0)

    def para(text, style, bold=False, html=None):
        # shaping joins Indian letters, but it also joins "ff" in a hash into one sign, which then copies wrongly: a line
        # without Indian letters is set without it
        plain = font_for(text) == "NotoSans"
        return Paragraph(html or markup(text, bold), ParagraphStyle(style.name + "-plain", parent=style, shaping=0) if plain
                         else ParagraphStyle(style.name + "-indic", parent=style, fontSize=style.fontSize * 1.12))
    flow = [para(title, top, True)]
    for p in parts:
        if p[0] == "h":
            flow.append(para(p[1], head, True))
        elif p[0] == "b":
            flow.append(para(p[1], body, True))
        elif p[0] == "kv":
            t = Table([[para(k, body), para(v, body, True)] for k, v in p[1]], colWidths=[55 * mm, 115 * mm])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                   ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
            flow.append(t)
        elif p[0] == "claim":       # the amount to claim: teal at 15% behind it, a 2 pt teal border, the amount bold 1.4x
            from reportlab.lib.colors import Color
            c = p[1]
            teal = Color(3 / 255, 79 / 255, 70 / 255)
            amt = f'<font size="{round(body.fontSize * 1.4)}">{markup(c["amount"], True)}</font>'
            label = "".join(markup(x, True) for x in re.split(r"(\s*/\s*)", c["label"]) if x)   # each script in its own font
            cell = [para(c["label"], body, html=label),
                    para(c["line"], body, html=markup(c["before"]) + amt + markup(c["after"]))]
            t = Table([[cell]], colWidths=[170 * mm])
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), Color(3 / 255, 79 / 255, 70 / 255, alpha=0.15)),
                                   ("BOX", (0, 0), (-1, -1), 2, teal), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                                   ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
            flow += [Spacer(1, 4), t, Spacer(1, 4)]
        elif p[0] == "qr":          # the QR to /verify, above the case ID
            import verify
            from reportlab.platypus import Image
            flow += [Image(io.BytesIO(verify.qr_png(p[1])), width=32 * mm, height=32 * mm, hAlign="LEFT"),
                     para("Scan to verify: " + p[1], body)]
        elif p[0] == "link":
            flow.append(para(p[1], body, html=f'{markup(p[1])}<br/><link href="{escape(p[2])}" color="#034f46">{markup(p[2])}</link>'))
        else:
            flow.append(para(p[1], body))
    flow.append(Spacer(1, 4))

    def foot(canvas, doc):
        canvas.saveState()
        canvas.setFont("NotoSans", 8)
        canvas.drawString(20 * mm, 11 * mm, footer)
        canvas.drawRightString(190 * mm, 11 * mm, f"Page {doc.page}")
        canvas.restoreState()
    out = io.BytesIO()
    SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title=title, author="PagarSaathi").build(flow, onFirstPage=foot, onLaterPages=foot)
    return out.getvalue()


def case_record(row, audit_copy=False):
    """The portfolio (audit_copy=False) or the audit copy: the same facts, plus how to check the hash."""
    v, inr = view(row), drafts.format_inr
    ref = row["reference_id"]
    import verify
    parts = ([("qr", verify.url(row))] if row.get("case_hash") else []) + [("p", f"Case ID: {ref}"), ("p", f"Case hash (SHA-256): {v['hash'] or 'none'}"),
             ("p", "This is what the worker said and confirmed. It is not a decision by any authority, and the hash shows "
                   "changes to the record, not that the facts are true."),
             ("h", "Calculation"), ("p", v["basis"])]
    if v["calc"]:
        parts.append(("p", v["calc"]))
    import bill_dates
    case = audit.case_from_row(row)
    parts += [("p", x) for x in bill_dates.bill_lines(case, v["lang"])]
    for x in (bill_dates.due_line(case, v["lang"]), bill_dates.deadline_line(case, v["lang"])):
        if x:
            parts.append(("p", x))
    claim = drafts.claim(audit.case_from_row(row), v["lang"])
    if claim:
        parts.append(("claim", claim))
    parts.append(("kv", [("Total earned", inr(row["expected"])), ("Advance", inr(row["advance"])), ("Received", inr(row["payments"])),
                         ("Outstanding", inr(row["outstanding"]))]))
    if v["notes"]:
        parts += [("h", "The worker also said"), *[("p", f"• {n}") for n in v["notes"]]]
    parts.append(("h", "Law referred to"))
    parts += [("link", f"{c['act']}, Section {c['section']}: {c['title']}", c["source_url"]) for c in v["citations"]] or [("p", "None recorded.")]
    if v["citations"]:
        parts.append(("p", "Information, not legal advice. Whether a section applies is for the labour office or a lawyer to say."))
    parts.append(("h", "Actions and follow-up"))
    parts.append(("kv", [("Saved (UTC)", (row.get("created_at") or "")[:16].replace("T", " ")), ("Language", LANG_WORDS.get(v["lang"], v["lang"])),
                         ("Actions", ", ".join(ACTION_WORDS.get(a, a) for a in v["actions"]) or "None recorded"),
                         ("Message sent (UTC)", (row.get("sent_at") or "Not marked as sent")[:16].replace("T", " ") if row.get("sent_at") else "Not marked as sent"),
                         ("Payment promised by", row.get("commitment_date") or "No date recorded"),
                         ("Reminder set for", row.get("reminder_date") or "None")]))
    parts += [("p", f"• {str(f.get('at', ''))[:10]}: {f.get('text', '')}") for f in row.get("followup_log") or []]
    parts.append(("h", "Conversation"))
    for t in v["transcript"]:
        if t.get("agent"):
            parts.append(("p", f"PagarSaathi: {t['agent']}"))
        if t.get("worker"):
            parts.append(("b", f"Worker: {t['worker']}"))
            if t.get("audio_sha256"):
                parts.append(("p", f"(spoken; recording SHA-256 {t['audio_sha256'][:16]}…)"))
    parts += [("h", "Help"), ("p", f"India Labourline (toll-free): {audit.LABOURLINE}"), ("p", f"SAMADHAN portal: {audit.SAMADHAN_URL}")]
    if audit_copy:
        parts += [("h", "Integrity check"),
                  ("p", ("The stored record matches its hash." if v["verified"] else "WARNING: the stored record does NOT match its hash.") +
                   " It was checked when this file was made. The hash is computed over the sealed record, not over this PDF.")]
    return _build("PagarSaathi audit copy" if audit_copy else "PagarSaathi case record", parts, f"{ref}  ·  {v['hash'][:16]}")


def complaint_draft(row):
    """The PDF of drafts.labour_complaint. Raises drafts.NotReady when the gate is not met."""
    lines = drafts.labour_complaint(row)
    parts = []
    for kind, text in lines[1:]:
        parts.append((kind, *text) if kind == "link" else (kind, text))
    return _build(lines[0][1], parts, f"{row['reference_id']}  ·  {(row.get('case_hash') or '')[:16]}  ·  DRAFT")


def ladder_document(title, text, footer):
    """A Stage Two or Stage Three text (ladder.py) as a PDF: the first line bold when it is the DRAFT header."""
    lines = text.split("\n")
    parts = [("b" if line.startswith("DRAFT") else "p", line) for line in lines if line.strip()]
    return _build(title, parts, footer)
