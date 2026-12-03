"""Push reel kit: modern title layers for 1080x1920 reels (all three acts).
Type system: Anton (hero words), Inter Tight 900 italic (labels/pills), Inter Tight 700 (small).
Hero words: solid white with a hard offset shadow in the act color (no blur, no gradient).
Outline words: white stroke, clear fill, offset in the act color.
Labels: act-color pill, tilted a few degrees.
Every element is its own full-frame PNG so it can pop in on its own beat.
Keep everything inside the safe box x 90-950, y 430-1310 and off faces/guitars."""
import os
from PIL import Image, ImageDraw, ImageFont
F = os.path.join(os.path.dirname(__file__), 'fonts', 'ttf')
ANTON = os.path.join(F, 'anton.ttf'); LABEL = os.path.join(F, 'itight900i.ttf'); SMALL = os.path.join(F, 'itight700.ttf')
ACT = {'band': '#C42A1E', 'lite': '#E2A72E', 'junior': '#C42A1E'}
W, H = 1080, 1920

def _rgba(h, a=255):
    h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (a,)

def _text_img(txt, font, size, fill, track=0, stroke=0, stroke_fill=None, pad=30):
    f = ImageFont.truetype(font, size); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    ws = [d.textlength(c, font=f) for c in txt]; tw = int(sum(ws) + track * (len(txt) - 1))
    asc, desc = f.getmetrics(); im = Image.new('RGBA', (tw + pad * 2, asc + desc + pad * 2), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im); x = pad
    for c, w in zip(txt, ws):
        dd.text((x, pad), c, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill); x += w + track
    return im.crop(im.getbbox())

def hero(txt, size, color, cy, act='band', outline=False, rot=0, track=2, off=9):
    """Big Anton word. outline=True draws a hollow word."""
    acc = _rgba(ACT[act])
    if outline:
        front = _text_img(txt, ANTON, size, (0, 0, 0, 0), track, 6, _rgba(color))
        back = _text_img(txt, ANTON, size, (0, 0, 0, 0), track, 6, acc)
    else:
        front = _text_img(txt, ANTON, size, _rgba(color), track)
        back = _text_img(txt, ANTON, size, acc, track)
    im = Image.new('RGBA', (front.width + off, front.height + off), (0, 0, 0, 0))
    im.alpha_composite(back, (off, off)); im.alpha_composite(front, (0, 0))
    return _place(im, cy, rot)

def pill(txt, size, cy, act='band', rot=-4, text='#FFFFFF'):
    t = _text_img(txt, LABEL, size, _rgba(text), 3)
    px, py = int(size * .55), int(size * .32)
    im = Image.new('RGBA', (t.width + px * 2, t.height + py * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=im.height // 2, fill=_rgba(ACT[act]))
    im.alpha_composite(t, (px, py)); return _place(im, cy, rot)

def small(txt, size, cy, color='#FFFFFF', track=10):
    return _place(_text_img(txt, SMALL, size, _rgba(color), track, 3, (12, 12, 14, 220)), cy, 0)

def image(path, width, cy, rot=0):
    im = Image.open(path).convert('RGBA'); im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    return _place(im, cy, rot)

def _place(el, cy, rot):
    if rot: el = el.rotate(rot, resample=Image.BICUBIC, expand=True)
    frame = Image.new('RGBA', (W, H), (0, 0, 0, 0)); x = (W - el.width) // 2; y = int(cy - el.height / 2)
    frame.alpha_composite(el, (x, y)); return frame

def check_safe(frame, name):
    bb = frame.getbbox(); ok = bb[0] >= 90 and bb[2] <= 950 and bb[1] >= 430 and bb[3] <= 1310
    print(f"{name}: {bb} {'OK' if ok else 'OUTSIDE SAFE BOX'}"); return ok
