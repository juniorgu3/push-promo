#!/usr/bin/env python3
"""Finishing editor: turns dug-up moments into a finished vertical Reel with captions, camera moves, transitions and sound.

  python3 kit/studio.py plan.json out.mp4
{"style": "rig", "look": "kodachrome" or null, "film": true, "cover": {"text": "THE|DULCITONES", "at": 2.0}, "music": null,
 "sfx": "ends" | "cuts" | "none",
 "shots": [{"clip": "a.mp4", "in": 6.8, "out": 21.6, "lines": [[6.9, 8.1, "That's my password"]], "move": "push", "cut": "whip", "tight": true, "punch": "FACE"}]}
style  rig (house Anton) | poster70 | hatch | marker | roadcase | marquee
move   push | pull | punch | hold      cut (into this shot)   hard | whip | zoom | flash | burn
lines  [start, end, text] in clip time. Read them against the sound first; captions are never guessed on screen
tight  drops dead pauses over 0.45 s (never laughs or playing), and changes the framing at each so it doesn't look like a skip
see    {"clip", "in"}: show a different picture while this shot's sound keeps going, for when the line is great and the camera wasn't
y      caption height, if the automatic one sits wrong
punch  a word that lands big. Sound: "ends" keeps effects to the first and last second (the rule for show footage); "cuts" is for comedy and talk
Text stays in x 90-950, y 430-1310, picks the side of the band that keeps off faces, and never hides a face. It can't see guitars: check those.
Fonts are SIL Open Font License or Apache. Sounds in kit/sfx are CC0 (SFX Kit by Wyzowl). Both are fine for commercial use.
"""
import json, os, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000; X0, Y0, X1, Y1 = 90, 430, 950, 1310
F = lambda n: os.path.join(HERE, 'fonts', 'ttf', n + '.ttf')
#        font, size, plain color, spoken-word color, edge color, shadow offset, capitals, tilt
STYLE = {'rig': ('anton', 104, '#FFFFFF', '#FFD23F', '#C42A1E', 7, True, 0), 'poster70': ('shrikhand', 92, '#FFF1D0', '#FF9A3C', '#7A2A12', 6, False, -3),
         'hatch': ('alfa-slab-one', 84, '#F6EEDC', '#F2B632', '#16243F', 6, True, 0), 'marker': ('permanent-marker', 92, '#FFFFFF', '#FFE14A', '#141414', 5, True, -2),
         'roadcase': ('saira-stencil-one', 92, '#FFFFFF', '#FFC400', '#141414', 5, True, 0), 'marquee': ('big-shoulders-display', 124, '#FFFFFF', '#FFB42E', '#141414', 5, True, 0)}
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
ease = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3

