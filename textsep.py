"""A number never touches the danda that ends its sentence. In Devanagari type "।" looks like "1", so "बाकी ₹8,000।"
was read as "₹8,0001" (the founder's report). The convention, everywhere text is shown or sent: the number, a
non-breaking space, then the danda ("बाकी ₹8,000 ।"), so the mark is its own token and never wraps onto a line by
itself. A full stop is never confused with a digit, so English keeps its normal spelling: "Advance 3000.".

Display text only: the spoken text (speak_text, TTS) is never changed.
"""
import re

NBSP = " "
# a number that does not start its line, then the danda "।" (U+0964); a full stop is left alone
_JOIN = re.compile(r"(?m)(?<=[^\n])(?<![\d,])(\d[\d,]*)(।)")


def sep(text):
    """The text with a non-breaking space between a number and the danda that ends its sentence."""
    if not isinstance(text, str) or not text:
        return text
    return _JOIN.sub(lambda m: m.group(1) + NBSP + m.group(2), text)


def sep_all(items):
    """sep() over a list of lines (or (kind, text) pairs, as case_pdf and drafts build them)."""
    out = []
    for x in items or []:
        if isinstance(x, tuple) and len(x) == 2 and isinstance(x[1], str):
            out.append((x[0], sep(x[1])))
        else:
            out.append(sep(x))
    return out


def _deep(x):
    if isinstance(x, str):
        return sep(x)
    if isinstance(x, tuple):
        return tuple(_deep(v) for v in x)
    if isinstance(x, list):
        return [_deep(v) for v in x]
    if isinstance(x, dict):
        return {k: _deep(v) if k not in ("url", "href", "tel", "source_url", "case_hash") else v for k, v in x.items()}
    return x


def wrap(module, names):
    """Replace module.<name> with a version whose text output (str, or str inside tuples / lists / dicts) is sep()'d.
    Applied once, where each module is defined, so every caller (the bill page, the actions, the PDF, Stage Two) gets
    the same text."""
    import functools
    for name in names:
        fn = getattr(module, name)
        if getattr(fn, "_textsep", False):
            continue

        @functools.wraps(fn)
        def wrapped(*a, __fn=fn, **k):
            return _deep(__fn(*a, **k))
        wrapped._textsep = True
        setattr(module, name, wrapped)
