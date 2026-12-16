#!/usr/bin/env python3
"""Footage digger: goes through raw clips and ranks the best moments, so nobody has to scrub.

  python3 kit/dig.py FOLDER_OR_CLIPS... --out digs/2026-12-20 [--top 24] [--clips] [--no-speech]

It listens (laughs, crowd, singing, guitar, drums, talking), reads what's said, and looks (faces, focus, shake, light).
Makes: moments.json (ranked in/out points), sheet-*.jpg (numbered pictures to pick from), and with --clips
a short preview of each pick. Never changes the footage. Results are cached per clip, so re-runs are quick.
Clips with swearing are marked and left out unless --allow-swearing.
It finds candidates. A person still picks: it can't tell a good joke from a bad one, or hear a wrong note.
Needs: ffmpeg, opencv, numpy, pillow, librosa, faster-whisper, ai-edge-litert. All free, all run locally.
"""
import argparse, csv, glob, hashlib, io, json, os, re, subprocess, sys, urllib.request, warnings
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
warnings.filterwarnings('ignore')
VERSION = 4
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.expanduser('~/.cache/push-dig')
MODELS = {'yunet.onnx': 'https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx',
          'yamnet.tflite': 'https://huggingface.co/thelou1s/yamnet/resolve/main/lite-model_yamnet_tflite_1.tflite'}
# AudioSet class numbers in YAMNet's 521-class list
SOUND = {'talk': range(0, 6), 'laugh': range(13, 19), 'sing': range(24, 32), 'crowd': [58, 61, 62, 64],
         'guitar': range(134, 142), 'drums': range(156, 169), 'music': [132]}
SWEAR = re.compile(r"\b(f+u+c+k\w*|motherf\w*|sh[i1]t\w*|bullsh\w*|bitch\w*|ass(hole|es)?|god ?damn\w*|dick\w*|cock(sucker)?|pussy|cunt\w*)\b", re.I)
VID = ('.mov', '.mp4', '.m4v')

def model(n):
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, n)
    if not os.path.exists(p): urllib.request.urlretrieve(MODELS[n], p + '.part'); os.replace(p + '.part', p)
    return p

def probe(f):
    p = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f], capture_output=True, text=True).stdout or '{}')
    v = next((s for s in p.get('streams', []) if s['codec_type'] == 'video'), None)
    return (float(p['format']['duration']), any(s['codec_type'] == 'audio' for s in p['streams'])) if v else (0, False)

def audio(f, sr):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32)

def listen(y, n):
    """Per-second score for each sound."""
    from ai_edge_litert.interpreter import Interpreter
    it = Interpreter(model('yamnet.tflite')); i = it.get_input_details()[0]
    it.resize_tensor_input(i['index'], [15600]); it.allocate_tensors(); o = it.get_output_details()
    oi = next(d['index'] for d in o if d['shape'][-1] == 521)
    out = {k: np.zeros(n) for k in SOUND}; loud = np.zeros(n)
    for s in range(n):
        for hop in (0, 8000):
            x = y[s * 16000 + hop: s * 16000 + hop + 15600]
            if len(x) < 4000: continue
            x = np.pad(x, (0, 15600 - len(x))); loud[s] = max(loud[s], 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-6))
            it.set_tensor(i['index'], (x / max(np.abs(x).max(), .05) * .9).astype(np.float32)); it.invoke(); p = it.get_tensor(oi)[0]
            for k, c in SOUND.items(): out[k][s] = max(out[k][s], float(p[list(c)].max()))
    return out, loud

