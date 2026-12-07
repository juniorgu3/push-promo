"""Live-clip reels for the Dec 6 2026 label run (single continuous take, the clip's own live audio).
Template from Dec 3 2026 (reel_kit): blurred cover card with act logo, Anton titles with act-color offset,
pills, staggered pop-ins, light grain. Usage: python3 build_live.py <clipdir> <name|all>"""
import subprocess, sys, os, json
sys.path.insert(0, '/home/claude/push-promo/kit'); import reel_kit as K
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
A = '/home/claude/push-promo/kit/assets/'
BSD = '/home/claude/push-promo/kit/fonts/fontsource-big-shoulders-display-5.3.0/files/big-shoulders-display-latin-800-normal.woff2'
CLIPS = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); TMP = os.path.join(CLIPS, '..', 'work'); os.makedirs(TMP, exist_ok=True)
LOGO = {'band': 't-jatp-logo-silver.png', 'lite': 't-pushlite-logo.png', 'junior': 't-junior-logo.png'}
TAG = {'band': 'ALMOST LEGENDARY', 'lite': 'JUNIOR & DAVE', 'junior': 'SINGER · SONGWRITER · GUITARIST'}

REELS = {
 'band-generations-live': dict(act='band', src='1OozxXGCCUmnRoqgIy2KJ0bjonfttj70j', ss=14.0, dur=13.2, cover_t=16.5,
   titles=[('hero', 'GENERATIONS', 96, 1222, 0.6, 4.2),
           ('small', 'WHEELING · FILMED BY @KMETZJJ', 25, 1288, 0.85, 4.2)]),
 'band-from-the-crowd': dict(act='band', src='11kLpDR7zto0JEEGhpWRJYsWa8MDIMACf', ss=0.0, dur=11.8, cover_t=4.0,
   titles=[('pill', 'GENERATIONS · 12.5', 52, 497, 0.55, 4.8),
           ('hero', 'FROM THE CROWD', 100, 617, 0.75, 4.8),
           ('small', 'FILMED BY CHELSEA K.', 30, 708, 1.0, 4.8)]),
 'lite-hillbillys-live': dict(act='lite', src='1nI0fVfhJVnVZLyVpvzB-2LfYdGhL5MHf', ss=13.0, dur=8.6, cover_t=3.0,
   titles=[('pill', "HILLBILLY'S · DONEGAL", 46, 492, 0.55, 4.5),
           ('hero', 'JUNIOR & DAVE', 118, 606, 0.75, 4.5),
           ('small', 'FILMED BY A FAN', 30, 700, 1.0, 4.5)]),
}

def grab(src, t, out):
    subprocess.run(f'ffmpeg -v error -y -ss {t} -i "{CLIPS}/{src}.mov" -frames:v 1 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" {out}', shell=True, check=True)

