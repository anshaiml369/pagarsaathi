"""PITCH_DECK.md -> PITCH_DECK.pdf: one designed 16:9 slide per page, real text (selectable).
Converts the deck's small Markdown subset to HTML, then prints it with headless Chrome.

    python3 scripts/deck_pdf.py
"""
import html
import os
import re
import subprocess
import tempfile

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """@page{size:338.7mm 190.5mm;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:"Helvetica Neue",-apple-system,Helvetica,Arial,sans-serif;color:#1d2321;background:#fff}
section{position:relative;width:338.7mm;height:190.5mm;padding:16mm 20mm 18mm 26mm;page-break-after:always;overflow:hidden;
  background:linear-gradient(180deg,#fbf8f1 0,#fff 55%)}
section:last-child{page-break-after:auto}
section:before{content:"";position:absolute;left:0;top:0;bottom:0;width:9mm;background:#1f7a4d}
section:after{content:"PagarSaathi · Bolo, hisaab pao";position:absolute;right:20mm;bottom:8mm;font-size:14px;color:#7a837f;letter-spacing:.04em}
section:first-child{background:#123d2a;color:#f4efe2}
section:first-child:before{background:#e9a23b}
section:first-child h2{color:#e9a23b;border:none}
section:first-child blockquote{background:rgba(255,255,255,.08);border-left-color:#e9a23b;color:#f4efe2}
section:first-child b{color:#fff}
h1{display:none}
h2{font-size:46px;line-height:1.12;margin:0 0 10mm;color:#123d2a;letter-spacing:-.01em}
p,li{font-size:23px;line-height:1.45}
ul,ol{padding-left:28px;margin:0 0 5mm}li{margin:0 0 4mm}
b{color:#123d2a}section:first-child p{font-size:26px}section:first-child i{color:#e9a23b}
blockquote{margin:0 0 7mm;padding:5mm 7mm;border-left:5px solid #1f7a4d;background:#eef5f0;border-radius:0 8px 8px 0;font-size:24px;line-height:1.45}
table{border-collapse:separate;border-spacing:0;width:100%;font-size:19px;margin:0 0 7mm;border:1px solid #d6dcd8;border-radius:10px;overflow:hidden}
th{background:#123d2a;color:#fff;text-align:left;font-weight:600}
td,th{padding:12px 16px;vertical-align:top;border-bottom:1px solid #e3e8e5}tr:last-child td{border-bottom:none}
tr:nth-child(even) td{background:#f6f8f7}
code{font-family:Menlo,monospace;font-size:19px;background:#eef1ef;padding:1px 5px;border-radius:4px}
i{color:#4c5752}"""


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
        elif re.match(r"\d+\. ", line):
            items = []
            while i < len(lines) and re.match(r"\d+\. ", lines[i]):
                items.append(re.sub(r"^\d+\. ", "", lines[i]))
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
            i += 1
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "- ", "> ")) \
                    and not re.match(r"\d+\. ", lines[i]):
                para.append(lines[i])
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
    return "".join(out)


def main():
    src = re.sub(r"<!--.*?-->", "", open("PITCH_DECK.md", encoding="utf-8").read(), flags=re.S)
    parts = [p.strip() for p in src.split("\n---\n")]
    parts = [re.sub(r"^# .*\n", "", p, count=1).strip() if p.startswith("# ") else p for p in parts]
    body = "".join(f"<section>{block(p)}</section>" for p in parts if p)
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
