"""PITCH_DECK.md -> PITCH_DECK.pdf: one slide per page, real text (selectable), A4 landscape.
Converts the deck's small Markdown subset to HTML, then prints it with headless Chrome.

    python3 scripts/deck_pdf.py
"""
import html
import os
import re
import subprocess
import tempfile

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """@page{size:A4 landscape;margin:16mm}body{font-family:-apple-system,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.45;color:#1a1a1a}
section{page-break-after:always}section:last-child{page-break-after:auto}h1{font-size:30px}h2{font-size:26px;border-bottom:3px solid #1f7a4d;padding-bottom:6px}
table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #bbb;padding:6px;vertical-align:top}th{background:#eef5f0}
blockquote{border-left:4px solid #1f7a4d;margin:0;padding-left:12px}code{font-size:13px}"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)


def block(md):
    out, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("#"):
            n = len(line) - len(line.lstrip("#"))
            out.append(f"<h{n}>{inline(line[n:].strip())}</h{n}>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>" +
                       "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) +
                       "</table>")
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(lines[i][2:])
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
            i += 1
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "- ", "> ")):
                para.append(lines[i])
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
    return "".join(out)


def main():
    src = re.sub(r"<!--.*?-->", "", open("PITCH_DECK.md", encoding="utf-8").read())
    body = "".join(f"<section>{block(p.strip())}</section>" for p in src.split("\n---\n"))
    page = (f'<!doctype html><html><head><meta charset="utf-8"><title>PagarSaathi pitch deck</title>'
            f"<style>{CSS}</style></head><body>{body}</body></html>")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(page)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={os.path.abspath('PITCH_DECK.pdf')}", f"file://{f.name}"],
                   check=True, capture_output=True)
    os.unlink(f.name)
    print("wrote PITCH_DECK.pdf")


if __name__ == "__main__":
    main()
