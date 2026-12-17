#!/usr/bin/env python3
"""Pre-send check for every Reel / Short / TikTok. Run it on the finished file, before Junior sees it.

  python3 kit/check_reel.py draft.mp4 [--cover cover.jpg] [--caption caption.txt] [--best rig] [--out dir]

PASS / FAIL = measured.  LOOK = needs eyes; open the sheets it makes.
Makes <draft>-crops.jpg (every app crop over real frames) and <draft>-vs-best.jpg (draft beside the best post).
Exit code is 1 if anything FAILs. It can't judge taste, faces or guitars, or listen to the mix.
Needs ffmpeg, Pillow, numpy, and tesseract for the text check.
"""
import argparse, json, os, re, subprocess, sys, csv, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
BOX = (90, 430, 950, 1310)          # x0, y0, x1, y1: the band every app crop keeps
TOL = 6                             # px of slack for OCR box edges
FONT = os.path.join(HERE, 'fonts', 'ttf', 'itight700.ttf')
rows = []
def say(state, name, detail): rows.append((state, name, detail))
def run(*c): return subprocess.run(c, capture_output=True, text=True)

def probe(f):
    r = run('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f)
    if r.returncode: sys.exit(f'Cannot read {f}: {r.stderr.strip()}')
    return json.loads(r.stdout)

def frame(f, t):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(t,0):.3f}', '-i', f, '-frames:v', '1', '-f', 'image2pipe',
                        '-c:v', 'png', '-'], capture_output=True)
    return Image.open(io.BytesIO(r.stdout)).convert('RGB') if r.stdout else None

def check_file(f):
    p = probe(f); v = next((s for s in p['streams'] if s['codec_type'] == 'video'), None)
    a = next((s for s in p['streams'] if s['codec_type'] == 'audio'), None)
    if not v: sys.exit('No video stream.')
    dur = float(p['format']['duration']); n, d = map(int, v['avg_frame_rate'].split('/')); fps = n / d if d else 0
    ok = (v['width'], v['height']) == (1080, 1920)
    say('PASS' if ok else 'FAIL', 'Size', f"{v['width']}x{v['height']} (need 1080x1920)")
    say('PASS' if abs(fps - 30) < .05 else 'FAIL', 'Frame rate', f'{fps:.2f} (need 30)')
    say('PASS' if v['codec_name'] == 'h264' else 'FAIL', 'Video codec', v['codec_name'])
    say('PASS' if 7 <= dur <= 60 else 'LOOK', 'Length', f'{dur:.1f} s (normal is 7-60)')
    if not a: say('FAIL', 'Audio', 'no audio track'); return dur, False, ok
    say('PASS' if a['codec_name'] == 'aac' else 'FAIL', 'Audio codec', a['codec_name'])
    return dur, True, ok

def check_audio(f, dur):
    e = run('ffmpeg', '-hide_banner', '-nostats', '-i', f, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
    s = e[e.rfind('Summary:'):]
    i = re.search(r'I:\s+(-?[\d.]+) LUFS', s); pk = re.search(r'Peak:\s+(-?[\d.]+) dBFS', s)
    if i:
        x = float(i[1]); say('PASS' if abs(x + 14) <= 1 else 'FAIL', 'Loudness', f'{x:.1f} LUFS (need -14, give or take 1)')
    else: say('FAIL', 'Loudness', 'silent or unreadable')
    if pk: say('PASS' if float(pk[1]) <= -0.5 else 'FAIL', 'True peak', f'{pk[1]} dB (need -0.5 or lower)')
    e = run('ffmpeg', '-hide_banner', '-nostats', '-i', f, '-vn', '-af', 'silencedetect=n=-45dB:d=0.4', '-f', 'null', '-').stderr
    st = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', e)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', e)]
    gaps = [(max(s, 0), en[k] if k < len(en) else dur) for k, s in enumerate(st)]
    tail = [g for g in gaps if g[1] >= dur - .15]; mid = [g for g in gaps if g not in tail and g[0] > .6]
    say('FAIL' if tail else 'PASS', 'Sound runs to the end', f'goes quiet at {tail[0][0]:.1f} s of {dur:.1f}' if tail else 'yes')
    say('LOOK' if mid else 'PASS', 'Dead air', ', '.join(f'{a:.1f}-{b:.1f} s' for a, b in mid) or 'none')

