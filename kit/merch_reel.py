#!/usr/bin/env python3
"""Cyber Monday merch Reel (1080x1920, 30fps) for Junior and The Push.
Usage: python3 merch_reel.py outdir
0.5 s designed cover card (logo + tagline), then product scenes, then the code/store end card.
Song: Junior's own recording (reel-songs.json rotation), delayed 0.5 s to match the cover.
Every key element stays in x 90-950, y 430-1310 on every frame (checked at the end)."""
import os, sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

KIT = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(KIT, 'assets')
TTF = '/home/claude/work/ttf'
SONG = os.path.join(KIT, '..', 'songs', 'pittsburgh-pa-hook.m4a')
LOGO = '/home/claude/site-backups/share-cards/assets/jatp-logo-bolt-silver.png'
W, H, FPS = 1080, 1920, 30
BG = (13, 14, 16); SILVER = (214, 218, 225); WHITE = (238, 240, 243); DIM = (163, 169, 180); GOLD = (224, 178, 63)
BOX = (90, 430, 950, 1310)
def F(n, s): return ImageFont.truetype(f'{TTF}/{n}.ttf', s)

rng = np.random.default_rng(7)
noise = (rng.normal(0, 5, (H, W, 1)) + np.array(BG)).clip(0, 255).astype(np.uint8)
BASE = Image.fromarray(np.repeat(noise, 3, axis=2) if noise.shape[2] == 1 else noise)
BASE = Image.fromarray((np.asarray(BASE).astype(int)).clip(0, 255).astype(np.uint8))

logo = Image.open(LOGO).convert('RGBA'); logo = logo.crop(logo.getchannel('A').getbbox())
PRODUCTS = [  # name, file, price, sale price (10% off, PUSH10), new?
    ('SANDWICH TEE', 'fw-sandwich-tee.png', '$35', '$31.50', True),
    ('BIG LOGO HOODIE', 'fw-big-logo-hoodie.png', '$55', '$49.50', False),
    ('ALMOST LEGENDARY HOODIE', 'fw-al-hoodie.png', '$55', '$49.50', False),
    ('FOAM TRUCKER', 'fw-trucker.png', '$35', '$31.50', False),
]
IMGS = [Image.open(os.path.join(A, f)).convert('RGB') for _, f, *_ in PRODUCTS]
boxes = []  # every key element drawn, for the safe-zone check

def ctext(d, y, txt, font, fill, track=0):
    w = d.textlength(txt, font=font) + track * (len(txt) - 1)
    x = (W - w) / 2
    if track:
        for ch in txt:
            d.text((x, y), ch, font=font, fill=fill); x += d.textlength(ch, font=font) + track
    else:
        d.text((x, y), txt, font=font, fill=fill)
    bb = font.getbbox(txt); boxes.append(((W - w) / 2, y + bb[1], (W + w) / 2, y + bb[3]))
    return y + bb[3]

def paste_logo(im, y, w):
    l = logo.resize((w, int(logo.height * w / logo.width)), Image.LANCZOS)
    x = (W - w) // 2; im.alpha_composite(l, (x, y)); boxes.append((x, y, x + w, y + l.height)); return y + l.height

def pill(d, y, label, code, k=1.0):
    fl, fc = F('in800', int(30*k)), F('bs900', int(84*k))
    wl, wc = d.textlength(label, font=fl), d.textlength(code, font=fc)
    w = wl + wc + 26 + 80; x0 = (W - w) / 2; h = int(108*k)
    d.rounded_rectangle((x0, y, x0 + w, y + h), radius=h / 2, outline=SILVER, width=4)
    d.text((x0 + 40, y + int(37*k)), label, font=fl, fill=DIM); d.text((x0 + 40 + wl + 26, y + int(10*k)), code, font=fc, fill=WHITE)
    boxes.append((x0, y, x0 + w, y + h)); return y + h

def cover():
    im = BASE.convert('RGBA'); d = ImageDraw.Draw(im)
    y = paste_logo(im, 470, 520)
    y = ctext(d, y + 26, 'ALMOST LEGENDARY', F('in800', 34), GOLD, track=8)
    y = ctext(d, y + 40, 'CYBER MONDAY', F('bs900', 128), SILVER)
    y = ctext(d, y + 22, '10% OFF ALL MERCH', F('bs800', 76), WHITE)
    pill(d, y + 46, 'CODE', 'PUSH10')
    return im.convert('RGB')

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3   # ease-out cubic

def layer(draw_fn):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_fn(L, ImageDraw.Draw(L)); return L

def place(im, L, p, dx=0, dy=0):
    """composite layer L at progress p: fades in while moving from (dx,dy) to 0"""
    if p <= 0: return
    e = ease(p); L2 = L if e >= 1 else L.copy()
    if e < 1: L2.putalpha(L2.getchannel('A').point(lambda v: int(v * e)))
    im.alpha_composite(L2, (int(round(dx * (1 - e))), int(round(dy * (1 - e)))))

