#!/usr/bin/env python3
"""Footage digger: goes through raw clips and ranks the best moments, so nobody has to scrub.

  python3 kit/dig.py FOLDER_OR_CLIPS... --out digs/2026-12-20 [--top 24] [--clips] [--deep]

Fast first pass over everything (sound plus key frames), then a close look at only the promising spots.
Jokes: finds a laugh, then backs up to where the setup starts and keeps the whole laugh. Talk: lively lines, cut at full sentences.
Motion: people moving, with camera shake taken out. Music: crowd, singing, guitar, drums.
Stories, one-liners and quips: read out of the words, because nobody has to laugh for a line to be great.
BEST RESULTS, every time: after the run, Claude reads script.txt like a story editor and writes choices.json:
  [{"clip": "IMG_0021", "in": 61.0, "out": 92.5, "kind": "story", "why": "how the first gig went wrong"}]   then  dig.py SAME_FOLDER --out SAME --choose choices.json
What to look for: a hook in the first line, something at stake or a surprise, a detail only this person would know, a clean last line, makes sense with no setup.
Kinds: story, one-liner, quip, joke, heart (a real, feeling moment), talk. Skip inside talk, claims that can't be checked, and anything that puts someone down.
--deep reads every word said, for long interviews or banter, and is slower. script.txt always has what was heard, to pick from by reading.
Makes: moments.json (ranked in/out points), sheet-*.jpg (numbered pictures to pick from), and with --clips
a short preview of each pick. Never changes the footage. Results are cached per clip, so re-runs are quick.
Clips with swearing are marked and left out unless --allow-swearing.
It finds candidates. A person still picks: it can't tell a good joke from a bad one, or hear a wrong note.
Needs: ffmpeg, opencv, numpy, pillow, librosa, faster-whisper, ai-edge-litert. All free, all run locally.
"""
import argparse, glob, hashlib, io, json, os, re, subprocess, sys, time, urllib.request, warnings
import numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
warnings.filterwarnings('ignore')
VERSION = 21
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
    out = {k: np.zeros(n) for k in SOUND}; loud = np.full(n, -90.)
    for s in range(n):
        for hop in (0, 8000):
            x = y[s * 16000 + hop: s * 16000 + hop + 15600]
            if len(x) < 4000: continue
            x = np.pad(x, (0, 15600 - len(x))); loud[s] = max(loud[s], 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-6))
            it.set_tensor(i['index'], (x / max(np.abs(x).max(), .05) * .9).astype(np.float32)); it.invoke(); p = it.get_tensor(oi)[0]
            for k, c in SOUND.items(): out[k][s] = max(out[k][s], float(p[list(c)].max()))
    return out, loud

def faces_of(im, det=[None]):
    h, w = im.shape[:2]
    if det[0] is None: det[0] = cv2.FaceDetectorYN.create(model('yunet.onnx'), '', (w, h), .7)
    det[0].setInputSize((w, h)); _, fs = det[0].detect(im)
    return max([float(x[2] * x[3]) / (w * h) for x in fs], default=0) if fs is not None else 0

def frames(f, args, pre=()):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', *pre, '-i', f, *args, '-f', 'image2pipe', '-c:v', 'mjpeg', '-q:v', '3', '-'], stdout=subprocess.PIPE); buf = b''
    while True:
        d = p.stdout.read(1 << 16); buf += d
        while (e := buf.find(b'\xff\xd9')) >= 0:
            im = cv2.imdecode(np.frombuffer(buf[:e + 2], np.uint8), 1); buf = buf[e + 2:]
            if im is not None: yield im
        if not d: break
    p.wait()