def check_cover(f, cover):
    # film grain and dust move a little on a still card, so compare small blurred greys
    fr = [frame(f, t) for t in (0, .12, .24, .36)]
    g = [np.asarray(x.convert('L').resize((54, 96), Image.BOX), float) for x in fr if x]
    diff = max((np.abs(a - g[0]).mean() for a in g[1:]), default=99)
    say('PASS' if diff < 2.5 else 'FAIL', 'Opens on a still cover card', f'movement {diff:.1f} in the first 0.36 s (still is under 2.5)')
    if not cover: say('LOOK', 'Cover image', 'no --cover given; export the card as its own 1080x1920 image'); return
    im = Image.open(cover).convert('L')
    say('PASS' if im.size == (1080, 1920) else 'FAIL', 'Cover image size', f'{im.size[0]}x{im.size[1]}')
    # A logo-only cover can't be told apart on the profile grid (Dec 17 2026: Junior couldn't find Rig Check). It needs a title.
    if run('which', 'tesseract').returncode: say('LOOK', 'Cover has a title', 'tesseract missing, check by eye')
    else:
        w = cover_title(Image.open(cover).convert('RGB'))
        say('PASS' if w else 'FAIL', 'Cover has a title', ' '.join(w) if w else 'only the logo or tagline could be read; add the video\'s title in big type')
    d2 = np.abs(np.asarray(im.resize((54, 96), Image.BOX), float) - g[0]).mean()
    say('PASS' if d2 < 14 else 'LOOK', 'Cover matches first frame', f'difference {d2:.1f}')

def words(im, psm='11'):
    b = io.BytesIO(); im.save(b, 'PNG')
    r = subprocess.run(['tesseract', '-', '-', '--psm', psm, 'tsv'], input=b.getvalue(), capture_output=True)
    for w in csv.DictReader(io.StringIO(r.stdout.decode('utf8', 'ignore')), delimiter='\t', quoting=csv.QUOTE_NONE):
        t = (w.get('text') or '').strip()
        if len(re.sub(r'[^A-Za-z0-9]', '', t)) >= 3 and float(w['conf']) >= 80:
            x, y, ww, h = (int(w[k]) for k in ('left', 'top', 'width', 'height')); yield t, (x, y, x + ww, y + h)

BRAND = {'junior', 'and', 'the', 'push', 'almost', 'legendary', 'lite', 'guthrie'}
def cover_title(im):
    """Big words on the cover that aren't the logo or tagline. Reads it plain, then as white-only type."""
    white = Image.fromarray(np.where(np.asarray(im).min(2) > 225, 0, 255).astype('uint8')).convert('RGB')
    best = []
    for v in (im, white):
        for psm in ('6', '11'):
            got = [w for w, b in words(v, psm) if b[3] - b[1] >= 60 and re.sub(r'[^a-z0-9]', '', w.lower()) not in BRAND]
            if len(got) > len(best): best = got
    return best

def check_text(f, dur, step):
    if run('which', 'tesseract').returncode: say('LOOK', 'Text in the safe box', 'tesseract missing, check the crops by eye'); return
    out = {}; seen = set()
    for t in np.arange(.2, dur - .05, step):
        im = frame(f, t)
        if im is None: continue
        for w, b in words(im):
            seen.add(w)
            if b[0] < BOX[0] - TOL or b[1] < BOX[1] - TOL or b[2] > BOX[2] + TOL or b[3] > BOX[3] + TOL:
                out.setdefault(w, (t, b))
    # a sign or amp badge in the footage also reads as text, so this is LOOK, never an automatic FAIL
    if out: say('LOOK', 'Text in the safe box', '; '.join(f'"{w}" at {t:.1f} s x {b[0]}-{b[2]} y {b[1]}-{b[3]}' for w, (t, b) in list(out.items())[:8])
                + '  (fix if it is our text; ignore if it is in the footage)')
    elif seen: say('PASS', 'Text in the safe box', f'{len(seen)} words read, all inside')
    else: say('LOOK', 'Text in the safe box', 'no text could be read, check the crops by eye')

BANNED = ['howdy', 'epic', 'insane', "don't miss it", 'come out and support', 'who else shows up', 'back together', 'nobody asked for', 'frontman', 'since 20']
def check_caption(path, surface):
    c = open(path, encoding='utf8').read().strip(); low = c.lower().replace('\u2019', "'")
    link = re.search(r'https?://\S+|\b[\w-]+(\.[\w-]+)*\.(com|care|app|co|net|org|link)\b', low)
    if surface in ('instagram', 'tiktok'):
        say('LOOK', 'Caption link', f'{surface} captions are not tappable: confirm the bio link, and say so to Junior')
    else: say('PASS' if link else 'FAIL', 'Caption link', link[0] if link else 'no link')
    say('PASS' if '@' in c else 'LOOK', 'Caption tags', 'has an @mention' if '@' in c else 'no @mention')
    bad = [b for b in BANNED if re.search(r'(?<!\w)' + re.escape(b), low)]
    say('FAIL' if bad else 'PASS', 'Caption wording', 'remove: ' + ', '.join(bad) if bad else 'no banned phrases')
    say('PASS' if len(c.splitlines()[0]) <= 90 else 'LOOK', 'First line', f'{len(c.splitlines()[0])} characters (over 90 hides behind "more")')