def scene(i, t, ls=9.0):  # t: 0..1 through the scene, ls: seconds since the scene started (fly-in)
    name, _, price, sale, new = PRODUCTS[i]
    im = BASE.convert('RGBA'); d = ImageDraw.Draw(im)
    ctext(d, 446, 'CYBER MONDAY  ·  10% OFF', F('in800', 34), GOLD, track=4)
    # product: flies in (scale 1.12 -> 1.0, 40px slide, fade) over 0.35 s, then slow push-in to 1.05
    fp = ease(ls / 0.35); sc = (1.12 - 0.12 * fp) * (1 + 0.05 * t)
    s = int(520 * sc); x = (W - s) // 2; y = 520 + (520 - s) // 2
    side = -1 if i % 2 == 0 else 1
    ph = IMGS[i].resize((s, s), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (s, s), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, s, s), radius=22, fill=255)
    ph.putalpha(m.point(lambda v: int(v * min(1, ls / 0.25))))
    ox = int(side * 40 * (1 - fp)); im.alpha_composite(ph, (x + ox, y))
    boxes.append((x + ox, y, x + ox + s, y + s))
    if new:
        def nw(L, dl):
            f = F('in800', 30); tw = dl.textlength('NEW', font=f) + 40
            dl.rounded_rectangle((x + 22, y + 22, x + 22 + tw, y + 76), radius=27, fill=GOLD)
            dl.text((x + 42, y + 32), 'NEW', font=f, fill=BG)
        place(im, layer(nw), (ls - 0.30) / 0.2, 0, -20)
    # name, price, code pop in after the product (0.1 s apart), sliding up 30px
    ny_box = []
    def nm(L, dl): ny_box.append(ctext(dl, 1066, name, F('bs900', 60 if len(name) < 18 else 54), WHITE))
    Ln = layer(nm); ny = ny_box[0]
    place(im, Ln, (ls - 0.18) / 0.25, 0, 30)
    fo, fn = F('in600', 38), F('in800', 44); py = ny + 16
    def pr(L, dl):
        wo, wn = dl.textlength(price, font=fo), dl.textlength(f'{sale} with code', font=fn)
        x0 = (W - (wo + 24 + wn)) / 2
        dl.text((x0, py + 4), price, font=fo, fill=DIM); ob = fo.getbbox(price); my = py + 4 + (ob[1] + ob[3]) / 2
        dl.line((x0 - 2, my, x0 + wo + 2, my), fill=DIM, width=4)
        dl.text((x0 + wo + 24, py), f'{sale} with code', font=fn, fill=WHITE)
        boxes.append((x0, py, x0 + wo + 24 + wn, py + 52 + 30))
    place(im, layer(pr), (ls - 0.28) / 0.25, 0, 30)
    def pl(L, dl):
        pill(dl, py + 72, 'CODE', 'PUSH10', k=.82)
    place(im, layer(pl), (ls - 0.38) / 0.25, 0, 0)
    return im.convert('RGB')

def endcard():
    im = BASE.convert('RGBA'); d = ImageDraw.Draw(im)
    y = paste_logo(im, 460, 440)
    y = ctext(d, y + 34, '10% OFF EVERYTHING', F('bs900', 104), SILVER)
    y = ctext(d, y + 18, 'TEES · HOODIES · HATS · KOOZIES · GLASSWARE', F('in600', 30), DIM)
    y = pill(d, y + 44, 'CODE', 'PUSH10')
    y = ctext(d, y + 40, 'almostlegendarysupply.com', F('in800', 46), WHITE)
    ctext(d, y + 24, 'LINK IN BIO', F('in800', 32), GOLD, track=6)
    return im.convert('RGB')

# timeline (seconds): cover 0-0.5, products, end card; total = 0.5 + 14 s song
SC = [(0.5, 3.6), (3.6, 6.3), (6.3, 9.0), (9.0, 11.5)]; END = (11.5, 14.5); XF = 0.2
def frame(tt):
    if tt < 0.5: return cover()
    for i, (a, b) in enumerate(SC):
        if a <= tt < b: return scene(i, (tt - a) / (b - a), tt - a)
    f = endcard()
    if tt - END[0] < XF: return Image.blend(scene(3, 1.0), f, (tt - END[0]) / XF)
    return f

out = sys.argv[1]; tmp = '/home/claude/work/reelframes'; os.makedirs(tmp, exist_ok=True)
n = int(END[1] * FPS); bad = []
for k in range(n):
    boxes.clear(); im = frame(k / FPS); im.save(f'{tmp}/{k:04d}.png')
    for b in boxes:
        if b[0] < BOX[0] - 0.5 or b[1] < BOX[1] - 0.5 or b[2] > BOX[2] + 0.5 or b[3] > BOX[3] + 0.5: bad.append((k, [round(v) for v in b]))
cover().save(os.path.join(out, 'band-cyber-monday-reel-cover.jpg'), quality=94)
scene(0, 0.5).save(os.path.join(out, 'band-cyber-monday-reel-frame.jpg'), quality=94)
endcard().save(os.path.join(out, 'band-cyber-monday-reel-end.jpg'), quality=94)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{tmp}/%04d.png', '-i', SONG,
                '-filter_complex', '[1:a]adelay=500|500,afade=t=out:st=13.5:d=1[a]', '-map', '0:v', '-map', '[a]',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                '-t', str(END[1]), '-movflags', '+faststart', os.path.join(out, 'band-cyber-monday-reel.mp4')], check=True)
print('ok' if not bad else f'OUTSIDE BOX on {len(bad)} frames, e.g. {bad[:3]}')
