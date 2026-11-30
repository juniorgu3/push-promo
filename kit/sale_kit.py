#!/usr/bin/env python3
"""Sale kit for every brand on Almost Legendary Supply Co. (band, Push Lite, Junior Guthrie, ALS).
Usage: python3 sale_kit.py outdir [brand ...]
Per brand it makes, all sized to the LARGEST that still fits each platform's safe zone:
  <b>-sale-feed.jpg            1080x1350  FB/IG feed (inside IG's 3:4 grid crop)
  <b>-sale-story.jpg           1080x1920  overview story
  <b>-sale-story-<n>.jpg       1080x1920  one story per product, with a clear zone for the IG link sticker -> that exact product
  <b>-sale-reel.mp4 (+-cover.jpg)   FB/IG Reel (box x90-950 y430-1310)
  <b>-sale-reel-allapps.mp4 (+-cover.jpg)  TikTok / YouTube Shorts / every app (box x120-880 y430-1240)
Text (names, prices) scales with the product photo. Every element is checked against its box on every frame."""
import os, sys, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont

KIT = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(KIT, 'assets'); SONGS = os.path.join(KIT, '..', 'songs')
TTF = '/home/claude/work/ttf'; STORE = 'almostlegendarysupply.com'
SB = '/home/claude/site-backups'
def F(n, s): return ImageFont.truetype(f'{TTF}/{n}.ttf', max(8, int(s)))

BRANDS = {
 'band': dict(name='Junior and The Push', logo=f'{SB}/share-cards/assets/jatp-logo-bolt-silver.png', bg=(13, 14, 16),
              head=(214, 218, 225), text=(238, 240, 243), dim=(163, 169, 180), acc=(224, 178, 63), line=(185, 192, 202),
              hfont='bs900', sfont='bs800', handle='@juniorandthepush', song='pittsburgh-pa-hook.m4a', tagline='ALMOST LEGENDARY',
              products=[('Sandwich Tee', 'fw-sandwich-tee.png', 35, 'almost-legendary-sandwich-tee', True),
                        ('Big Logo Hoodie', 'fw-big-logo-hoodie.png', 55, 'junior-and-the-push-big-logo-hoodie', False),
                        ('Almost Legendary Hoodie', 'fw-al-hoodie.png', 55, 'junior-and-the-push-almost-legendary-hoodie', False),
                        ('Foam Trucker', 'fw-trucker.png', 35, 'junior-and-the-push-high-crown-trucker', False)]),
 'lite': dict(name='Push Lite', logo=f'{SB}/cloudflare/pages/pushlite/push-lite-logo.png', bg=(13, 14, 16),
              head=(238, 240, 243), text=(238, 240, 243), dim=(163, 169, 180), acc=(226, 167, 46), line=(238, 240, 243),
              hfont='bs900', sfont='bs800', handle='@pushlitemusic', song='guitars-whiskey-and-women-hook.m4a', tagline='JUNIOR & DAVE, SOMETIMES JEFF…',
              products=[('Push Lite Logo Tee', 'fw-lite-tee.png', 35, 'push-lite-chrome-logo-tee', False),
                        ('Push Lite Logo Hoodie', 'fw-lite-hoodie.png', 55, 'push-lite-logo-hoodie', False),
                        ('Push Lite Long Sleeve', 'fw-lite-ls.png', 40, 'push-lite-logo-long-sleeve', False),
                        ('Push Lite Beanie', 'fw-lite-beanie.png', 25, 'push-lite-logo-beanie', False)]),
 'junior': dict(name='Junior Guthrie', logo=f'{A}/jg-logo-1600.png', bg=(15, 13, 10),
              head=(243, 238, 230), text=(243, 238, 230), dim=(176, 166, 150), acc=(224, 178, 63), line=(224, 178, 63),
              hfont='bs900', sfont='bs800', handle='@juniorguthriemusic', song='the-one-id-pick-hook.m4a', tagline='SINGER · SONGWRITER · GUITARIST',
              products=[('Script Logo Tee', 'fw-jg-tee.png', 35, 'junior-guthrie-script-logo-tee', False),
                        ('Script Logo Hoodie', 'fw-jg-hoodie.jpg', 55, 'junior-guthrie-script-logo-hoodie', False),
                        ('High Crown Trucker', 'fw-jg-trucker.jpg', 35, 'junior-guthrie-high-crown-trucker', False),
                        ('Script Logo Long Sleeve', 'fw-jg-ls.jpg', 40, 'junior-guthrie-script-logo-long-sleeve', False)]),
 'als': dict(name='Almost Legendary Supply Co.', logo=f'{A}/als-wordmark.png', bg=(22, 22, 22),
              head=(240, 239, 234), text=(240, 239, 234), dim=(168, 164, 152), acc=(196, 164, 85), line=(196, 164, 85),
              hfont='mona-cond-black', sfont='mona-cond-black', handle=None, song='guitars-whiskey-and-women-hook.m4a', tagline=None,
              products=[('Sandwich Hoodie', 'fw-sandwich-hoodie.jpg', 55, 'almost-legendary-sandwich-hoodie', True),
                        ('Sandwich Tee · Ivory', 'fw-sandwich-tee-ivory.jpg', 35, 'almost-legendary-sandwich-tee-ivory', True),
                        ('Push Lite Logo Hoodie', 'fw-lite-hoodie.png', 55, 'push-lite-logo-hoodie', False),
                        ('Junior Guthrie Trucker', 'fw-jg-trucker.jpg', 35, 'junior-guthrie-high-crown-trucker', False)]),
}
BOXES = {'feed': (60, 40, 1020, 1310), 'story': (60, 250, 1020, 1580),
         'reel': (90, 430, 950, 1310), 'allapps': (120, 430, 880, 1240)}
