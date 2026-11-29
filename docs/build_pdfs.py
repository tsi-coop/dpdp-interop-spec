#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build docs/DPDP-CM-INTEROPERABILITY-WHITEPAPER.pdf and docs/DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN.pdf from the markdown.

Needs: python3, `pip install markdown-it-py`, and Google Chrome or Chromium on PATH.
Run:   python3 docs/build_pdfs.py [DPDP-CM-INTEROPERABILITY-WHITEPAPER DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN SIMULATOR-VERIFIER-SPEC]
Every figure has the same width (--fig-w). Add a document name to TWO_COL for a two-column layout (full-width figures).
Figures are the SVGs in docs/diagrams/ (regenerate them first with docs/diagrams/build_diagrams.py).
"""
import os, re, shutil, subprocess, sys, tempfile
from markdown_it import MarkdownIt

HERE = os.path.dirname(os.path.abspath(__file__))
TWO_COL = set()  # add a name here to set that document in two columns
SERIES = "DPDP Consent Managers: A Proposed Interoperability Protocol"
DOCS = {"DPDP-CM-INTEROPERABILITY-WHITEPAPER": "Whitepaper", "DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN": "System design", "SIMULATOR-VERIFIER-SPEC": "Simulator & Verifier specification"}
CSS = """@page{size:A4;margin:18mm 16mm;@top-right{content:'Draft for discussion';font:8pt Helvetica,Arial,sans-serif;color:#6b7280}}body{font:10pt/1.45 Helvetica,Arial,'DejaVu Sans',sans-serif;color:#1a1a1a}
h1{font-size:21pt;margin:0 0 6pt}h2{font-size:15pt;margin-top:20pt;border-bottom:1px solid #ccc;padding-bottom:3pt;page-break-after:avoid}h3{font-size:12pt;page-break-after:avoid}
img{display:block;margin:8pt auto;height:auto;width:var(--fig-w);max-width:100%;page-break-inside:avoid}table{border-collapse:collapse;width:100%;font-size:9pt;margin:8pt 0}
td,th{border:1px solid #ccc;padding:3pt 5pt;vertical-align:top;text-align:left}th{background:#f1f3f5}tr{page-break-inside:avoid}
code{font:9pt 'DejaVu Sans Mono',monospace;background:#f3f4f6;padding:0 2pt}pre{background:#f3f4f6;padding:6pt;white-space:pre-wrap;font-size:8.5pt;page-break-inside:avoid}pre code{background:none}
body>p:first-child{font-size:9pt;letter-spacing:.04em;text-transform:uppercase;color:#6b7280;margin:0 0 14pt}
body.two{font-size:9pt;line-height:1.38;column-count:2;column-gap:9mm;column-fill:balance;--fig-w:13.5cm}
body.one{--fig-w:13.5cm}
body.two h1{column-span:all;font-size:20pt}
body.two>p:first-child,body.two>h1+p,body.two>blockquote,body.two>hr{column-span:all}
h2,h3{break-inside:avoid;break-after:avoid}
body.two p:has(>img),body.two p:has(>img)+p:has(>em:only-child){column-span:all}
body.two h2{font-size:12.5pt;margin-top:12pt}body.two h3{font-size:10.5pt}
body.two table{font-size:8pt}body.two td,body.two th{padding:2pt 3pt}
body.two li,body.two p{orphans:2;widows:2}
blockquote{border-left:3px solid #c9a227;background:#fbf7e8;margin:8pt 0;padding:4pt 10pt}"""

def chrome():
    for c in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if shutil.which(c): return c
    sys.exit("Chrome or Chromium not found on PATH")

FIG = r'(<p><img[^>]*></p>\n<p><em>.*?</em></p>\n)'
BLOCK = r'(<ol>.*?</ol>\n|<ul>.*?</ul>\n|<p>.*?</p>\n)'

def figures_after_text(body):
    """Two-column layout: a full-width figure right after a heading strands the heading at the bottom of a
    column. Move the figure to after the first text block that follows the heading."""
    return re.sub(r'(<h[23][^>]*>.*?</h[23]>\n)' + FIG + BLOCK, r'\1\3\2', body, flags=re.S)

def build(name):
    src = os.path.join(HERE, name + ".md")
    text = "\n".join(l for l in open(src, encoding="utf-8").read().split("\n") if "Download the PDF" not in l)  # the link is for the markdown page, not the PDF
    body = MarkdownIt("commonmark", {"html": False}).enable("table").render(text)
    if name in TWO_COL:
        body = figures_after_text(body)
    html = f"<!doctype html><html><head><meta charset='utf-8'><title>{SERIES} ({DOCS[name]})</title><style>{CSS}</style></head><body class='{"two" if name in TWO_COL else "one"}'>{body}</body></html>"
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=HERE, delete=False, encoding="utf-8") as f:
        f.write(html); tmp = f.name  # beside the markdown so that diagrams/... resolves
    try:
        out = os.path.join(HERE, name + ".pdf")
        subprocess.run([chrome(), "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        "--allow-file-access-from-files", f"--print-to-pdf={out}", "file://" + tmp],
                       check=True, capture_output=True)
        print("wrote", os.path.relpath(out))
    finally:
        os.unlink(tmp)

if __name__ == "__main__":
    for n in (sys.argv[1:] or ["DPDP-CM-INTEROPERABILITY-WHITEPAPER", "DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN"]):
        build(n)
