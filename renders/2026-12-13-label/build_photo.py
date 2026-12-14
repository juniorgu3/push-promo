"""Dec 13 2026 label run: photo-story reels from Junior-approved fan photos (Clip Drop approved: true) and his own songs.
Template: Dec 3 reel_kit titles. Cover card 0.5 s (act logo + descriptor, no tagline), then hard cuts on the song
(1.10x punch-in + short white flash per cut, slow push), house look (look.py, Kodachrome), song hook delayed 0.5 s,
then filmify.py for film dirt. Usage: python3 build_photo.py <photo_dir> <name|all>"""
import subprocess, sys, os
sys.path.insert(0, '/home/claude/push-promo/kit'); import reel_kit as K
from look import vf
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps
KIT = '/home/claude/push-promo/kit/'; A = KIT + 'assets/'; SONGS = '/home/claude/push-promo/songs/'
BSD = KIT + 'fonts/fontsource-big-shoulders-display-5.3.0/files/big-shoulders-display-latin-800-normal.woff2'
PH = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); TMP = os.path.join(PH, '..', 'work'); os.makedirs(TMP, exist_ok=True)
LOGO = {'band': 't-jatp-logo-silver.png', 'junior': 't-junior-logo.png'}
DESC = {'band': "HONKY-TONKIN' COUNTRY ROCKIN'", 'junior': 'SINGER · SONGWRITER · GUITARIST'}
SHOT = 1.5  # seconds per photo
SHOT0 = 3.0  # the hook shot holds longer so the words can be read

REELS = {
 # (e) fan love: the fan's own memory is the hook. Photos: Generations Dec 5, all approved: true.
 'band-first-time': dict(act='band', song='whos-gonna-love-me-hook.m4a',
   shots=['1YSSd9HOuWJH6_g9vgCxaOgCAi2lUjPKo', '1GfSInOYqp-rElqnvIIM6FxDJ-SUkcnuY', '1TmBaO_oCgyJXkrCUy68s_3vtn2_sP2BT',
          '1fCJ6mjEZBLTg-PC7dAgfhtXm6DjYFTF7', '1Ijbjbr5mJoqlAqV1gQ5cwvHGR_JbKTMt', '1j-ouRG4PYw345BfZ1NB75J7DrjWlTZ0y',
          '10iTUBD-0UxTzs4TLyB2_v8MT0YLfUKCm', '1v-Fjui-TXAgb5UpmFae0Okvgzq65CQDf'],
   first_y=800,
   titles=[('pill', 'A FAN AT GENERATIONS', 40, 490, 0.6, 3.45),
           ('hero', 'FIRST TIME SEEING', 84, 584, 0.8, 3.45),
           ('hero', 'JUNIOR AND THE PUSH', 84, 674, 1.0, 3.45),
           ('small', "AND CAN'T WAIT TO SEE THEM AGAIN", 23, 750, 1.3, 3.45)]),
 # (b) song spotlight for Steelers week: Pittsburgh, PA over live photos from Generations.
 'band-pittsburgh-pa': dict(act='band', song='pittsburgh-pa-hook.m4a',
   shots=['1t8jdnMOlyRcbeAv9KdWgy1eaz2cPrEJN', '1MeSzlgsvQqjGck8qu1k7L7UnW8BWFJqp', '1F0i6DUDFw_Berx9kp__fGdFq_SbdxHhh',
          '1lp1akrwQSC3QxVUjs0UQbhzuMUTV-emv', '1Sgs_NgHR9t1Ce908xJWj9bJm3wNkhZkZ', '1n16KQysKkKQU1ufoHeh8lfB_MLUgIy60',
          '1uYorNZ0OP8RFYPfhbZXbD3J1EP-A3PoC', '1oyw4RhfB3rQ4kOJH2BqGiXI-3xrBsf6g'],
   first_y=800,
   titles=[('pill', 'STEELERS WEEK', 44, 480, 0.6, 3.45),
           ('hero', 'PITTSBURGH, PA', 118, 600, 0.8, 3.45),
           ('small', 'JUNIOR AND THE PUSH', 28, 712, 1.1, 3.45)]),
}

def load(i):
    return ImageOps.exif_transpose(Image.open(os.path.join(PH, i + '.jpg'))).convert('RGB')