def look(f, n):
    """Per-second focus, shake, light and faces, from 4 small frames a second."""
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'fps=4,scale=480:480:force_original_aspect_ratio=decrease:force_divisible_by=2',
                           '-f', 'image2pipe', '-c:v', 'mjpeg', '-q:v', '3', '-'], stdout=subprocess.PIPE)
    det = None; R = {k: [[] for _ in range(n + 1)] for k in ('sharp', 'shake', 'light', 'face', 'nface')}
    prev = None; buf = b''; k = 0
    while True:
        d = pr.stdout.read(1 << 16)
        if not d: break
        buf += d
        while True:
            e = buf.find(b'\xff\xd9')
            if e < 0: break
            im = cv2.imdecode(np.frombuffer(buf[:e + 2], np.uint8), 1); buf = buf[e + 2:]
            if im is None: continue
            s = min(k // 4, n); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); h, w = g.shape
            R['sharp'][s].append(cv2.Laplacian(cv2.GaussianBlur(g, (3, 3), 0), cv2.CV_64F).var()); R['light'][s].append(g.mean())
            sm = cv2.resize(g, (160, 160 * h // w)).astype(np.float32)
            if prev is not None and prev.shape == sm.shape:
                (dx, dy), c = cv2.phaseCorrelate(prev, sm, cv2.createHanningWindow(sm.shape[::-1], cv2.CV_32F))
                R['shake'][s].append(np.hypot(dx, dy) / 1.6 if c > .05 else 0)     # % of frame width per 1/4 s
            prev = sm
            if k % 2 == 0:
                if det is None: det = cv2.FaceDetectorYN.create(model('yunet.onnx'), '', (w, h), .7)
                det.setInputSize((w, h)); _, fs = det.detect(im)
                fs = [] if fs is None else fs
                R['nface'][s].append(len(fs)); R['face'][s].append(max([float(x[2] * x[3]) / (w * h) for x in fs], default=0))
            k += 1
    pr.wait()
    return {a: np.array([np.median(x) if x else 0 for x in b[:n]]) for a, b in R.items()}

def words(y):
    from faster_whisper import WhisperModel
    global _W
    try: _W
    except NameError: _W = WhisperModel('small.en', device='cpu', compute_type='int8')
    seg, _ = _W.transcribe(y, word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    return [[round(w.start, 2), round(w.end, 2), w.word.strip(), round(w.probability, 2)] for s in seg for w in s.words if s.no_speech_prob < .6]

def study(f, speech):
    st = os.stat(f); key = hashlib.md5(f'{os.path.basename(f)}|{st.st_size}|{VERSION}|{speech}'.encode()).hexdigest()
    c = os.path.join(CACHE, key + '.json')
    if os.path.exists(c): return json.load(open(c))
    dur, has = probe(f); n = int(dur)
    if n < 2: return None
    r = {'dur': dur}; v = look(f, n)
    if has:
        y = audio(f, 16000); snd, loud = listen(y, n); r['words'] = words(y) if speech else []
    else: snd, loud, r['words'] = {k: np.zeros(n) for k in SOUND}, np.full(n, -90.), []
    r.update({k: np.round(a, 4).tolist() for k, a in {**v, **snd, 'loud': loud}.items()})
    os.makedirs(CACHE, exist_ok=True); json.dump(r, open(c, 'w')); return r

smooth = lambda x, w: np.convolve(np.pad(x, (w // 2, w - 1 - w // 2), 'edge'), np.ones(w) / w, 'valid')
KINDS = {'laugh': 6, 'crowd': 6, 'singing': 8, 'guitar': 8, 'drums': 6, 'talking': 8}
def pick(f, r, allow):
    a = {k: np.array(v) for k, v in r.items() if isinstance(v, list) and k != 'words'}; n = len(a['loud']); W = r['words']
    ref = np.percentile(a['sharp'], 75) + 1e-6
    focus = np.clip(a['sharp'] / max(ref, 25), 0, 1); steady = 1 - np.clip((a['shake'] - 1.2) / 4, 0, 1)
    lit = np.clip((a['light'] - 18) / 30, 0, 1); face = np.clip(np.sqrt(a['face']) / .22, 0, 1)
    pic = .25 * focus + .35 * steady + .15 * lit + .25 * face
    lift = np.clip((a['loud'] - np.median(a['loud'])) / 12, 0, 1)                  # louder than the rest of the clip
    say = np.zeros(n)
    for s, e, w, p in W:
        if p > .5: say[min(int(s), n - 1)] += 1
    say = np.clip(say / 3, 0, 1)
    ear = {'laugh': np.clip(a['laugh'] * 2.2, 0, 1), 'crowd': np.clip(a['crowd'] * 1.8, 0, 1) * (.6 + .4 * lift),
           'singing': np.clip(a['sing'] * 1.8, 0, 1) * (.7 + .3 * face), 'guitar': np.clip(a['guitar'] * 1.5, 0, 1) * (1 - .6 * say) * (.7 + .3 * lift),
           'drums': np.clip(a['drums'] * 1.5, 0, 1) * (.7 + .3 * lift), 'talking': say * np.clip(a['talk'] * 1.2, 0, 1) * (.5 + .5 * face)}
    out = []
    for kind, L in KINDS.items():
        L = min(L, n)
        if L < 2: continue
        sc = smooth(.6 * ear[kind] + .4 * pic, L) if kind != 'laugh' else .6 * np.array([ear[kind][max(0, i - 2):i + 2].max() for i in range(n)]) + .4 * smooth(pic, L)
        for i in np.argsort(-sc):
            if smooth(ear[kind], 3)[i] < .22 and kind != 'laugh' or ear[kind][max(0, i - 2):i + 2].max() < .22: continue
            s = int(np.clip(i - (L - 2 if kind == 'laugh' else L // 2), 0, n - L)); e = s + L
            if any(min(e, o['out']) - max(s, o['in']) > 0 for o in out if o['kind'] == kind): continue
            if np.median(a['light'][s:e]) < 14: continue
            s2, e2 = float(s), min(float(e), r['dur'])
            for ws, we, *_ in W:                                                  # never start or end in the middle of a word
                if ws < s2 < we: s2 = max(0, ws - .08)
                if ws < e2 < we: e2 = min(r['dur'], we + .12)
            txt = ' '.join(w for a_, b_, w, p in W if a_ >= s2 - .05 and b_ <= e2 + .05)
            flags = [m for m, bad in (('soft focus', focus[s:e].mean() < .45), ('shaky', steady[s:e].mean() < .5), ('dark', lit[s:e].mean() < .4), ('no face', a['face'][s:e].max() == 0)) if bad]
            if 'shaky' in flags and 'soft focus' in flags: continue
            c0 = range(s, max(s + 1, e - 1)); best = max(c0, key=lambda q: (.6 * steady[q:q + 2].min() + .4 * focus[q:q + 2].min() + .2 * face[q:q + 2].mean()))
            sw = bool(SWEAR.search(txt))
            if sw and not allow: continue
            out.append({'clip': f, 'kind': kind, 'in': round(s2, 2), 'out': round(e2, 2), 'best_look': round(max(float(best), s2), 2), 'score': round(float(sc[i]) * 100), 'says': txt if kind in ('laugh', 'talking') else '',
                        'watch_for': flags + (['swearing'] if sw else [])})
            if sum(o['kind'] == kind for o in out) >= max(2, n // 40): break
    return out

def grab(m, w=360):
    t = min(m['best_look'] + 1, m['out'] - .1)
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', m['clip'], '-frames:v', '1', '-vf', f'scale={w}:{w}:force_original_aspect_ratio=decrease', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
    return Image.open(io.BytesIO(b)).convert('RGB') if b else Image.new('RGB', (w, w))

def sheets(M, out):
    try: F = lambda s: ImageFont.truetype(next(p for p in (os.path.join(HERE, 'fonts/ttf/itight700.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if os.path.exists(p)), s)
    except StopIteration: F = lambda s: ImageFont.load_default(s)
    for pg in range(0, len(M), 9):
        S = Image.new('RGB', (1160, 1480), '#111'); d = ImageDraw.Draw(S)
        for j, m in enumerate(M[pg:pg + 9]):
            x, y = 20 + j % 3 * 380, 20 + j // 3 * 485; im = grab(m); S.paste(im, (x + (360 - im.width) // 2, y + (360 - im.height) // 2))
            d.rounded_rectangle((x, y, x + 64, y + 52), 8, fill='#C8102E'); d.text((x + 32, y + 26), str(m['n']), font=F(32), fill='white', anchor='mm')
            d.text((x, y + 370), f"{m['kind'].upper()}  {m['score']}", font=F(26), fill='white')
            d.text((x, y + 402), f"{os.path.splitext(os.path.basename(m['clip']))[0]}  {int(m['in'] // 60)}:{m['in'] % 60:04.1f}", font=F(20), fill='#bbb')
            t = m['says'] or ', '.join(m['watch_for']); f3 = F(19); q = t
            while q and d.textlength(q + '…', font=f3) > 350: q = q[:-1]
            d.text((x, y + 430), t if q == t else q + '…', font=f3, fill='#E9B53B')
        S.save(os.path.join(out, f'sheet-{pg // 9 + 1}.jpg'), quality=88)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', nargs='+'); ap.add_argument('--out', default='digs'); ap.add_argument('--top', type=int, default=27)
    ap.add_argument('--clips', action='store_true'); ap.add_argument('--no-speech', action='store_true'); ap.add_argument('--allow-swearing', action='store_true'); a = ap.parse_args()
    fs = sorted({f for s in a.src for f in (glob.glob(os.path.join(glob.escape(s), '**', '*'), recursive=True) if os.path.isdir(s) else [s]) if f.lower().endswith(VID)})
    fs = [f for f in fs if 'junction' not in f.lower() and 'do not post' not in f.lower()]
    if not fs: sys.exit('No video found.')
    os.makedirs(a.out, exist_ok=True); M = []; tot = 0
    for f in fs:
        try: r = study(f, not a.no_speech)
        except Exception as e: print(f'SKIPPED {f}: {e}'); continue
        if not r: continue
        tot += r['dur']; m = pick(f, r, a.allow_swearing); M += m; print(f"{os.path.basename(f)}: {r['dur'] / 60:.1f} min, {len(m)} moments", flush=True)
    M.sort(key=lambda m: -m['score'])
    keep, per = [], {}                                                             # best first, but a mix of kinds and clips
    for cap in (max(2, a.top // 5), 10 ** 6):
        for m in M:
            if len(keep) >= a.top or m in keep: continue
            if any(k['clip'] == m['clip'] and min(k['out'], m['out']) - max(k['in'], m['in']) > 2 for k in keep): continue
            if per.get(m['kind'], 0) >= cap: continue
            keep.append(m); per[m['kind']] = per.get(m['kind'], 0) + 1
    keep.sort(key=lambda m: -m['score'])
    for i, m in enumerate(keep, 1): m['n'] = i
    json.dump({'minutes_searched': round(tot / 60, 1), 'moments': keep}, open(os.path.join(a.out, 'moments.json'), 'w'), indent=1)
    sheets(keep, a.out)
    if a.clips:
        for m in keep:
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(m['in']), '-i', m['clip'], '-t', str(m['out'] - m['in']), '-vf', 'scale=720:720:force_original_aspect_ratio=decrease:force_divisible_by=2',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', '-c:a', 'aac', os.path.join(a.out, f"{m['n']:02d}-{m['kind']}.mp4")])
    print(f'{tot / 60:.1f} minutes searched, {len(keep)} moments kept: {per}')
if __name__ == '__main__': main()