def money(v): return f'${v:,.2f}'.replace('.00', '') if v == int(v) else f'${v:,.2f}'
def sale(v): return f'${v * 0.9:,.2f}'

BASES = {}
LOGOS = {}
class Canvas:
    def __init__(s, b, W, H, kind):
        s.b, s.W, s.H, s.box = b, W, H, BOXES[kind]; s.items = []
        key = (b['bg'], W, H)
        if key not in BASES:
            rng = np.random.default_rng(7); n = rng.normal(0, 4, (H, W, 1)) + np.array(b['bg'])
            BASES[key] = Image.fromarray(n.clip(0, 255).astype(np.uint8)).convert('RGBA')
        s.im = BASES[key].copy(); s.d = ImageDraw.Draw(s.im)
    def mark(s, bb): s.items.append(tuple(bb))
    def fit_font(s, txt, font, size, maxw, track=0):
        while size > 10:
            f = F(font, size); w = s.d.textlength(txt, font=f) + track * size * (len(txt) - 1)
            if w <= maxw: return f, w
            size -= 2
        return F(font, size), maxw
    def text(s, y, txt, font, size, fill, maxw=None, track=0, draw=True):
        maxw = min(maxw or 1e9, 2 * min(s.W / 2 - s.box[0], s.box[2] - s.W / 2))
        f, w = s.fit_font(txt, font, size, maxw, track); x = (s.W - w) / 2; bb = f.getbbox(txt)
        if draw:
            if track:
                cx = x
                for ch in txt: s.d.text((cx, y - bb[1]), ch, font=f, fill=fill); cx += s.d.textlength(ch, font=f) + track * f.size
            else: s.d.text((x, y - bb[1]), txt, font=f, fill=fill)
        s.mark((x, y, x + w, y + bb[3] - bb[1]))
        return y + bb[3] - bb[1]
    def logo(s, y, maxw, maxh, draw=True):
        if s.b['logo'] not in LOGOS:
            l = Image.open(s.b['logo']).convert('RGBA'); LOGOS[s.b['logo']] = l.crop(l.getchannel('A').getbbox())
        l = LOGOS[s.b['logo']]
        r = min(maxw / l.width, maxh / l.height); w, h = int(l.width * r), int(l.height * r)
        x = (s.W - w) // 2; s.mark((x, y, x + w, y + h))
        if draw:
            l = l.resize((w, h), Image.LANCZOS); s.im.alpha_composite(l, (x, int(y)))
        return y + h
    def pill(s, y, k, draw=True):
        fl, fc = F('in800', 30 * k), F(s.b['hfont'], 84 * k)
        wl, wc = s.d.textlength('CODE', font=fl), s.d.textlength('PUSH10', font=fc); h = 108 * k
        w = wl + wc + 26 * k + 80 * k; x0 = (s.W - w) / 2
        if draw:
            s.d.rounded_rectangle((x0, y, x0 + w, y + h), radius=h / 2, outline=s.b['line'], width=max(3, int(4 * k)))
            bl, bc = fl.getbbox('CODE'), fc.getbbox('PUSH10')
            s.d.text((x0 + 40 * k, y + h / 2 - (bl[1] + bl[3]) / 2), 'CODE', font=fl, fill=s.b['dim'])
            s.d.text((x0 + 40 * k + wl + 26 * k, y + h / 2 - (bc[1] + bc[3]) / 2), 'PUSH10', font=fc, fill=s.b['text'])
        s.mark((x0, y, x0 + w, y + h))
        return y + h
    def photo(s, img, x, y, size, alpha=1.0, new=False):
        size = int(size); ph = img.resize((size, size), Image.LANCZOS).convert('RGBA')
        m = Image.new('L', (size, size), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size, size), radius=max(10, size // 24), fill=255)
        ph.putalpha(m.point(lambda v: int(v * alpha))); s.im.alpha_composite(ph, (int(x), int(y))); s.mark((x, y, x + size, y + size))
        if new and alpha > .6:
            f = F('in800', max(18, size * .06)); tw = s.d.textlength('NEW', font=f); p = size * .04
            bh = f.size * 1.75; s.d.rounded_rectangle((x + p, y + p, x + p + tw + bh, y + p + bh), radius=bh / 2, fill=s.b['acc'])
            bb = f.getbbox('NEW'); s.d.text((x + p + bh / 2, y + p + bh / 2 - (bb[1] + bb[3]) / 2), 'NEW', font=f, fill=s.b['bg'])
    def price(s, y, v, size, draw=True):
        fo, fn = F('in600', size * .86), F('in800', size)
        old, new = money(v), f'{sale(v)} with code'
        wo, wn = s.d.textlength(old, font=fo), s.d.textlength(new, font=fn); gap = size * .5
        x0 = (s.W - (wo + gap + wn)) / 2; hb = fn.getbbox(new); h = hb[3] - hb[1]
        if draw:
            ob = fo.getbbox(old); oy = y + h - (ob[3] - ob[1]) + (h - (ob[3] - ob[1])) * 0 - ob[1]
            oy = y + (h - (ob[3] - ob[1])) / 2 - ob[1]
            s.d.text((x0, oy), old, font=fo, fill=s.b['dim'])
            my = oy + (ob[1] + ob[3]) / 2; s.d.line((x0 - 2, my, x0 + wo + 2, my), fill=s.b['dim'], width=max(3, int(size / 11)))
            s.d.text((x0 + wo + gap, y - hb[1]), new, font=fn, fill=s.b['text'])
        s.mark((x0, y, x0 + wo + gap + wn, y + h))
        return y + h
    def check(s):
        bx = s.box; return [tuple(round(v) for v in b) for b in s.items if b[0] < bx[0] - .5 or b[1] < bx[1] - .5 or b[2] > bx[2] + .5 or b[3] > bx[3] + .5]
    def save(s, path): s.im.convert('RGB').save(path, quality=93)

IMG = {}
def pimg(f):
    if f not in IMG: IMG[f] = Image.open(os.path.join(A, f)).convert('RGB')
    return IMG[f]

def maximize(fn, lo=150, hi=900):
    """largest size where fn(size) fits its box (fn returns overflow list, [] = fits)"""
    best = lo
    while lo <= hi:
        mid = (lo + hi) // 2
        if not fn(mid, False): best, lo = mid, mid + 1
        else: hi = mid - 1
    return best

# ---------- feed + overview story (2x2 grid) ----------
def grid_post(b, kind, card, draw):
    W, H = 1080, (1350 if kind == 'feed' else 1920); c = Canvas(b, W, H, kind); bx = c.box; story = kind == 'story'
    y = bx[1] + (20 if story else 0)
    y = c.logo(y, 480 if b is BRANDS['als'] else 300, 140 if story else 100, draw) + 14
    y = c.text(y, 'CYBER MONDAY', 'in800', 30, b['acc'], track=.2, draw=draw) + 12
    y = c.text(y, '10% OFF MERCH', b['hfont'], 140 if story else 112, b['head'], draw=draw) + 12
    y = c.text(y, 'EVERYTHING IN THE STORE', b['sfont'], 50 if story else 42, b['text'], draw=draw) + (30 if story else 20)
    gap = int(card * .09); x0 = (W - (2 * card + gap)) / 2; ns, ps = card * .13, card * .1
    for r in range(2):
        rowb = y
        for col in range(2):
            n, f, v, slug, new = b['products'][r * 2 + col]; x = x0 + col * (card + gap)
            if draw: c.photo(pimg(f), x, y, card, new=new)
            else: c.mark((x, y, x + card, y + card))
            sub = Canvas.__new__(Canvas)
            # name + price centred under this card
            fnm, w = c.fit_font(n.upper(), b['sfont'], ns, card + gap * .9)
            nb = fnm.getbbox(n.upper()); ny = y + card + card * .04
            if draw: c.d.text((x + card / 2 - w / 2, ny - nb[1]), n.upper(), font=fnm, fill=b['text'])
            c.mark((x + card / 2 - w / 2, ny, x + card / 2 + w / 2, ny + nb[3] - nb[1]))
            py = ny + nb[3] - nb[1] + card * .03
            fo, fnn = F('in600', ps * .86), F('in800', ps); old, nw = money(v), sale(v)
            wo, wn = c.d.textlength(old, font=fo), c.d.textlength(nw, font=fnn); g = ps * .45; px = x + card / 2 - (wo + g + wn) / 2
            hb = fnn.getbbox(nw); h = hb[3] - hb[1]
            if draw:
                ob = fo.getbbox(old); oy = py + (h - (ob[3] - ob[1])) / 2 - ob[1]
                c.d.text((px, oy), old, font=fo, fill=b['dim']); my = oy + (ob[1] + ob[3]) / 2
                c.d.line((px - 2, my, px + wo + 2, my), fill=b['dim'], width=max(2, int(ps / 11)))
                c.d.text((px + wo + g, py - hb[1]), nw, font=fnn, fill=b['text'])
            c.mark((px, py, px + wo + g + wn, py + h)); rowb = max(rowb, py + h)
        y = rowb + card * .07
    y += (14 if story else 4)
    y = c.pill(y, .9 if story else .8, draw) + 16
    y = c.text(y, STORE, 'in800', 40, b['text'], draw=draw)
    if story: c.text(y + 18, 'TAP THE LINK TO SHOP', 'in800', 30, b['acc'], track=.15, draw=draw)
    return c

# ---------- one story per product (link sticker zone) ----------
STICKER_H = 190
def product_story(b, i, S, draw):
    c = Canvas(b, 1080, 1920, 'story'); bx = c.box; n, f, v, slug, new = b['products'][i]
    y = bx[1] + 10
    y = c.logo(y, 420 if b is BRANDS['als'] else 280, 110, draw) + 22
    y = c.text(y, 'CYBER MONDAY  ·  10% OFF', 'in800', 34, b['acc'], track=.12, draw=draw) + 26
    x = (1080 - S) / 2
    if draw: c.photo(pimg(f), x, y, S, new=new)
    else: c.mark((x, y, x + S, y + S))
    y += S + S * .04
    y = c.text(y, n.upper(), b['sfont'], S * .1, b['text'], draw=draw) + S * .03
    y = c.price(y, v, S * .072, draw) + 26
    y = c.pill(y, .8, draw) + 26
    y = c.text(y, 'TAP THE LINK TO SHOP THIS ONE', 'in800', 30, b['acc'], track=.1, draw=draw) + 14
    c.mark((bx[0] + 100, y, bx[2] - 100, y + STICKER_H))       # reserved: Instagram link sticker goes here
    c.sticker_zone = (bx[0] + 100, y, bx[2] - 100, y + STICKER_H)
    return c

# ---------- reels ----------
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def cover_card(b, kind, draw=True, k=1.0, y0=None):
    if y0 is None:
        m = cover_card(b, kind, False, k, 0); top = min(i[1] for i in m.items); bot = max(i[3] for i in m.items)
        bx = BOXES[kind]; mid = (bx[1] + bx[3]) / 2 - 35; y0 = max(bx[1], mid - (bot - top) / 2) - top
    c = Canvas(b, 1080, 1920, kind); bx = c.box; bw = bx[2] - bx[0]
    y = y0
    y = c.logo(y, bw * .8, 260 * k, draw) + 26 * k
    if b['tagline']: y = c.text(y, b['tagline'], 'in800', 32 * k, b['acc'], maxw=bw * .9, track=.18, draw=draw) + 44 * k
    else: y += 20 * k
    y = c.text(y, 'CYBER MONDAY', b['hfont'], 170 * k, b['head'], draw=draw) + 22 * k
    y = c.text(y, '10% OFF ALL MERCH', b['sfont'], 84 * k, b['text'], draw=draw) + 46 * k
    c.pill(y, 1.0 * k, draw); return c
def end_card(b, kind, draw=True, k=1.0, y0=None):
    if y0 is None:
        m = end_card(b, kind, False, k, 0); top = min(i[1] for i in m.items); bot = max(i[3] for i in m.items)
        bx = BOXES[kind]; mid = (bx[1] + bx[3]) / 2 - 35; y0 = max(bx[1], mid - (bot - top) / 2) - top
    c = Canvas(b, 1080, 1920, kind); bx = c.box; bw = bx[2] - bx[0]
    y = y0
    y = c.logo(y, bw * .75, 230 * k, draw) + 36 * k
    y = c.text(y, '10% OFF EVERYTHING', b['hfont'], 120 * k, b['head'], draw=draw) + 18 * k
    y = c.text(y, 'TEES · HOODIES · HATS · KOOZIES · GLASSWARE', 'in600', 32 * k, b['dim'], draw=draw) + 46 * k
    y = c.pill(y, 1.0 * k, draw) + 42 * k
    y = c.text(y, STORE, 'in800', 50 * k, b['text'], draw=draw) + 26 * k
    c.text(y, 'LINK IN BIO', 'in800', 34 * k, b['acc'], track=.18, draw=draw); return c
def fit_k(fn, kind):
    k = 1.6
    while k > .4:
        if not fn(BRANDS_CUR, kind, False, k).check(): return k
        k -= .02
    return k

def reel_scene(b, kind, i, S, t, ls, draw=True):
    c = Canvas(b, 1080, 1920, kind); bx = c.box; n, f, v, slug, new = b['products'][i]
    y = bx[1] + 4
    # brand logo stays put (no motion) above the product carousel
    y = c.logo(y, (bx[2] - bx[0]) * (.62 if b is BRANDS['als'] else .4), 96 if kind == 'reel' else 84, draw) + 14
    y = c.text(y, 'CYBER MONDAY  ·  10% OFF', 'in800', 30, b['acc'], track=.1, draw=draw) + 18
    slot = S * 1.05; cy = y + slot / 2
    fp = ease(ls / .35); sc = (1.12 - .12 * fp) * (1 + .05 * t); s = S * sc
    ox = (-1 if i % 2 == 0 else 1) * 40 * (1 - fp)
    if draw: c.photo(pimg(f), (1080 - s) / 2 + ox, cy - s / 2, s, alpha=min(1, ls / .25), new=new and ls > .3)
    else: c.mark(((1080 - S * 1.12) / 2 - 40, cy - S * .56, (1080 + S * 1.12) / 2 + 40, cy + S * .56))
    y = y + slot + S * .03
    # name / price / code pop in after the photo: drawn on a layer so they can fade + rise
    def pop(p, fnc):
        nonlocal c
        if p <= 0 and draw: return fnc(False)
        L = Canvas(b, 1080, 1920, kind); L.im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); L.d = ImageDraw.Draw(L.im)
        out = fnc(True, L); e = ease(p) if draw else 1
        if draw:
            a = L.im.getchannel('A').point(lambda q: int(q * e)); L.im.putalpha(a)
            c.im.alpha_composite(L.im, (0, int(round(24 * (1 - e)))))
        c.items += [(bb[0], bb[1], bb[2], bb[3] + (24 if draw and e < 1 else 0)) for bb in L.items]
        return out
    yy = [y]
    def nm(dr, L=None):
        L = L or c; return L.text(yy[0], n.upper(), b['sfont'], S * .108, b['text'], draw=dr)
    y = pop((ls - .18) / .25, nm) + S * .03; yy[0] = y
    def pr(dr, L=None):
        L = L or c; return L.price(yy[0], v, S * .078, draw=dr)
    y = pop((ls - .28) / .25, pr) + S * .05
    # code pill fades in place (no rise) so it never dips below the box
    L = Canvas(b, 1080, 1920, kind); L.im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); L.d = ImageDraw.Draw(L.im)
    L.pill(y, .8); e = ease((ls - .38) / .25) if draw else 1
    if draw: L.im.putalpha(L.im.getchannel('A').point(lambda q: int(q * e))); c.im.alpha_composite(L.im)
    c.items += L.items
    return c