def cover(name, r):
    fr = os.path.join(TMP, name + '-cov-src.png'); grab(r['src'], r['cover_t'], fr)
    im = Image.open(fr).convert('RGB').filter(ImageFilter.GaussianBlur(28)); im = ImageEnhance.Brightness(im).enhance(0.42).convert('RGBA')
    logo = Image.open(A + LOGO[r['act']]).convert('RGBA'); w = 640 if r['act'] != 'junior' else 600
    logo = logo.resize((w, int(logo.height * w / logo.width)), Image.LANCZOS)
    if logo.height > 360: logo = logo.resize((int(logo.width * 360 / logo.height), 360), Image.LANCZOS)
    im.alpha_composite(logo, ((1080 - logo.width) // 2, 760 - logo.height // 2))
    d = ImageDraw.Draw(im); f = ImageFont.truetype(BSD, 58); txt = TAG[r['act']]
    ws = [d.textlength(c, font=f) for c in txt]; tr = 8; tw = sum(ws) + tr * (len(txt) - 1); x = (1080 - tw) / 2
    col = (226, 167, 46) if r['act'] == 'lite' else (232, 232, 236)
    for c, wc in zip(txt, ws): d.text((x, 990), c, font=f, fill=col); x += wc + tr
    bb = im.convert('RGB').point(lambda v: 0).getbbox()
    out = os.path.join(HERE, name + '-cover.jpg'); im.convert('RGB').save(out, quality=93)
    # safe check on the overlay elements only
    ov = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); ov.alpha_composite(logo, ((1080 - logo.width) // 2, 760 - logo.height // 2))
    print('cover', name, ov.getbbox(), 'tag y 990-1060 w', int(tw)); return out

def build(name):
    r = REELS[name]; act = r['act']; cov = cover(name, r); total = 0.5 + r['dur']
    pngs = []
    for k, (kind, txt, size, cy, t0, t1) in enumerate(r['titles']):
        if kind == 'pill': fr = K.pill(txt, size, cy, act=act)
        elif kind == 'hero': fr = K.hero(txt, size, '#FFFFFF', cy, act=act)
        else: fr = K.small(txt, size, cy)
        fn = os.path.join(TMP, f'{name}-t{k}.png'); fr.save(fn); K.check_safe(fr, f'{name}:{txt}')
        # pop scale 1.12 -> 1.0 must also stay inside: check scaled bbox
        bb = fr.getbbox(); cx, cyy = 540, cy; s = 1.12
        sb = (cx + (bb[0] - cx) * s, cyy + (bb[1] - cyy) * s, cx + (bb[2] - cx) * s, cyy + (bb[3] - cyy) * s)
        if sb[0] < 90 or sb[2] > 950 or sb[1] < 430 or sb[3] > 1310: print('  POP FRAME OUTSIDE', [int(v) for v in sb])
        pngs.append((fn, t0, t1, cy))
    inp = f'-loop 1 -t 0.5 -i {cov} -ss {r["ss"]} -t {r["dur"]} -i "{CLIPS}/{r["src"]}.mov"'
    p = ["[0:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[c]",
         "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,eq=contrast=1.06:saturation=1.08,format=yuv420p[m]",
         "[c][m]concat=n=2:v=1:a=0[v0]"]
    last = 'v0'
    for i, (fn, t0, t1, cy) in enumerate(pngs):
        inp += f' -loop 1 -t {total} -i {fn}'; j = i + 2
        p.append(f"[{j}:v]format=rgba,fade=t=in:st={t0}:d=0.10:alpha=1,fade=t=out:st={t1-0.15}:d=0.15:alpha=1,scale=w='trunc(1080*(1+0.12*max(0\\,1-(t-{t0})/0.18))/2)*2':h=-2:eval=frame[q{i}]")
        p.append(f"[{last}][q{i}]overlay=x='540-540*w/1080':y='{cy}-{cy}*w/1080':enable='between(t,{t0},{t1})':eval=frame[o{i}]"); last = f'o{i}'
    p.append(f"[{last}]noise=alls=4:allf=t+u,format=yuv420p[v]")
    d = r['dur']
    p.append(f"[1:a]aresample=48000,highpass=f=75,equalizer=f=180:t=q:w=1:g=-3,equalizer=f=400:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=3,"
             f"equalizer=f=9000:t=q:w=1.5:g=2,afftdn=nr=6:nf=-50,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=150:makeup=2,"
             f"loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=in:d=0.04,afade=t=out:st={d-0.35:.2f}:d=0.35,adelay=500|500,alimiter=limit=0.89,apad[a]")
    fc = os.path.join(TMP, name + '-fc.txt'); open(fc, 'w').write(';'.join(p))
    out = os.path.join(HERE, name + '.mp4')
    subprocess.run(f'ffmpeg -v error -y -threads 4 {inp} -filter_complex_script {fc} -map [v] -map [a] -t {total} -r 30 -c:v libx264 -preset veryfast -crf 19 -c:a aac -b:a 192k -ac 2 -movflags +faststart {out}', shell=True, check=True)
    print('built', out, total)

names = REELS if sys.argv[2] == 'all' else [sys.argv[2]]
for n in names: build(n)
