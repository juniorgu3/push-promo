"""Render epk/epk.html to sponsor/press-kit.pdf (one US Letter page) and epk/epk.png for checking.

Run from the repo root:  python3 epk/render.py
Needs: pip install playwright pypdf ; Chrome at /usr/bin/google-chrome (or set CHROME)
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "epk.html"
PDF = ROOT.parent / "sponsor" / "press-kit.pdf"
PNG = ROOT / "epk.png"

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
    pg = b.new_page(viewport={"width": 816, "height": 1056})
    pg.goto(SRC.as_uri(), wait_until="networkidle")
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(500)
    # Nothing may run past the footer or off the page.
    over = pg.evaluate("""() => {
        const foot = document.querySelector('.foot').getBoundingClientRect().top;
        const bad = [];
        for (const el of document.querySelectorAll('.cols > div > *')) {
            const r = el.getBoundingClientRect();
            if (r.bottom > foot - 8) bad.push(el.className + ' ends at ' + Math.round(r.bottom));
        }
        for (const el of document.querySelectorAll('body *')) {
            if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflow !== 'visible') bad.push('clipped: ' + el.className);
        }
        for (const el of document.querySelectorAll('.show .v, .show small, .val, .pill, .band b, .band span, .card b')) {
            const rg = document.createRange(); rg.selectNodeContents(el); const holder = el.closest('.show,.card,.info') || el.closest('.cols>div'); const pad = holder.matches('.cols>div') ? -1 : 8; if (el.getClientRects().length > 1 || rg.getBoundingClientRect().right > holder.getBoundingClientRect().right - pad) bad.push('wraps or overflows: ' + el.textContent.trim());
        }
        return bad;
    }""")
    if over:
        print("OVERFLOW:", over)
        sys.exit(1)
    pg.screenshot(path=str(PNG))
    pg.pdf(path=str(PDF), width="8.5in", height="11in", print_background=True,
           margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}, prefer_css_page_size=True)
    b.close()

try:
    from pypdf import PdfReader
    r = PdfReader(str(PDF))
    links = [a.get_object()["/A"].get("/URI") for a in r.pages[0].get("/Annots", []) if "/A" in a.get_object()]
    print(f"{PDF}: {len(r.pages)} page(s), {len(links)} links")
except ImportError:
    print(f"wrote {PDF}")
