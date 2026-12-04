"""Build legal_corpus.json from the official act PDFs on India Code (indiacode.gov.in).

python3 scripts/build_legal_corpus.py [--cache DIR]      # needs pymupdf and httpx; the app itself does not

Every entry is one section, cut from the PDF at its own heading, with a link to the page it starts on. A
section whose text or page cannot be found is left out and named in the output; nothing is written by hand.
`status` says whether the act is law today: the 1936, 1948 and 1970 acts are kept for wages earned before
21 November 2025, and are never cited to a worker as current law (rag.py).
"""
import json
import pathlib
import re
import sys

import pymupdf
import httpx

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://indiacode.gov.in/server/api/core/bitstreams/{}/content"
IN_FORCE = "in_force"
REPEALED = "repealed"
ACTS = [   # (act, PDF id on India Code, status, what replaced it, sections to take or None for all, how many the act lists)
    ("Code on Wages 2019", "7e3863af-0263-4c95-a42a-1bdd0a55a5fc", IN_FORCE, None, None),
    ("Occupational Safety, Health and Working Conditions Code 2020", "3a7333e5-1f94-4f64-aff7-be67c0e63435", IN_FORCE, None,
     # working hours and overtime, contract labour (what replaced the 1970 act), migrant workers, the repeal clause
     {str(n) for n in (*range(25, 33), *range(45, 63), 143)}),
    ("Minimum Wages Act 1948", "dbbfa232-cf05-4ef0-a7df-0f2b2dad65e5", REPEALED, "Code on Wages 2019, section 69", None),
    ("Payment of Wages Act 1936", "a43f21d7-4f6c-48ae-b80c-37684787a13b", REPEALED, "Code on Wages 2019, section 69", None),
    ("Contract Labour (Regulation and Abolition) Act 1970", "92b18999-7e75-49ba-a082-5dae5d047b7f", REPEALED,
     "Occupational Safety, Health and Working Conditions Code 2020, section 143", None),
]
HEAD = re.compile(r"^(?:\d*\[\s*)?(\d{1,3}[A-Z]{0,2})\s*\.\s*(?:\d*\[\s*)?([A-Z][^—]{2,200}?)[.\]]*\s*(?:\.\s*—|\.\s*–|\.—|\.–|\.-|—)", re.S)
LISTED = re.compile(r"(?m)^\s*(\d{1,3}[A-Z]{0,2})\.\s+(\[?[A-Z][^\n]+(?:\n(?!\s*\d{1,3}[A-Z]{0,2}\.|\s*CHAPTER)[^\n]+)*)")


def pages(doc):
    """Text of each page: upright text only (the watermark is slanted), footnotes and note marks dropped."""
    from collections import Counter
    sizes = Counter()
    for page in doc:
        for b in page.get_text("dict")["blocks"]:
            for line in b.get("lines", []):
                for s in line["spans"]:
                    sizes[round(s["size"])] += len(s["text"])
    body = sizes.most_common(1)[0][0]
    out = []
    for page in doc:
        rows = []
        for b in page.get_text("dict")["blocks"]:
            for line in b.get("lines", []):
                if abs(line["dir"][1]) > 0.01:
                    continue
                text = "".join(s["text"] for s in line["spans"] if s["size"] >= body - 1.4)
                if text.strip() and not re.fullmatch(r"\s*\d{1,3}\s*", text):
                    rows.append((round(line["bbox"][1]), line["bbox"][0], text.strip()))
        rows.sort()
        merged, last = [], None
        for y, _, text in rows:                       # pieces of one printed line
            if last is not None and abs(y - last) <= 3:
                merged[-1] += " " + text
            else:
                merged.append(text)
                last = y
        out.append(merged)
    return out


def clean(text):
    text = re.sub(r"(?<!\w)\d{1,2}\[|\[(?=[a-z(])|(?<=[\w.;,)])\]", "", text)      # amendment brackets, not words
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"\s+([,.;:])", r"\1", text).strip(" *_[")


def sections(doc):
    """[(number, title, text, first page)] of the act's body, and the numbers its own contents page lists."""
    lines = [(n, t) for n, page in enumerate(pages(doc), 1) for t in page]
    start = next(i for i, (_, t) in enumerate(lines) if re.match(r"\W*(?:An|A) Act to |\W*BE it enacted|\W*An Act", t) and i > 20)
    listed = [m.group(1) for m in LISTED.finditer("\n".join(t for _, t in lines[:start]))]
    heads, prev = [], (0, "")
    for i in range(start, len(lines)):
        joined = " ".join(t for _, t in lines[i:i + 4])
        m = HEAD.match(joined)
        if not m:
            continue
        num, letter = int(re.match(r"\d+", m.group(1)).group()), m.group(1).lstrip("0123456789")
        if (num == prev[0] and letter > prev[1]) or (prev[0] < num <= prev[0] + 4):     # sections run in order
            heads.append((i, m.group(1), clean(m.group(2)).rstrip(".")))
            prev = (num, letter)
    out = []
    for k, (i, num, title) in enumerate(heads):
        stop = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        body = []
        for _, t in lines[i:stop]:
            if re.match(r"(?:CHAPTER [IVX]+|(?:THE )?(?:FIRST |SECOND |THIRD )?SCHEDULE|STATEMENT OF OBJECTS)\b", t):
                break
            body.append(t)
        text = clean(" ".join(body))
        out.append((num, title, text, lines[i][0]))
    return out, listed


def main():
    cache = pathlib.Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    corpus, report = [], []
    for act, pdf, status, replaced_by, only in ACTS:
        path = cache / f"{pdf}.pdf" if cache else None
        if path and path.exists():
            data = path.read_bytes()
        else:
            data = httpx.get(URL.format(pdf), timeout=120, follow_redirects=True).raise_for_status().content
            if path:
                path.write_bytes(data)
        found, listed = sections(pymupdf.open(stream=data, filetype="pdf"))
        kept = 0
        for num, title, text, page in found:
            if (only and num not in only) or len(text) < 40 or re.search(r"\b(?:Omitted|Repealed)\b", title):
                continue
            corpus.append({"act": act, "section": num, "title": title, "text": text,
                           "source_url": URL.format(pdf) + f"#page={page}", "status": status,
                           **({"replaced_by": replaced_by} if replaced_by else {})})
            kept += 1
        have = {n for n, *_ in found}
        want = [n for n in listed if not only or n in only]
        report.append((act, status, kept, [n for n in want if n not in have]))
    corpus.sort(key=lambda s: s["status"] != IN_FORCE)            # today's law first
    (ROOT / "legal_corpus.json").write_text(json.dumps(corpus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for r in report:
        print(r[0], "|", r[1], "|", r[2], "sections | listed but not found:", r[3] or "none")
    print("total", len(corpus))
    if any(r[3] for r in report):          # a section that was not found is inside the one before it
        raise SystemExit("a listed section was not found: do not use this corpus")


if __name__ == "__main__":
    main()