def fill(im):
    bg = ImageOps.fit(im, (1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(34))
    return ImageEnhance.Brightness(bg).enhance(0.35)

def frame(i, y=None):
    im = load(i); out = fill(im); w = 1080; h = int(im.height * w / im.width)
    if h > 1920: w = int(im.width * 1920 / im.height); h = 1920
    yy = (1920 - h) // 2 if y is None else y
    out.paste(im.resize((w, h), Image.LANCZOS), ((1080 - w) // 2, yy)); return out

def spaced(d, txt, f, y, col, tr=8):
    ws = [d.textlength(c, font=f) for c in txt]; x = (1080 - (sum(ws) + tr * (len(txt) - 1))) / 2
    for c, w in zip(txt, ws): d.text((x, y), c, font=f, fill=col); x += w + tr

def cover(name, r):
    im = ImageEnhance.Brightness(ImageOps.fit(load(r['shots'][0]), (1080, 1920)).filter(ImageFilter.GaussianBlur(28))).enhance(0.42).convert('RGBA')
    logo = Image.open(A + LOGO[r['act']]).convert('RGBA'); w = 640
    logo = logo.resize((w, int(logo.height * w / logo.width)), Image.LANCZOS)
    if logo.height > 360: logo = logo.resize((int(logo.width * 360 / logo.height), 360), Image.LANCZOS)
    im.alpha_composite(logo, ((1080 - logo.width) // 2, 760 - logo.height // 2))
    d = ImageDraw.Draw(im); spaced(d, DESC[r['act']], ImageFont.truetype(BSD, 50), 990, (232, 232, 236), 6)
    out = os.path.join(HERE, name + '-cover.jpg'); im.convert('RGB').save(out, quality=93); return out

def build(name):
    r = REELS[name]; act = r['act']; cov = cover(name, r); n = len(r['shots']); total = 0.5 + SHOT0 + (n - 1) * SHOT
    fr_files = []
    for k, sid in enumerate(r['shots']):
        fn = os.path.join(TMP, f'{name}-s{k}.png'); frame(sid, r['first_y'] if k == 0 else None).save(fn); fr_files.append(fn)
    pngs = []
    for k, (kind, txt, size, cy, t0, t1) in enumerate(r['titles']):
        fr = K.pill(txt, size, cy, act=act) if kind == 'pill' else K.hero(txt, size, '#FFFFFF', cy, act=act) if kind == 'hero' else K.small(txt, size, cy)
        fn = os.path.join(TMP, f'{name}-t{k}.png'); fr.save(fn); K.check_safe(fr, f'{name}:{txt}')
        bb = fr.getbbox(); s = 1.12; sb = (540 + (bb[0] - 540) * s, cy + (bb[1] - cy) * s, 540 + (bb[2] - 540) * s, cy + (bb[3] - cy) * s)
        if sb[0] < 90 or sb[2] > 950 or sb[1] < 430 or sb[3] > 1310: print('  POP FRAME OUTSIDE', [int(v) for v in sb])
        pngs.append((fn, t0, t1, cy))
    N = int(SHOT * 30)
    inp = f'-loop 1 -t 0.5 -i {cov}'; p = ["[0:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[c]"]
    for k, fn in enumerate(fr_files):
 
        inp += f' -i {fn}'; NN = int(SHOT0 * 30) if k == 0 else N
        z = "if(lt(on,5),1.10-0.02*on,1.0+0.0006*(on-5))" if k else "1.0+0.0005*on"
        p.append(f"[{k+1}:v]scale=2160:3840,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={NN}:s=1080x1920:fps=30,setsar=1,"
                 + (f"fade=t=in:st=0:d=0.10:color=white," if k else "") + f"format=yuv420p[s{k}]")
    p.append('[c]' + ''.join(f'[s{k}]' for k in range(n)) + f'concat=n={n+1}:v=1:a=0,{vf()},format=yuv420p[v0]')
    last = 'v0'; base = n + 1
    for i, (fn, t0, t1, cy) in enumerate(pngs):
        inp += f' -loop 1 -t {total} -i {fn}'; j = base + i
        p.append(f"[{j}:v]format=rgba,fade=t=in:st={t0}:d=0.10:alpha=1,fade=t=out:st={t1-0.15}:d=0.15:alpha=1,scale=w='trunc(1080*(1+0.12*max(0\\,1-(t-{t0})/0.18))/2)*2':h=-2:eval=frame[q{i}]")
        p.append(f"[{last}][q{i}]overlay=x='540-540*w/1080':y='{cy}-{cy}*w/1080':enable='between(t,{t0},{t1})':eval=frame[o{i}]"); last = f'o{i}'
    p.append(f"[{last}]format=yuv420p[v]")
    inp += f' -i {SONGS}{r["song"]}'; a = base + len(pngs)
    p.append(f"[{a}:a]aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=in:d=0.3,afade=t=out:st={total-1.4:.2f}:d=0.9,adelay=500|500,apad[a]")
    fc = os.path.join(TMP, name + '-fc.txt'); open(fc, 'w').write(';'.join(p))
    raw = os.path.join(TMP, name + '-raw.mp4'); out = os.path.join(HERE, name + '.mp4')
    subprocess.run(f'ffmpeg -v error -y -threads 4 {inp} -filter_complex_script {fc} -map [v] -map [a] -t {total} -r 30 -c:v libx264 -preset veryfast -crf 19 -c:a aac -b:a 192k -ac 2 -movflags +faststart {raw}', shell=True, check=True)
    subprocess.run(['python3', KIT + 'filmify.py', raw, out], check=True)
    print('built', out, total)

names = REELS if sys.argv[2] == 'all' else [sys.argv[2]]
for nm in names: build(nm)