def reel(b, kind, out):
    global BRANDS_CUR; BRANDS_CUR = b
    S = maximize(lambda s, d: reel_scene(b, kind, 2, s, 1.0, 9, d).check() or reel_scene(b, kind, 2, s, 0, 0, False).check(), 200, 800)
    kc, ke = fit_k(cover_card, kind), fit_k(end_card, kind)
    SC = [(0.5, 3.6), (3.6, 6.3), (6.3, 9.0), (9.0, 11.5)]; END, FPS = (11.5, 14.5), 30
    tmp = f'/home/claude/work/frames-{os.path.basename(out)}'; os.makedirs(tmp, exist_ok=True); bad = []
    cov = cover_card(b, kind, True, kc); endc = end_card(b, kind, True, ke)
    last = None
    for k in range(int(END[1] * FPS)):
        tt = k / FPS
        if tt < .5: c = cov
        elif tt < END[0]:
            i = next(j for j, (a, z) in enumerate(SC) if a <= tt < z); a, z = SC[i]; c = reel_scene(b, kind, i, S, (tt - a) / (z - a), tt - a)
        else:
            c = endc
            if tt - END[0] < .2:
                p = reel_scene(b, kind, 3, S, 1, 9); im = Image.blend(p.im.convert('RGB'), endc.im.convert('RGB'), (tt - END[0]) / .2)
                im.save(f'{tmp}/{k:04d}.png'); continue
        bad += [(k, x) for x in c.check()]
        c.im.convert('RGB').save(f'{tmp}/{k:04d}.png')
    cov.save(out + '-cover.jpg')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{tmp}/%04d.png', '-i', os.path.join(SONGS, b['song']),
                    '-filter_complex', '[1:a]adelay=500|500,afade=t=out:st=13.5:d=1[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', str(END[1]),
                    '-movflags', '+faststart', out + '.mp4'], check=True)
    subprocess.run(['rm', '-rf', tmp])
    return dict(product_px=S, cover_k=round(kc, 2), end_k=round(ke, 2), outside=len(bad))

