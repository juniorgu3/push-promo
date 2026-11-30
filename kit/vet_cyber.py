#!/usr/bin/env python3
"""Cyber Monday + military codes ad for Junior and The Push merch, made to send by text (Nov 30 2026).
Codes verified at checkout Nov 30 2026: PUSH10 (10%, ends 11:58 PM ET tonight), VET10 (10%), VET20 (20%).
Usage: python3 vet_cyber.py outdir"""
import sys, os, base64, io, subprocess
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, 'assets'); F = os.path.join(HERE, 'fonts')
LOGO = '/home/claude/site-backups/share-cards/assets/jatp-logo-bolt-silver.png'
SONG = os.path.join(HERE, '..', 'songs', 'my-brother-and-me-hook.m4a')

def b64(im, fmt='PNG'):
    buf = io.BytesIO(); im.save(buf, fmt, quality=92); return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()
def font(p): return 'data:font/woff2;base64,' + base64.b64encode(open(os.path.join(F, p), 'rb').read()).decode()

cards = [(Image.open(f'{A}/{f}').convert('RGB'), n, p) for f, n, p in [
    ('fw-sandwich-tee.png', 'Sandwich Tee', '$35'), ('fw-big-logo-hoodie.png', 'Big Logo Hoodie', '$55'),
    ('fw-al-hoodie.png', 'Almost Legendary Hoodie', '$55'), ('fw-trucker.png', 'Foam Trucker', '$35')]]
logo = Image.open(LOGO).convert('RGBA'); _a = np.array(logo)
_a[..., 3] = np.where(_a[..., :3].max(axis=2) < 40, 0, _a[..., 3]); logo = Image.fromarray(_a); logo = logo.crop(logo.getchannel('A').getbbox())
LOGO64 = b64(logo)

FONTS = f"""@font-face{{font-family:bs;font-weight:900;src:url({font('fontsource-big-shoulders-display-5.3.0/files/big-shoulders-display-latin-900-normal.woff2')})}}
@font-face{{font-family:bs;font-weight:800;src:url({font('fontsource-big-shoulders-display-5.3.0/files/big-shoulders-display-latin-800-normal.woff2')})}}
@font-face{{font-family:in;font-weight:600;src:url({font('fontsource-inter-5.3.0/files/inter-latin-600-normal.woff2')})}}
@font-face{{font-family:in;font-weight:800;src:url({font('fontsource-inter-5.3.0/files/inter-latin-800-normal.woff2')})}}
*{{margin:0;box-sizing:border-box}} body{{background:#0d0e10;color:#eef0f3;overflow:hidden;position:relative}}"""

def ad(W, H, top, card, sc=1.0, cols=4):
    items = ''.join(f"<div class='it'><img src='{b64(c, 'JPEG')}'><b>{n}</b><span>{p}</span></div>" for c, n, p in cards)
    s = lambda v: f'{v * sc:.0f}px'
    return f"""<!doctype html><html><head><style>{FONTS}
body{{width:{W}px;height:{H}px}}
.wrap{{position:absolute;left:40px;right:40px;top:{top}px;transform:translateY(-50%);display:flex;flex-direction:column;align-items:center}}
.logo{{width:{s(280)}}}
.k{{margin-top:{s(10)};font:800 {s(28)} in;letter-spacing:.2em;color:#e0b23f;white-space:nowrap}}
h1{{font:900 {s(124)}/.86 bs;color:#d6dae1;text-transform:uppercase;white-space:nowrap;margin-top:{s(4)}}}
.grid{{margin-top:{s(20)};display:grid;grid-template-columns:repeat({cols},{card}px);gap:{s(18)} {s(26)}}}
.it{{display:flex;flex-direction:column;align-items:center;width:{card}px}}
.it img{{width:{card}px;height:{card}px;object-fit:cover;object-position:50% 45%;border-radius:12px}}
.it b{{margin-top:8px;font:800 {s(23)}/1.02 bs;letter-spacing:.03em;text-transform:uppercase;text-align:center;height:{s(48)}}}
.it span{{margin-top:2px;font:600 {s(19)} in;color:#a3a9b4}}
.box{{margin-top:{s(22)};width:100%;border:2px solid #3a3e45;border-radius:22px;padding:{s(20)} {s(24)};display:flex;flex-direction:column;align-items:center}}
.lab{{font:800 {s(24)} in;letter-spacing:.16em;color:#a3a9b4;white-space:nowrap}}
.lab em{{font-style:normal;color:#e0b23f}}
.row{{margin-top:{s(14)};display:flex;gap:{s(22)};justify-content:center}}
.pill{{display:flex;align-items:baseline;gap:{s(14)};border:3px solid #b9c0ca;border-radius:999px;padding:{s(10)} {s(30)};white-space:nowrap}}
.pill b{{font:900 {s(62)}/1 bs;letter-spacing:.06em;color:#eef0f3}}
.pill i{{font:800 {s(24)} in;font-style:normal;letter-spacing:.08em;color:#e0b23f}}
.url{{margin-top:{s(22)};font:800 {s(34)} in;color:#d6dae1;white-space:nowrap}}
.note{{margin-top:{s(8)};font:600 {s(22)} in;color:#a3a9b4;white-space:nowrap}}
</style></head><body><div class='wrap'>
<img class='logo' src='{LOGO64}'>
<div class='k'>CYBER MONDAY MERCH SALE</div>
<h1>Save on Merch</h1>
<div class='grid'>{items}</div>
<div class='box'><div class='lab'>EVERYONE · <em>TONIGHT ONLY</em></div>
 <div class='row'><div class='pill'><b>PUSH10</b><i>10% OFF</i></div></div></div>
<div class='box'><div class='lab'>MILITARY &amp; VETERANS · <em>THANK YOU</em></div>
 <div class='row'><div class='pill'><b>VET10</b><i>10% OFF</i></div><div class='pill'><b>VET20</b><i>20% OFF</i></div></div></div>
<div class='url'>almostlegendarysupply.com</div>
<div class='note'>Enter your code at checkout</div>
</div></body></html>"""