SMALL = 'scale=480:480:force_original_aspect_ratio=decrease:force_divisible_by=2'
def skim(f, n):
    """First pass. Opens only the key frames (about 1 a second on a phone), which is roughly 10x faster than playing the clip."""
    t = [float(x.strip(',')) for x in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pts_time,flags', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.split('\n') if ',K' in x for x in [x.split(',')[0]]]
    R = {'sharp': [], 'light': [], 'face': []}
    for im in frames(f, ['-vf', SMALL, '-fps_mode', 'passthrough'], ['-skip_frame', 'nokey']):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); R['sharp'].append(cv2.Laplacian(cv2.GaussianBlur(g, (3, 3), 0), cv2.CV_64F).var()); R['light'].append(g.mean()); R['face'].append(faces_of(im))
    k = min(len(t), len(R['sharp'])); x = np.arange(n) + .5
    return {a: np.interp(x, sorted(t[:k]), b[:k]) if k else np.zeros(n) for a, b in R.items()}

def closeup(f, s, L):
    """Second pass, only on promising spots: camera shake, and how much the people move once the camera's own motion is removed."""
    prev = None; sh, mv, sp = [], [], []
    for im in frames(f, ['-t', f'{L:.2f}', '-vf', 'fps=8,' + SMALL], ['-ss', f'{s:.2f}']):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); h, w = g.shape; sp.append(cv2.Laplacian(cv2.GaussianBlur(g, (3, 3), 0), cv2.CV_64F).var())
        q = cv2.GaussianBlur(cv2.resize(g, (160, 160 * h // w)), (3, 3), 0).astype(np.float32)
        if prev is not None:
            (dx, dy), c = cv2.phaseCorrelate(prev, q, cv2.createHanningWindow(q.shape[::-1], cv2.CV_32F))
            if c < .05: dx = dy = 0
            sh.append(np.hypot(dx, dy) / 1.6)
            al = cv2.warpAffine(prev, np.float32([[1, 0, dx], [0, 1, dy]]), q.shape[::-1], borderMode=cv2.BORDER_REPLICATE)
            mv.append(float((cv2.absdiff(al, q)[8:-8, 8:-8] > 14).mean()))
        prev = q
    if len(sh) < 4: return dict(shake=9., motion=0., best=s)
    jerk = np.abs(np.diff(sh, prepend=sh[0])) + .5 * np.array(sh); k = min(16, len(sh)); w = np.ones(k) / k
    calm = np.convolve(jerk, w, 'valid'); clear = np.convolve(np.array(sp[1:]) / (max(sp) + 1e-6), w, 'valid')
    return dict(shake=round(float(np.median(sh)), 2), motion=round(float(np.mean(mv)), 3), best=round(s + int(np.argmax(clear - calm * .35)) / 8, 2))

def words(y, s, e):
    """Transcribe just one stretch."""
    from faster_whisper import WhisperModel
    if 'w' not in WM: WM['w'] = WhisperModel('base.en', device='cpu', compute_type='int8', cpu_threads=os.cpu_count())   # quicker, and it drops fewer words in banter than small.en
    seg, _ = WM['w'].transcribe(y[int(s * 16000):int(e * 16000)], word_timestamps=True, vad_filter=True, beam_size=1, condition_on_previous_text=False)
    return [[round(w.start + s, 2), round(w.end + s, 2), w.word.strip(), round(w.probability, 2)] for q in seg for w in q.words if q.no_speech_prob < .6]
WM = {}

smooth = lambda x, w: np.convolve(np.pad(x, (w // 2, w - 1 - w // 2), 'edge'), np.ones(w) / w, 'valid')
def peaks(sc, gap, floor, most):
    out = []
    for i in np.argsort(-sc):
        if sc[i] < floor or len(out) >= most: break
        if all(abs(i - j) >= gap for j in out): out.append(int(i))
    return out

TELL = re.compile(r"\b(one (time|night|day)|back (then|when|in)|years? ago|when (i|we|he|she|they) (was|were|got|first|started)|i remember|i('ll| will) never forget|true story|the story|(and|so) then|turns out|come to find out|ended up|all of a sudden|next thing|(he|she|they|i) (goes|was like|said|says|told|looks? at)|used to|growing up|first (time|gig|song|band)|never knew|nobody knew)\b", re.I)
HEART = re.compile(r"\b(love|proud|miss|lost|dream|scared|cried|family|dad|mom|son|daughter|brother|kids?|thank(s|ful)?|grateful|hard|believe|promise|forever|finally|worth|means? (a lot|everything|the world)|life)\b", re.I)
BITE = re.compile(r"\b(never|always|every|nobody|everybody|nothing|only|worst|best|ever|hell|crazy|damn|stop|just|real|legend\w*|that's (my|what|how|why)|like an? |instead of|not (a|the|my)|if (you|i)|you (can't|don't|gotta|know you))\b", re.I)
DULL = re.compile(r"^(yeah|yep|okay|ok|all right|alright|right|no|so|well|um+|uh+|let's see|here we go|thank you|what|huh|hey|good|cool|one two)\b[\s,.!?]*(yeah|okay|right|here|now|good)?[.!?]?$", re.I)

def sentences(W):
    out, cur = [], []
    for w in W:
        if cur and (w[0] - cur[-1][1] > .7 or cur[-1][2][-1:] in '.?!'): out.append(cur); cur = []
        cur.append(w)
    return [dict(s=c[0][0], e=c[-1][1], t=' '.join(w[2] for w in c), n=len(c), p=float(np.mean([w[3] for w in c]))) for c in out + ([cur] if cur else [])]

def worded(W, laugh, lively):
    """Candidates that live in the words: stories, one-liners and quick comebacks. A first guess only. Reading script.txt and using --choose is what makes it good."""
    S = sentences(W); out = []; at = lambda a, t: float(a[min(max(int(t), 0), len(a) - 1)])
    for i, q in enumerate(S):
        d = q['e'] - q['s']; after = max([at(laugh, q['e'] + k) for k in (0, 1, 2)]); prev = S[i - 1] if i else None
        if not 3 <= q['n'] <= 18 or not .7 <= d <= 8 or q['p'] < .55 or DULL.match(q['t']): continue
        v = .25 + .12 * min(len(BITE.findall(q['t'])), 2) + .12 * min(len(HEART.findall(q['t'])), 2) + .3 * min(after * 4, 1) + .12 * (q['n'] <= 10) + .1 * at(lively, q['s'])
        s0 = q['s']; kind = 'one-liner'
        if prev and q['s'] - prev['e'] < 1.6 and prev['t'].endswith('?') and prev['n'] >= 3: v += .22; s0 = prev['s']; kind = 'quip'      # question, then the comeback: keep both
        if v >= .5: out.append((kind, s0, q['e'], min(v, 1)))
    i = 0
    while i < len(S):                                                              # stories: one person rolling for 10 to 75 seconds
        j = i
        while j + 1 < len(S) and S[j + 1]['s'] - S[j]['e'] < 2.2 and S[j + 1]['e'] - S[i]['s'] < 75: j += 1
        txt = ' '.join(x['t'] for x in S[i:j + 1]); d = S[j]['e'] - S[i]['s']; k = len(TELL.findall(txt)); nw = len(txt.split())
        if d >= 10 and nw / d > 1.3 and k:
            a = next((x for x in range(i, j + 1) if TELL.search(S[x]['t'])), i); a = max(i, a - 1)
            while a < j and DULL.match(S[a]['t']): a += 1
            if S[j]['e'] - S[a]['s'] >= 8: out.append(('story', S[a]['s'], S[j]['e'], min(1, .4 + .1 * min(k, 4) + .06 * min(len(HEART.findall(txt)), 3) + .1 * min(d / 30, 1))))
        i = j + 1
    return out

def study(f, deep):
    st = os.stat(f); c = os.path.join(CACHE, hashlib.md5(f'{os.path.basename(f)}|{st.st_size}|{VERSION}|{deep}'.encode()).hexdigest() + '.json')
    if os.path.exists(c): return json.load(open(c))
    dur, has = probe(f); n = int(dur)
    if n < 2: return None
    with ThreadPoolExecutor(2) as ex:
        eye = ex.submit(skim, f, n); y = audio(f, 16000) if has else np.zeros(n * 16000, np.float32); snd, loud = listen(y, n); v = eye.result()
    lift = np.clip((loud - np.median(loud)) / 12, 0, 1); face = np.clip(np.sqrt(v['face']) / .22, 0, 1); lit = np.clip((v['light'] - 18) / 30, 0, 1)
    focus = np.clip(v['sharp'] / max(np.percentile(v['sharp'], 75), 25), 0, 1); pic = .4 * focus + .25 * lit + .35 * face
    lively = np.clip(np.array([loud[max(0, i - 4):i + 5].std() for i in range(n)]) / 7, 0, 1)          # voices going up and down, not a drone
    music = np.clip(1.6 * np.maximum.reduce([snd['music'], snd['sing'], snd['drums'], snd['guitar']]), 0, 1); m = n / 60
    C = []
    for i in peaks(np.clip(np.sqrt(snd['laugh'] * 2), 0, 1), 8, .42, int(2 + 1.5 * m)): C.append(('joke', i, float(np.clip(np.sqrt(snd['laugh'][i] * 2), 0, 1))))
    for k, g, e in (('crowd', 1.8, .6 + .4 * lift), ('singing', 1.8, .7 + .3 * face), ('guitar', 1.5, .7 + .3 * lift), ('drums', 1.5, .7 + .3 * lift)):
        q = smooth(np.clip(snd[k if k != 'singing' else 'sing'] * g, 0, 1) * e, 3)
        for i in peaks(q * (.7 + .3 * pic), 10, .25, int(1 + .5 * m)): C.append((k, i, float(q[i])))
    q = smooth(np.clip(snd['talk'] * 1.2, 0, 1) * (1 - .8 * music) * (.45 + .3 * lively + .25 * face), 5)
    for i in (range(6, n, 12) if deep else peaks(q, 12, .3, int(1 + m))): C.append(('talk', i, float(q[min(i, n - 1)])))
    for i in peaks(music * (.6 + .4 * lift) * (.5 + .5 * pic), 12, .3, int(1 + m)): C.append(('motion', i, 0.))
    said = []; spans = []
    for k, i, _ in C:
        if k in ('joke', 'talk'): spans.append([max(0, i - (14 if k == 'joke' else 9)), min(dur, i + (5 if k == 'joke' else 9))])
    chat = smooth(snd['talk'], 3) > np.maximum(.22, .9 * snd['sing'])              # everywhere somebody is talking, not singing
    spans += [[max(0, i - 1), min(dur, i + 2)] for i in range(n) if chat[i]]
    spans = [[0, dur]] if deep else sorted(spans); mer = []
    for s, e in spans:
        if mer and s <= mer[-1][1] + 3: mer[-1][1] = max(mer[-1][1], e)
        else: mer.append([s, e])
    if has:
        for s, e in mer: said += words(y, s, e)
    rows = []
    def add(k, s0, e0, ear, txt):
        a, b = int(s0), max(int(s0) + 1, int(np.ceil(e0)))
        rows.append(dict(kind=k, ear=round(ear, 3), **{'in': round(s0, 2), 'out': round(e0, 2)}, says=txt, pic=round(float(pic[a:b].mean()), 3), focus=round(float(focus[a:b].mean()), 3),
                         light=round(float(v['light'][a:b].mean()), 1), face=round(float(v['face'][a:b].max()), 4), hype=round(float(lift[a:b].max()), 2)))
    wd = worded(said, snd['laugh'], lively)
    for kind, per_min in (('story', 1), ('one-liner', 1), ('quip', .7)):
        for k, s, e, val in sorted([x for x in wd if x[0] == kind], key=lambda x: -x[3])[:int(2 + per_min * m)]:
            s, e = max(0, s - .12), min(dur, e + (1.2 if snd['laugh'][min(int(e) + 1, n - 1)] > .08 else .3)); add(k, s, e, val, ' '.join(w[2] for w in said if w[0] >= s - .02 and w[1] <= e + .05))
    for k, i, ear in C:
        if k in ('joke', 'talk'):
            near = [w for w in said if (i - 14 if k == 'joke' else i - 9) <= w[0] <= i + (2.5 if k == 'joke' else 9)]
            if not near: continue
            # start where a thought starts: after a pause, or after the end of a sentence
            p0 = said.index(near[0]); fresh = p0 == 0 or near[0][0] - said[p0 - 1][1] > .45 or said[p0 - 1][2][-1:] in '.?!'
            starts = [j for j in range(len(near)) if (j == 0 and fresh) or j and (near[j][0] - near[j - 1][1] > .45 or near[j - 1][2][-1:] in '.?!')] or [0]
            if k == 'joke':
                ok = [j for j in starts if 2.5 <= i + .5 - near[j][0] <= 14] or [0]; s0 = near[min(ok, key=lambda j: abs(i - near[j][0] - 6.5))][0]; e0 = i + 2
                while e0 < min(n, i + 5) and snd['laugh'][int(e0)] > .08: e0 += 1
            else:
                best = None                                                                      # the tightest run of words, 3 to 9 seconds
                for j in starts:
                    for e in [z for z in range(j + 4, len(near)) if z == len(near) - 1 or near[z][2][-1:] in '.?!' or near[z + 1][0] - near[z][1] > .45]:
                        d = near[e][1] - near[j][0]
                        if 2.5 <= d <= 10:
                            val = sum(w[3] for w in near[j:e + 1]) / d * min(d, 6) ** .5
                            if not best or val > best[0]: best = (val, near[j][0], near[e][1])
                if not best: continue
                s0, e0 = best[1], best[2]
            s0, e0 = max(0, s0 - .12), min(dur, e0 + .2)
            for w in said:
                if w[0] < e0 < w[1]: e0 = min(dur, w[1] + .12)
            txt = ' '.join(w[2] for w in said if w[0] >= s0 - .02 and w[1] <= e0 + .05)
        else: s0 = float(np.clip(i - 4, 0, max(0, dur - 8))); e0 = min(dur, s0 + 8); txt = ''
        if e0 - s0 < 1 or s0 >= dur - 1: continue
        add(k, s0, e0, ear, txt)
    for r in rows: r['pre'] = r['ear'] + .5 * r['pic'] + (.5 if r['kind'] == 'joke' else 0)            # only the best spots earn the slower close look
    told = [r for r in rows if r['kind'] in WORDY]; rows = told + sorted([r for r in rows if r['kind'] not in WORDY], key=lambda r: -r['pre'])[:int(3 + 1.5 * m)]; uniq = {}
    for r in rows: uniq.setdefault((r['in'] // 1.5, r['out'] // 1.5), None)
    for k in uniq:
        s0, e0 = next((r['in'], r['out']) for r in rows if (r['in'] // 1.5, r['out'] // 1.5) == k); uniq[k] = closeup(f, s0, min(e0 - s0, 10))
    for r in rows: r.update(uniq[(r['in'] // 1.5, r['out'] // 1.5)])
    r = dict(dur=dur, rows=rows, said=said); os.makedirs(CACHE, exist_ok=True); json.dump(r, open(c, 'w')); return r

WORDY = ('story', 'one-liner', 'quip')
KINDS = ('joke', 'story', 'one-liner', 'quip', 'heart', 'talk', 'motion', 'crowd', 'singing', 'guitar', 'drums')
def pick(f, r, allow):
    out = []
    for m in r['rows']:
        steady = 1 - np.clip((m['shake'] - 1.2) / 4, 0, 1); move = float(np.clip(m['motion'] / .22, 0, 1)); ear = m['ear']
        if m['kind'] == 'motion': ear = move * (.75 + .25 * m['hype'])
        if m['kind'] == 'motion' and move < .25: continue
        look = .45 * m['pic'] + .4 * steady + .15 * move; sw = bool(SWEAR.search(m['says']))
        if (sw and not allow) or m['light'] < 14: continue
        flags = [a for a, bad in (('soft focus', m['focus'] < .45), ('shaky', steady < .5), ('dark', m['light'] < 30), ('no face', m['face'] == 0), ('swearing', sw)) if bad]
        if 'shaky' in flags and 'soft focus' in flags and m['kind'] not in ('joke', 'talk', *WORDY): continue
        w = .75 if m['kind'] in ('joke', 'talk', *WORDY) else .55                                       # for words the sound matters most
        out.append({'clip': f, 'kind': m['kind'], 'in': m['in'], 'out': m['out'], 'best_look': min(m['best'], m['out'] - .5), 'score': round(100 * (w * ear + (1 - w) * look)), 'says': m['says'], 'watch_for': flags})
    return out

def grab(m, w=360):
    t = min(m['best_look'] + 1, m['out'] - .1)
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', m['clip'], '-frames:v', '1', '-vf', f'scale={w}:{w}:force_original_aspect_ratio=decrease', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
    return Image.open(io.BytesIO(b)).convert('RGB') if b else Image.new('RGB', (w, w))

def sheets(M, out, name='sheet'):
    try: F = lambda s: ImageFont.truetype(next(p for p in (os.path.join(HERE, 'fonts/ttf/itight700.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if os.path.exists(p)), s)
    except StopIteration: F = lambda s: ImageFont.load_default(s)
    for pg in range(0, len(M), 9):
        S = Image.new('RGB', (1160, 1480), '#111'); d = ImageDraw.Draw(S)
        for j, m in enumerate(M[pg:pg + 9]):
            x, y = 20 + j % 3 * 380, 20 + j // 3 * 485; im = grab(m); S.paste(im, (x + (360 - im.width) // 2, y + (360 - im.height) // 2))
            d.rounded_rectangle((x, y, x + 64, y + 52), 8, fill='#C8102E'); d.text((x + 32, y + 26), str(m['n']), font=F(32), fill='white', anchor='mm')
            d.text((x, y + 370), f"{m['kind'].upper()}  {m['score']}", font=F(26), fill='white')
            d.text((x, y + 402), f"{os.path.splitext(os.path.basename(m['clip']))[0][:22]}  {int(m['in'] // 60)}:{m['in'] % 60:04.1f}", font=F(20), fill='#bbb')
            t = m.get('why') or m['says'] or ', '.join(m['watch_for']); f3 = F(19); q = t
            while q and d.textlength(q + '…', font=f3) > 350: q = q[:-1]
            d.text((x, y + 430), t if q == t else q + '…', font=f3, fill='#E9B53B')
        S.save(os.path.join(out, f'{name}-{pg // 9 + 1}.jpg'), quality=88)

def lines(W):
    out = []; cur = []
    for w in W:
        if cur and (w[0] - cur[-1][1] > .6 or cur[-1][2][-1:] in '.?!'): out.append(cur); cur = []
        cur.append(w)
    return '\n'.join(f"{int(c[0][0] // 60)}:{c[0][0] % 60:04.1f}  {' '.join(w[2] for w in c)}" for c in out + ([cur] if cur else []))

def choose(fs, picks, out):
    """Turn picks made by reading script.txt into exact, word-tight moments."""
    keep = []
    for p in picks:
        f = next((f for f in fs if p['clip'] in os.path.basename(f)), None)
        if not f: print('No clip matches', p['clip']); continue
        r = study(f, False) ; W = r['said']; s, e = p['in'], p['out']; S = sentences(W)
        a = min(S, key=lambda q: abs(q['s'] - s), default=None); b = min(S, key=lambda q: abs(q['e'] - e), default=None)
        if a and abs(a['s'] - s) < 1: s = a['s']
        if b and abs(b['e'] - e) < 1: e = b['e']
        s, e = max(0, s - .12), min(r['dur'], e + p.get('tail', .3)); c = closeup(f, s, min(e - s, 10))
        keep.append({'n': len(keep) + 1, 'clip': f, 'kind': p['kind'], 'in': round(s, 2), 'out': round(e, 2), 'best_look': min(c['best'], e - .5), 'score': p.get('rank', 100 - len(keep)), 'why': p.get('why', ''),
                     'says': ' '.join(w[2] for w in W if w[0] >= s - .02 and w[1] <= e + .05), 'watch_for': (['shaky'] if c['shake'] > 3.2 else [])})
    json.dump({'moments': keep}, open(os.path.join(out, 'chosen.json'), 'w'), indent=1); sheets(keep, out, 'chosen'); print(f'{len(keep)} chosen moments in {out}')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', nargs='+'); ap.add_argument('--out', default='digs'); ap.add_argument('--top', type=int, default=27)
    ap.add_argument('--clips', action='store_true'); ap.add_argument('--deep', action='store_true'); ap.add_argument('--allow-swearing', action='store_true'); ap.add_argument('--choose'); a = ap.parse_args()
    fs = sorted({f for s in a.src for f in (glob.glob(os.path.join(glob.escape(s), '**', '*'), recursive=True) if os.path.isdir(s) else [s]) if f.lower().endswith(VID)})
    fs = [f for f in fs if 'junction' not in f.lower() and 'do not post' not in f.lower()]
    if not fs: sys.exit('No video found.')
    if a.choose: return choose(fs, json.load(open(a.choose)), a.out)
    os.makedirs(a.out, exist_ok=True); M = []; tot = 0; T0 = time.time(); script = []
    for f in fs:
        try: r = study(f, a.deep)
        except Exception as e: print(f'SKIPPED {f}: {e}'); continue
        if not r: continue
        tot += r['dur']; script.append(f'\n== {os.path.basename(f)}\n' + lines(r['said'])); m = pick(f, r, a.allow_swearing); M += m; print(f"{os.path.basename(f)}: {r['dur'] / 60:.1f} min, {len(m)} moments", flush=True)
    M.sort(key=lambda m: -m['score'] - (45 if m['kind'] == 'joke' else 30 if m['kind'] == 'story' else 25 if m['kind'] in WORDY else 5 if m['kind'] == 'talk' else 0))          # entertainment first: jokes, then talk
    keep, per = [], {}                                                             # best first, but a mix of kinds and clips
    for cap in (max(2, a.top // 4), 10 ** 6):
        for m in M:
            if len(keep) >= a.top or m in keep: continue
            if any(k['clip'] == m['clip'] and min(k['out'], m['out']) - max(k['in'], m['in']) > 2 for k in keep): continue
            if per.get(m['kind'], 0) >= cap: continue
            keep.append(m); per[m['kind']] = per.get(m['kind'], 0) + 1
    keep.sort(key=lambda m: (KINDS.index(m['kind']), -m['score']))
    for i, m in enumerate(keep, 1): m['n'] = i
    json.dump({'minutes_searched': round(tot / 60, 1), 'moments': keep}, open(os.path.join(a.out, 'moments.json'), 'w'), indent=1)
    open(os.path.join(a.out, 'script.txt'), 'w').write('\n'.join(script))
    sheets(keep, a.out)
    if a.clips:
        for m in keep:
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(m['in']), '-i', m['clip'], '-t', str(m['out'] - m['in']), '-vf', 'scale=720:720:force_original_aspect_ratio=decrease:force_divisible_by=2',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', '-c:a', 'aac', os.path.join(a.out, f"{m['n']:02d}-{m['kind']}.mp4")])
    el = time.time() - T0; print(f'{tot / 60:.1f} minutes of footage searched in {el / 60:.1f} ({tot / max(el, 1):.0f}x faster than watching it). {len(keep)} moments kept: {per}')
if __name__ == '__main__': main()
