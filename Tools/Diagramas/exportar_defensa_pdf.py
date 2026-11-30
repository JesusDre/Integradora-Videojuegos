"""Exports the two defense documents to PDF (docs/pdf/), ready to print or send.

Run from the repo root (needs `gh` signed in and a Chromium browser: Brave, Chrome or Chromium):
    python3 Tools/Diagramas/exportar_defensa_pdf.py
GitHub turns the Markdown into HTML (the same look as on github.com), this script adds a print style
and the anchors of the table of contents, and the browser prints it to PDF with the SVG diagrams.
"""

import html
import os
import re
import shutil
import subprocess
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "pdf")
DOCUMENTS = [("DEFENSA_PARTE1_GENERAL.md", "Defensa_Parte1_Juego_y_flujo.pdf"),
             ("DEFENSA.md", "Defensa_Parte2_Sistemas_y_codigo.pdf")]

CSS = """
@page { size: Letter; margin: 18mm 16mm 18mm 16mm; }
body { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt; line-height: 1.5;
       color: #1E1E1E; max-width: 100%; }
h1 { font-size: 22pt; color: #8E1B12; border-bottom: 3px solid #8E1B12; padding-bottom: 6px; margin-top: 0; }
h2 { font-size: 16pt; color: #3B0A06; border-bottom: 1px solid #C9B9B5; padding-bottom: 4px; margin-top: 28px;
     page-break-after: avoid; }
h3 { font-size: 12.5pt; color: #3B0A06; margin-top: 20px; page-break-after: avoid; }
h4 { font-size: 11pt; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
a { color: #8E1B12; text-decoration: none; }
code { font-family: 'DejaVu Sans Mono', Consolas, monospace; font-size: 9pt; background: #F4F0E6;
       padding: 1px 4px; border-radius: 3px; }
pre { background: #F4F0E6; padding: 10px; border-radius: 4px; white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; width: 100%; margin: 10px 0 14px; font-size: 9.5pt; }
th { background: #2B1A18; color: #FFFFFF; text-align: left; padding: 6px 8px; }
td { border-bottom: 1px solid #DDD3CF; padding: 5px 8px; vertical-align: top; }
tr { page-break-inside: avoid; }
tr:nth-child(even) td { background: #FAF7F2; }
img { max-width: 100%; display: block; margin: 12px auto 6px; page-break-inside: avoid;
      border: 1px solid #E2DCD8; }
hr { border: none; border-top: 1px solid #DDD3CF; margin: 20px 0; }
blockquote { border-left: 4px solid #8E1B12; margin-left: 0; padding-left: 12px; color: #444; }
"""


def slug(text):
    """The anchor GitHub gives a heading: lower case, no punctuation, spaces as hyphens."""
    text = re.sub(r"<[^>]+>", "", html.unescape(text)).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def add_anchors(body):
    def repl(m):
        return f'<{m.group(1)} id="{slug(m.group(3))}"{m.group(2)}>{m.group(3)}</{m.group(1)}>'
    return re.sub(r"<(h[1-4])([^>]*)>(.*?)</\1>", repl, body, flags=re.S)


def browser():
    for name in ("brave-browser", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(name):
            return name
    raise SystemExit("No se encontró Brave, Chrome ni Chromium para imprimir el PDF.")


def small_images(body, folder):
    """Screenshots are big PNGs (Part 2 has 80): the PDF gets JPEG copies at most 1400 px wide, so it
    weighs a few MB instead of ~40. The diagrams (SVG) stay as they are, sharp at any zoom."""
    from PIL import Image

    def repl(m):
        src = m.group(1)
        path = os.path.join(DOCS, src)
        if not src.lower().endswith((".png", ".jpg", ".jpeg")) or not os.path.exists(path):
            return m.group(0)
        img = Image.open(path).convert("RGB")
        if img.width > 1400:
            img = img.resize((1400, round(img.height * 1400 / img.width)), Image.LANCZOS)
        small = os.path.join(folder, re.sub(r"[^\w.]", "_", src) + ".jpg")
        img.save(small, quality=82)
        return f'src="file://{small}"'
    return re.sub(r'src="([^"]+)"', repl, body)


def browser_env():
    # The browser puts a socket in TMPDIR, and a long TMPDIR path makes it crash: it uses its default.
    env = dict(os.environ)
    env.pop("TMPDIR", None)
    return env


def main():
    os.makedirs(OUT, exist_ok=True)
    exe = browser()
    for md, pdf in DOCUMENTS:
        body = subprocess.run(["gh", "api", "markdown", "-f", "mode=gfm", "-F", f"text=@{os.path.join(DOCS, md)}"],
                              check=True, capture_output=True, text=True).stdout
        # Links between the two documents point to the PDF of the other part.
        for other_md, other_pdf in DOCUMENTS:
            body = body.replace(f'href="{other_md}', f'href="{other_pdf}')
        work = tempfile.mkdtemp()
        body = small_images(body, work)
        page = (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><base href="file://{DOCS}/">'
                f'<title>{pdf[:-4]}</title><style>{CSS}</style></head><body>{add_anchors(body)}</body></html>')
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
            f.write(page)
            tmp = f.name
        target = os.path.join(OUT, pdf)
        # The browser is printed to a temp file and the PDF moved after: it can't write to a folder
        # whose path has a space ("animas mexicanas").
        printed = tmp[:-5] + ".pdf"
        run = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                              f"--print-to-pdf={printed}", f"file://{tmp}"],
                             capture_output=True, text=True, timeout=180, env=browser_env())
        if not os.path.exists(printed):
            raise SystemExit(f"El navegador no generó el PDF:\n{run.stderr[-2000:]}")
        shutil.move(printed, target)
        os.remove(tmp)
        shutil.rmtree(work, ignore_errors=True)
        print(f"  {os.path.relpath(target, ROOT)}")


if __name__ == "__main__":
    main()
