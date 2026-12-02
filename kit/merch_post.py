#!/usr/bin/env python3
"""Plain merch post (no sale code) in the sale-kit look. Usage: python3 merch_post.py outdir [brand]"""
import os, sys
import sale_kit as K
from sale_kit import Canvas, F, money, pimg, maximize, STORE, BRANDS

def merch_grid(b, kind, card, draw, kicker, head, sub):
    W, H = 1080, (1350 if kind == 'feed' else 1920); c = Canvas(b, W, H, kind); story = kind == 'story'
    y = c.box[1] + (20 if story else 0)
    y = c.logo(y, 300, 140 if story else 100, draw) + 14
    y = c.text(y, kicker, 'in800', 30, b['acc'], track=.2, draw=draw) + 12
    y = c.text(y, head, b['hfont'], 140 if story else 112, b['head'], draw=draw) + 12
    y = c.text(y, sub, b['sfont'], 50 if story else 42, b['text'], draw=draw) + (30 if story else 20)
    gap = int(card * .09); x0 = (W - (2 * card + gap)) / 2; ns, ps = card * .13, card * .1
    for r in range(2):
        rowb = y
        for col in range(2):
            n, f, v, slug, new = b['products'][r * 2 + col]; x = x0 + col * (card + gap)
            if draw: c.photo(pimg(f), x, y, card, new=new)
            else: c.mark((x, y, x + card, y + card))
            fnm, w = c.fit_font(n.upper(), b['sfont'], ns, card + gap * .9)
            nb = fnm.getbbox(n.upper()); ny = y + card + card * .04
            if draw: c.d.text((x + card / 2 - w / 2, ny - nb[1]), n.upper(), font=fnm, fill=b['text'])
            c.mark((x + card / 2 - w / 2, ny, x + card / 2 + w / 2, ny + nb[3] - nb[1]))
            py = ny + nb[3] - nb[1] + card * .03; fp = F('in600', ps); pr = money(v)
            wp = c.d.textlength(pr, font=fp); hb = fp.getbbox(pr); px = x + card / 2 - wp / 2
            if draw: c.d.text((px, py - hb[1]), pr, font=fp, fill=b['dim'])
            c.mark((px, py, px + wp, py + hb[3] - hb[1])); rowb = max(rowb, py + hb[3] - hb[1])
        y = rowb + card * .07
    y += (20 if story else 10)
    y = c.text(y, STORE, 'in800', 44, b['text'], draw=draw)
    if story: c.text(y + 18, 'TAP THE LINK TO SHOP', 'in800', 30, b['acc'], track=.15, draw=draw)
    return c

if __name__ == '__main__':
    out = sys.argv[1]; bk = sys.argv[2] if len(sys.argv) > 2 else 'band'; b = BRANDS[bk]; os.makedirs(out, exist_ok=True)
    args = ('ALMOST LEGENDARY SUPPLY CO.', 'THE MERCH', 'TEES · HOODIES · HATS · MUGS')
    for kind in ('feed', 'story'):
        card = maximize(lambda s, d: merch_grid(b, kind, s, d, *args).check(), 150, 600)
        c = merch_grid(b, kind, card, True, *args); bad = c.check()
        p = os.path.join(out, f'{bk}-merch-{kind}.jpg'); c.save(p); print(p, card, 'OUTSIDE BOX:' if bad else 'ok', bad or '')