def label(im, txt):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, im.width, 34), fill=(20, 20, 22)); d.text((8, 6), txt, font=ImageFont.truetype(FONT, 20), fill='white'); return im

def crop_sheet(f, dur, out):
    ts = [.2, dur * .25, dur * .5, dur * .75, dur - .4]; sheet = Image.new('RGB', (5 * 280, 34 + 480 + 34 + 338 + 34 + 270), 'white')
    for k, t in enumerate(ts):
        im = frame(f, t).resize((1080, 1920)); x = k * 280
        o = im.copy(); d = ImageDraw.Draw(o, 'RGBA')
        for r, c in (((0, 0, 1080, 230), (0, 0, 0, 120)), ((0, 1340, 1080, 1920), (0, 0, 0, 120)), ((950, 840, 1080, 1340), (0, 60, 255, 90))): d.rectangle(r, fill=c)
        d.rectangle(BOX, outline=(255, 220, 0, 255), width=5)
        y = 0
        for part, h, name in ((o, 480, f'Full screen {t:.1f}s'), (im.crop((0, 285, 1080, 1635)), 338, 'Feed 4:5'), (im.crop((0, 420, 1080, 1500)), 270, 'Grid 1:1')):
            c = Image.new('RGB', (278, 34 + h), 'white'); p = part.resize((round(part.width * h / part.height), h)); c.paste(p, ((278 - p.width) // 2, 34))
            sheet.paste(label(c, name), (x, y)); y += 34 + h
    sheet.save(out, quality=90)

def best_sheet(f, dur, key, out):
    w = json.load(open(os.path.join(ROOT, 'learnings', 'winners.json')))['winners']
    b = next((x for x in w if x['key'] == key), None)
    if not b: say('LOOK', 'Side by side', f'no winner called {key}; choose from ' + ', '.join(x['key'] for x in w)); return
    if not b.get('file'): say('LOOK', 'Side by side', f'the {key} winner has no file saved in the repo yet, so no sheet was made'); return
    bf = os.path.join(ROOT, b['file'])
    if not os.path.exists(bf): say('LOOK', 'Side by side', f"{b['file']} is missing"); return
    bd = float(probe(bf)['format']['duration']); sheet = Image.new('RGB', (6 * 240, 2 * (34 + 424)), 'white')
    for r, (src, dd, name) in enumerate(((f, dur, 'NEW DRAFT'), (bf, bd, f"BEST: {b['name']}"))):
        for k in range(6):
            t = .2 + (dd - .6) * k / 5; c = Image.new('RGB', (238, 458), 'white'); c.paste(frame(src, t).resize((238, 424)), (0, 34))
            sheet.paste(label(c, name if k == 0 else f'{t:.1f}s'), (k * 240, r * 458))
    sheet.save(out, quality=90); say('LOOK', 'Side by side', f"do they belong in the same feed? {b['why']}")

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('--cover'); ap.add_argument('--caption')
    ap.add_argument('--surface', default='facebook', choices=['facebook', 'instagram', 'tiktok', 'youtube']); ap.add_argument('--best', default='rig')
    ap.add_argument('--out'); ap.add_argument('--step', type=float, default=.5, help='seconds between text checks'); a = ap.parse_args()
    out = a.out or os.path.dirname(os.path.abspath(a.video)); os.makedirs(out, exist_ok=True); stem = os.path.join(out, os.path.splitext(os.path.basename(a.video))[0])
    dur, has, sized = check_file(a.video)
    if has: check_audio(a.video, dur)
    check_cover(a.video, a.cover)
    if sized: check_text(a.video, dur, a.step)
    if a.caption: check_caption(a.caption, a.surface)
    crop_sheet(a.video, dur, stem + '-crops.jpg'); best_sheet(a.video, dur, a.best, stem + '-vs-best.jpg')
    for s, n, d in rows: print(f'{s:4}  {n}: {d}')
    f = sum(r[0] == 'FAIL' for r in rows); made = [p for p in (stem + '-crops.jpg', stem + '-vs-best.jpg') if os.path.exists(p)]
    print(f"\n{'NOT READY' if f else 'MEASURED CHECKS PASS'}: {f} to fix, {sum(r[0]=='LOOK' for r in rows)} to look at\nSheets: {', '.join(made)}")
    sys.exit(1 if f else 0)