def cover(W, H):
    return f"""<!doctype html><html><head><style>{FONTS}
body{{width:{W}px;height:{H}px;display:flex;flex-direction:column;align-items:center;justify-content:center;padding-bottom:170px}}
img{{width:640px}} .t{{margin-top:34px;font:800 40px in;letter-spacing:.3em;color:#a3a9b4;white-space:nowrap}}
h1{{margin-top:56px;font:900 150px/.86 bs;color:#d6dae1;text-transform:uppercase;text-align:center}}
.k{{margin-top:26px;font:800 38px in;letter-spacing:.18em;color:#e0b23f;white-space:nowrap}}
</style></head><body><img src='{LOGO64}'><div class='t'>ALMOST LEGENDARY</div>
<h1>Cyber Monday<br>Merch Sale</h1><div class='k'>+ MILITARY CODES INSIDE</div></body></html>"""

CHECK = """(lim)=>{const w=document.querySelector('.wrap')||document.body;const bad=[...document.querySelectorAll('body *')].filter(e=>{const b=e.getBoundingClientRect();
 return b.width&&(b.right>innerWidth-30||b.left<30||b.bottom>lim)}).map(e=>e.className||e.tagName);
 const wrapped=[...document.querySelectorAll('.pill b,.pill i,.lab,.url,.k,h1,.note')].filter(e=>e.getClientRects().length>1||(e.tagName!='H1'&&e.offsetHeight>parseFloat(getComputedStyle(e).fontSize)*1.6)).map(e=>e.textContent);
 return {top:(document.querySelector('.wrap')||document.body).getBoundingClientRect().top,bottom:(document.querySelector('.wrap')||document.body).getBoundingClientRect().bottom,bad:[...new Set(bad)],wrapped}}"""

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    jobs = [('vet-cyber-feed.jpg', ad(1080, 1350, 665, 232), 1080, 1350, 1320),
            ('vet-cyber-tall.jpg', ad(1080, 1920, 940, 262, 1.04, 2), 1080, 1920, 1730),
            ('vet-cyber-cover.jpg', cover(1080, 1920), 1080, 1920, 1500)]
    for name, html, W, H, lim in jobs:
        pg = br.new_page(viewport={'width': W, 'height': H}); pg.set_content(html); pg.wait_for_timeout(700)
        r = pg.evaluate(CHECK, lim); pg.screenshot(path=os.path.join(out, name), type='jpeg', quality=93)
        print(name, 'ok' if not r['bad'] and not r['wrapped'] else 'CHECK', r)
    br.close()

# video: designed cover held 0.6s, quick fade into the ad, slow push-in; audio starts with the cover
c, a = os.path.join(out, 'vet-cyber-cover.jpg'), os.path.join(out, 'vet-cyber-tall.jpg')
fc = ("[0:v]scale=1080:1920,setsar=1,trim=duration=0.9,fps=30[c];"
      "[1:v]scale=1188:2112,zoompan=z='1.0+0.00007*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=420:s=1080x1920:fps=30,setsar=1[a];"
      "[c][a]xfade=transition=fade:duration=0.3:offset=0.6,format=yuv420p[v]")
for name, extra in [('vet-cyber-reel.mp4', ['-crf', '20']), ('vet-cyber-text.mp4', ['-vf', 'scale=540:960', '-b:v', '420k', '-maxrate', '520k', '-bufsize', '900k'])]:
    tmp = os.path.join(out, '_v.mp4')
    if name.endswith('reel.mp4'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', '0.9', '-i', c, '-loop', '1', '-t', '14', '-i', a, '-i', SONG,
                        '-filter_complex', fc, '-map', '[v]', '-map', '2:a', '-t', '14', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                        '-c:a', 'aac', '-b:a', '128k', '-af', 'afade=t=out:st=12.5:d=1.5', '-movflags', '+faststart', os.path.join(out, name)], check=True)
    else:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(out, 'vet-cyber-reel.mp4'), *extra, '-c:v', 'libx264', '-preset', 'veryfast',
                        '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', os.path.join(out, name)], check=True)
    print(name, os.path.getsize(os.path.join(out, name)) // 1024, 'KB')