def run(bk, outdir):
    b = BRANDS[bk]; rep = {}; p = os.path.join(outdir, f'{bk}-sale')
    card = maximize(lambda s, d: grid_post(b, 'feed', s, d).check(), 150, 520); c = grid_post(b, 'feed', card, True); c.save(p + '-feed.jpg'); rep['feed_card_px'] = card; rep['feed_ok'] = not c.check()
    card = maximize(lambda s, d: grid_post(b, 'story', s, d).check(), 150, 520); c = grid_post(b, 'story', card, True); c.save(p + '-story.jpg'); rep['story_card_px'] = card
    zones = []
    for i in range(4):
        S = maximize(lambda s, d: product_story(b, i, s, d).check(), 200, 900); c = product_story(b, i, S, True)
        c.save(f'{p}-story-{i + 1}.jpg'); zones.append((S, [round(v) for v in c.sticker_zone], not c.check()))
    rep['product_stories'] = zones
    rep['reel'] = reel(b, 'reel', p + '-reel'); rep['allapps'] = reel(b, 'allapps', p + '-reel-allapps')
    rep['links'] = {n: f'https://{STORE}/products/{slug}' for n, f, v, slug, new in b['products']}
    return rep

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); report = {}
    if len(sys.argv) > 2 and sys.argv[2] == 'reels':   # python3 sale_kit.py out reels <kind> brand...
        kind = sys.argv[3]
        for bk in sys.argv[4:]:
            r = reel(BRANDS[bk], kind, os.path.join(out, f"{bk}-sale-reel{'' if kind == 'reel' else '-allapps'}")); print(bk, kind, r)
        sys.exit()
    for bk in (sys.argv[2:] or list(BRANDS)):
        report[bk] = run(bk, out); print(bk, json.dumps({k: v for k, v in report[bk].items() if k != 'links'}))
    json.dump(report, open(os.path.join(out, 'sale-kit-report.json'), 'w'), indent=1)