def text_img(words, hot, st, size=None):
    """One caption card as RGBA. hot = index of the word being said."""
    fn, sz, c0, c1, edge, off, caps, tilt = STYLE[st]; sz = size or sz; words = [w.upper() if caps else w for w in words]
    while True:
        f = ImageFont.truetype(F(fn), sz); sp = f.getlength(' ') * 1.05; rows = [[]]; x = 0
        for i, w in enumerate(words):
            l = f.getlength(w)
            if rows[-1] and x + l > X1 - X0 - 40: rows.append([]); x = 0
            rows[-1].append((i, w, x, l)); x += l + sp
        if len(rows) == 2:                                                     # even out the two lines, so no word is left hanging
            ln = [f.getlength(w) for w in words]; k = min(range(1, len(words)), key=lambda k: max(sum(ln[:k]) + sp * (k - 1), sum(ln[k:]) + sp * (len(ln) - k - 1))); rows = []
            for lo, hi in ((0, k), (k, len(words))):
                x = 0; rows.append([])
                for i in range(lo, hi): rows[-1].append((i, words[i], x, ln[i])); x += ln[i] + sp
        if len(rows) <= 2 and max(r[-1][2] + r[-1][3] for r in rows) <= X1 - X0 - 40: break
        sz -= 4
    lh = int(sz * 1.14); pad = 40; ww = int(max(r[-1][2] + r[-1][3] for r in rows)) + pad * 2; im = Image.new('RGBA', (ww, lh * len(rows) + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, r in enumerate(rows):
        x0 = (ww - (r[-1][2] + r[-1][3])) / 2
        for p in (0, 1):
            for i, w, x, l in r:
                q = (x0 + x, pad + k * lh - sz * .1)
                if p == 0: d.text((q[0] + off, q[1] + off), w, font=f, fill=hx(edge) + (255,), stroke_width=5, stroke_fill=hx(edge) + (255,))
                else: d.text(q, w, font=f, fill=hx(c1 if i == hot else c0) + (255,), stroke_width=2, stroke_fill=hx(edge) + (255,))
    return np.array(im.rotate(tilt, expand=True, resample=Image.BICUBIC) if tilt else im)

def stamp(fr, im, cx, cy, s=1.0, a=1.0):
    if s != 1: im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    h, w = im.shape[:2]; x, y = int(cx - w / 2), int(cy - h / 2); xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if xb <= xa or yb <= ya: return
    q = im[ya - y:yb - y, xa - x:xb - x]; al = (q[..., 3:].astype(np.float32) / 255 * a); r = fr[ya:yb, xa:xb]; r[:] = (r * (1 - al) + q[..., :3][..., ::-1] * al).astype(np.uint8)

def sound(f, s=None, e=None, clean=False):
    af = ['highpass=f=75', 'equalizer=f=180:t=q:w=1:g=-2', 'equalizer=f=400:t=q:w=1.2:g=-2', 'equalizer=f=3000:t=q:w=1:g=2.5', 'equalizer=f=9000:t=q:w=1:g=2', 'afftdn=nr=8:nf=-35', 'acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2'] if clean else ['anull']
    c = ['ffmpeg', '-v', 'error'] + (['-ss', f'{s:.4f}', '-t', f'{e - s:.4f}'] if s is not None else []) + ['-i', f, '-vn', '-af', ','.join(af), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()

def tighten(s):
    """Split a talk shot at dead pauses: quiet, nobody talking, nobody laughing."""
    a, b = s['in'], s['out']
    if not s.get('tight'): return [(a, b)]
    y = sound(s['clip'], a, b).mean(1); hop = SR // 50; r = 20 * np.log10(np.sqrt(np.convolve(y ** 2, np.ones(hop * 5) / (hop * 5), 'same')[::hop]) + 1e-5)
    quiet = r < np.percentile(r, 90) - 20; out = []; st = None; t0 = a
    for i, q in enumerate(list(quiet) + [False]):
        if q and st is None: st = i
        if not q and st is not None:
            if (i - st) / 50 > .45:
                p, n = a + st / 50 + .12, a + i / 50 - .1
                if p - t0 > .6 and b - n > .6: out.append((t0, p)); t0 = n
            st = None
    return out + [(t0, b)]

def faces(clip, t):
    from dig import model
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', clip, '-frames:v', '1', '-vf', f'scale={W // 2}:{H // 2}:force_original_aspect_ratio=increase,crop={W // 2}:{H // 2}', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
    if not b: return []
    _, fs = cv2.FaceDetectorYN.create(model('yunet.onnx'), '', (W // 2, H // 2), .6).detect(cv2.imdecode(np.frombuffer(b, np.uint8), 1))
    return [] if fs is None else [tuple(float(v) * 2 for v in z[:4]) for z in fs]

def vchain(clip):
    from cut_info import info
    v = info(clip); f = ['zscale=t=linear:npl=400,tonemap=mobius:desat=0,zscale=p=bt709:t=bt709:m=bt709:r=tv'] if v['hdr'] else []
    if v['fps'] < FPS * .95: f.append(f'minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none')
    return ','.join(f + [f'fps={FPS}', f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos', f'crop={W}:{H}', 'format=bgr24'])

def edge_fx(fr, kind, t, side):
    """t runs 0 to 1 toward the cut on the way out (side 0) and 1 to 0 on the way in (side 1)."""
    if kind == 'hard' or t <= 0: return fr
    if kind == 'whip':
        dx = int((-1 if side == 0 else 1) * t ** 2 * W * .55); fr = cv2.warpAffine(fr, np.float32([[1, 0, dx], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT); return cv2.blur(fr, (int(6 + 190 * t), 1))
    if kind == 'zoom':
        s = 1 + (.5 if side == 0 else .35) * t ** 2; fr = cv2.warpAffine(fr, np.float32([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]]), (W, H)); k = int(2 + 26 * t) | 1; return cv2.blur(fr, (k, k))
    if kind == 'flash': return cv2.addWeighted(fr, 1 - .85 * t, np.full_like(fr, 245), .85 * t, 0)
    yy = np.linspace(1.15, .35, H, dtype=np.float32)[:, None] * np.linspace(.5, 1.2, W, dtype=np.float32)[None]                       # burn: a warm light leak
    return np.clip(fr + (yy * t * 235)[..., None] * np.float32([.18, .55, 1.0]), 0, 255).astype(np.uint8)

def main():
    P = json.load(open(sys.argv[1])); out = sys.argv[2]; st = P.get('style', 'rig'); N_FX = 4
    segs = []
    for s in P['shots']:
        for j, (a, b) in enumerate(tighten(s)): segs.append(dict(s, a=a, b=a + round((b - a) * FPS) / FPS, cut=s.get('cut', 'hard') if j == 0 else 'hard', zoom=[1.0, 1.14, 1.06][j % 3]))
    cover = P.get('cover'); lead = FPS // 2 if cover else 0; total = lead + sum(round((g['b'] - g['a']) * FPS) for g in segs)
    tmp = out + '.v.mp4'
    vf = []
    if P.get('look'):
        os.environ['PUSHLOOK'] = P['look']; from look import vf as lv; vf = ['-vf', lv() + ',format=yuv420p']
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *vf, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    A = np.zeros((int(total / FPS * SR) + SR, 2), np.float32); marks = []; pos = lead
    if cover:
        g = P['shots'][0]; b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(cover.get('at', g['in'])), '-i', cover.get('clip', g['clip']), '-frames:v', '1', '-vf', vchain(cover.get('clip', g['clip'])), '-f', 'rawvideo', '-'], capture_output=True).stdout
        fr = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy(); fr = (fr * .62).astype(np.uint8)
        rows = cover['text'].split('|'); ims = [text_img([r], 0 if i == len(rows) - 1 else -1, st, 190) for i, r in enumerate(rows)]; hh = [i.shape[0] - 62 for i in ims]; y = cover.get('y', 900) - sum(hh) / 2
        for im, h in zip(ims, hh): stamp(fr, im, 520, y + h / 2); y += h
        if cover.get('logo'):                                                  # logo sits under the title, clear of faces
            lg = Image.open(os.path.join(HERE, 'assets', cover['logo'])).convert('RGBA'); lg = lg.crop(lg.getbbox()); lg = lg.resize((430, int(430 * lg.height / lg.width)), Image.LANCZOS); stamp(fr, np.array(lg), 520, y + lg.height / 2 + 50)
        for _ in range(lead): enc.stdin.write(fr.tobytes())
        cv2.imwrite(os.path.splitext(out)[0] + '-cover.jpg', fr, [1, 94])
    for gi, g in enumerate(segs):
        n = round((g['b'] - g['a']) * FPS); sty = g.get('style', st); see = g.get('see') or {}; pf, pa = see.get('clip', g['clip']), see.get('in', g['in']) + g['a'] - g['in'] if see else g['a']
        fb = [z for t in np.linspace(pa + .1, pa + g['b'] - g['a'] - .1, 4) for z in faces(pf, t)]
        big = max(fb, key=lambda z: z[2] * z[3]) if fb else (W * .35, H * .3, W * .3, H * .15); fx, fy = big[0] + big[2] / 2, big[1] + big[3] / 2
        cap_y = min((1130, 560, 880), key=lambda y: (sum(max(0, min(z[1] + z[3], y + 130) - max(z[1], y - 130)) for z in fb) * 10, -y))
        cap_y = g.get('y', cap_y); caps = []
        for s0, e0, txt in g.get('lines', []):                                  # break lines into cards of up to 4 words, timed by word length
            ws = txt.split(); L = np.array([len(w) + 2 for w in ws], float); t = s0 + np.concatenate([[0], np.cumsum(L)]) / L.sum() * (e0 - s0); i = 0
            while i < len(ws):
                j = i + 1
                while j < len(ws) and j - i < 4 and sum(map(len, ws[i:j + 1])) <= 18 and ws[j - 1][-1] not in '.?!,': j += 1
                if len(ws) - j == 1 and j - i < 5: j += 1
                caps.append((t[i], t[j], ws[i:j], t[i:j + 1])); i = j
        pc = {}; pun = str(g.get('punch') or '').upper(); dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{pa:.4f}', '-i', pf, '-frames:v', str(n), '-vf', vchain(pf), '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
        nxt = segs[gi + 1]['cut'] if gi + 1 < len(segs) else 'hard'; last = None; hit = None
        for k in range(n):
            b = dec.stdout.read(W * H * 3)
            if len(b) == W * H * 3: last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            elif last is None: sys.exit(f'No picture in {g["clip"]} at {g["a"]}')
            t = g['a'] + k / FPS; p = k / max(n - 1, 1); mv = g.get('move', 'push'); z = g['zoom'] * {'push': 1 + .07 * p, 'pull': 1.08 - .07 * p, 'punch': 1 + .12 * ease((k - n * .55) / 5), 'hold': 1.0}[mv]
            live = next((c for c in caps if c[0] <= t < c[1]), None); slam = live is not None and pun and any(w.upper().strip('.,?!') == pun for w in live[2])
            if slam and hit is None: hit = k; marks.append(('punch', pos + k))
            sx = sy = 0
            if hit is not None and k - hit < 8: q = 1 - (k - hit) / 8; z *= 1 + .06 * q; sx, sy = 9 * q * np.sin(k * 2.6), 9 * q * np.cos(k * 3.1)
            tx = np.clip(W / 2 - z * (fx * .5 + W * .25), W * (1 - z), 0) + sx; ty = np.clip(H * .42 - z * (fy * .6 + H * .168), H * (1 - z), 0) + sy
            fr = cv2.warpAffine(last, np.float32([[z, 0, tx], [0, z, ty]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) if z != 1 else last.copy()
            if k < N_FX and gi: fr = edge_fx(fr, g['cut'], 1 - k / N_FX, 1)
            if n - k <= N_FX: fr = edge_fx(fr, nxt, 1 - (n - k - 1) / N_FX, 0)
            if live:
                hot = int(np.searchsorted(live[3], t, 'right') - 1); key = (id(live), hot, bool(slam))
                if key not in pc: pc[key] = text_img(live[2], hot, sty, int(STYLE[sty][1] * 1.35) if slam else None)
                q = (t - live[0]) * FPS; s = .72 + .34 * ease(q / 4) if q < 4 else 1.06 - .06 * ease((q - 4) / 4); stamp(fr, pc[key], 520, cap_y, s, min(1, .35 + q / 3))
            enc.stdin.write(fr.tobytes())
        dec.stdout.close(); dec.wait()
        y = sound(g['clip'], max(g['a'] - .02, 0), g['b'] + .02, True); i0 = int(pos / FPS * SR) - int((g['a'] - max(g['a'] - .02, 0)) * SR); r = int(.03 * SR); env = np.ones(len(y), np.float32); env[:r] *= np.linspace(0, 1, r); env[-r:] *= np.linspace(1, 0, r)
        i1 = max(i0, 0); y, env = y[i1 - i0:], env[i1 - i0:]; m = min(len(y), len(A) - i1)
        q = np.sqrt(np.convolve(y.mean(1) ** 2, np.ones(4800) / 4800, 'same')); lv = np.percentile(q, 85) + 1e-5; gain = np.clip(.13 / lv, .35, 3.2)             # even out quiet and loud talkers
        A[i1:i1 + m] += np.tanh(y[:m] * gain * 1.1) / 1.1 * env[:m, None]
        if gi and g['cut'] != 'hard': marks.append((g['cut'], pos))
        pos += n
    enc.stdin.close(); enc.wait(); A = A[:int(total / FPS * SR)]; mode = P.get('sfx', 'ends')
    def put(name, frame, gain, sync=0.0):
        y = sound(os.path.join(HERE, 'sfx', name)); i = int((frame / FPS - sync) * SR); c = max(0, -i); y = y[c:]; i = max(i, 0); m = min(len(y), len(A) - i)
        if m > 0: A[i:i + m] += y[:m] * gain
    if P.get('music'):
        mu = sound(P['music'], P.get('music_in', 0), P.get('music_in', 0) + total / FPS); m = min(len(mu), len(A)); e = np.abs(A[:m]).max(1); w = SR // 4; lvl = np.sqrt(np.convolve(e ** 2, np.ones(w) / w, 'same')); duck = 1 - .72 * np.clip(lvl / .06, 0, 1); A[:m] += mu[:m] * (duck * P.get('music_gain', .35))[:, None]
    peak = lambda f: float(np.argmax(np.abs(sound(os.path.join(HERE, 'sfx', f)).mean(1)))) / SR
    if mode != 'none':
        if cover: put('whoosh-fast-medium.wav', lead, .35, peak('whoosh-fast-medium.wav')); put('impact-medium-firm.wav', lead, .3, peak('impact-medium-firm.wav'))
        for k, f in marks:
            if mode == 'cuts' or f > total - FPS:
                n, v = {'whip': ('whoosh-fast-hard.wav', .3), 'zoom': ('whoosh-fast-medium.wav', .3), 'flash': ('pop-medium-in.wav', .14), 'burn': ('whoosh-medium-soft.wav', .3), 'punch': ('impact-heavy-firm.wav', .42)}[k]; put(n, f, v, peak(n))
    r = int(.12 * SR); A[-r:] *= np.linspace(1, 0, r)[:, None]
    wav = out + '.wav'; import wave; w = wave.open(wav, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(A / max(1, np.abs(A).max()), -1, 1) * 32767).astype('<i2').tobytes()); w.close()
    ln = 'loudnorm=I=-14:TP=-1.5:LRA=11'; e = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', ln + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; j = json.loads(e[e.rindex('{'):e.rindex('}') + 1])
    ln += f":measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}"
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', ln + ',alimiter=limit=0.84:level=false,aresample=48000', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], check=True); os.remove(tmp); os.remove(wav)
    if P.get('film'): o2 = out + '.f.mp4'; subprocess.run([sys.executable, os.path.join(HERE, 'filmify.py'), out, o2], check=True); os.replace(o2, out)
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; lu = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])
    o2 = out + '.l.mp4'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out, '-c:v', 'copy', '-af', f'volume={-14 - lu:.2f}dB,aresample=192000,alimiter=limit=0.8:level=false,aresample={SR}', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', o2], check=True); os.replace(o2, out)
    if cover: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '0.1', '-i', out, '-frames:v', '1', '-q:v', '2', os.path.splitext(out)[0] + '-cover.jpg'])
    print(f'{out}: {total / FPS:.1f} s, {len(segs)} pieces from {len(P["shots"])} shots, sound marks {marks}')
if __name__ == '__main__': main()
