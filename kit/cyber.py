#!/usr/bin/env python3
"""Cyber Monday / sale merch post for Junior and The Push, in the site's dark merch-post style.
Usage: python3 cyber.py outdir
Products are cropped from the approved merch posts (site img/social), so photos match what fans have seen."""
import sys, os, base64, io
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SOC = '/home/claude/site-backups/cloudflare/pages/juniorandthepush/img/social'
LOGO = '/home/claude/site-backups/share-cards/assets/jatp-logo-bolt-silver.png'
F = os.path.join(HERE, 'fonts')

def b64(im, fmt='PNG'):
    buf = io.BytesIO(); im.save(buf, fmt, quality=92); return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()

def font(p): return 'data:font/woff2;base64,' + base64.b64encode(open(os.path.join(F, p), 'rb').read()).decode()

A = os.path.join(HERE, 'assets')
cards = [  # current store photos (captured from almostlegendarysupply.com Nov 30 2026); prices checked live
    (Image.open(f'{A}/fw-sandwich-tee.png').convert('RGB'), 'Sandwich Tee', '$35', True),
    (Image.open(f'{A}/fw-big-logo-hoodie.png').convert('RGB'), 'Big Logo Hoodie', '$55', False),
    (Image.open(f'{A}/fw-al-hoodie.png').convert('RGB'), 'Almost Legendary Hoodie', '$55', False),
    (Image.open(f'{A}/fw-trucker.png').convert('RGB'), 'Foam Trucker', '$35', False),
]
logo = Image.open(LOGO).convert('RGBA')
import numpy as np
_a = np.array(logo); _l = _a[..., :3].max(axis=2)
_a[..., 3] = np.where(_l < 40, 0, _a[..., 3])            # drop the near-black backing so no box shows on the dark base
logo = Image.fromarray(_a); logo = logo.crop(logo.getchannel('A').getbbox())

def page(story):
    W, H = 1080, (1920 if story else 1350)
    top = 250 if story else 40           # story: top 250 / bottom 340 covered
    card = 270 if story else 282
    items = ''.join(f"<div class='it'><div class='ph'><img src='{b64(c, 'JPEG')}'>{'<em>NEW</em>' if new else ''}</div><b>{n}</b><span>{p}</span></div>" for c, n, p, new in cards)
    return f"""<!doctype html><html><head><style>
@font-face{{font-family:bs;font-weight:900;src:url({font('fontsource-big-shoulders-display-5.3.0/files/big-shoulders-display-latin-900-normal.woff2')})}}
@font-face{{font-family:bs;font-weight:800;src:url({font('fontsource-big-shoulders-display-5.3.0/files/big-shoulders-display-latin-800-normal.woff2')})}}
@font-face{{font-family:in;font-weight:600;src:url({font('fontsource-inter-5.3.0/files/inter-latin-600-normal.woff2')})}}
@font-face{{font-family:in;font-weight:800;src:url({font('fontsource-inter-5.3.0/files/inter-latin-800-normal.woff2')})}}
*{{margin:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;background:#0d0e10;color:#eef0f3;overflow:hidden;position:relative}}
.wrap{{position:absolute;left:60px;right:60px;top:{top}px;display:flex;flex-direction:column;align-items:center}}
.logo{{width:{330 if story else 300}px}}
.k{{margin-top:{18 if story else 10}px;font:800 30px in;letter-spacing:.2em;color:#e0b23f;white-space:nowrap}}
h1{{font:900 {150 if story else 128}px/.86 bs;letter-spacing:.01em;color:#d6dae1;text-transform:uppercase;white-space:nowrap;margin-top:6px}}
.sub{{margin-top:8px;font:800 {58 if story else 52}px/1 bs;letter-spacing:.04em;color:#eef0f3;white-space:nowrap}}
.grid{{margin-top:{30 if story else 22}px;display:grid;grid-template-columns:repeat(2,{card}px);gap:{22 if story else 16}px 28px}}
.it{{display:flex;flex-direction:column;align-items:center}}

.ph{{position:relative}}
.ph em{{position:absolute;top:12px;left:12px;background:#e0b23f;color:#0d0e10;font:800 20px in;font-style:normal;letter-spacing:.14em;padding:6px 12px;border-radius:999px}}
.it img{{vertical-align:top;width:{card}px;height:{card}px;object-fit:cover;object-position:50% 45%;border-radius:12px}}
.it b{{margin-top:8px;font:800 30px/1 bs;letter-spacing:.04em;text-transform:uppercase;white-space:nowrap}}
.it span{{margin-top:4px;font:600 22px in;color:#a3a9b4}}
.code{{margin-top:{34 if story else 24}px;display:flex;align-items:center;gap:18px;border:3px solid #b9c0ca;border-radius:999px;padding:12px 38px;white-space:nowrap}}
.code i{{font:800 26px in;font-style:normal;letter-spacing:.18em;color:#a3a9b4}}
.code b{{font:900 66px/1 bs;letter-spacing:.06em;color:#eef0f3}}
.url{{margin-top:{20 if story else 16}px;font:800 30px in;letter-spacing:.02em;color:#d6dae1;white-space:nowrap}}
.url em{{font-style:normal;color:#e0b23f}}
</style></head><body><div class='wrap'>
<img class='logo' src='{b64(logo)}'>
<div class='k'>CYBER MONDAY</div>
<h1>10% Off Merch</h1>
<div class='sub'>EVERYTHING IN THE STORE</div>
<div class='grid'>{items}</div>
<div class='code'><i>CODE</i><b>PUSH10</b></div>
<div class='url'>almostlegendarysupply.com</div>
</div></body></html>""", W, H

out = sys.argv[1]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for story, name in [(False, 'band-cyber-monday-feed.jpg'), (True, 'band-cyber-monday-story.jpg')]:
        html, W, H = page(story)
        pg = b.new_page(viewport={'width': W, 'height': H}); pg.set_content(html); pg.wait_for_timeout(600)
        r = pg.evaluate("""()=>{const w=document.querySelector('.wrap').getBoundingClientRect();
          const bad=[...document.querySelectorAll('.wrap *')].filter(e=>{const b=e.getBoundingClientRect();return b.right>1046||b.left<34}).map(e=>e.className||e.tagName);
          return {bottom:w.bottom, bad:[...new Set(bad)]}}""")
        limit = 1580 if story else 1330
        pg.screenshot(path=os.path.join(out, name), type='jpeg', quality=92)
        print(name, 'ok' if r['bottom'] <= limit and not r['bad'] else 'CHECK', r)
    b.close()
