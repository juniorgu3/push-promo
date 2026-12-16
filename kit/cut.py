#!/usr/bin/env python3
"""Beat-locked cutter: turns picked moments into a smooth cut. Follow with titles, look.py, filmify.py and the checks.

  python3 kit/cut.py plan.json out.mp4
  python3 kit/cut.py digs/x/moments.json out.mp4 --picks 4,11,5 --song song.m4a [--start 30] [--beats 8]
plan.json: {"song": "song.flac", "start": 0, "size": [1080,1920], "fps": 30, "shots": [{"clip": "a.mp4", "in": 2.0, "beats": 8}]}

Rules it enforces, so an edit can't come out rough:
- every cut lands on a beat of the song
- a clip is never slowed down to fill time. If it's too short it gets fewer beats, and says so
- 24 fps clips going into a 30 fps video get real in-between frames, never repeated ones (an all-24 video can stay at fps 24)
- iPhone HDR footage is converted properly, so it doesn't come out grey
- the picture fills the frame, centered on the biggest face when there is one ("x": 0-1 on a shot overrides)
- the song starts and ends with a short fade, at -14 LUFS
"""
import argparse, json, os, subprocess, sys, tempfile, warnings
import numpy as np
warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sh = lambda *c: subprocess.run(c, capture_output=True, text=True)
def info(f):
    p = json.loads(sh('ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-show_format', '-of', 'json', f).stdout); v = p['streams'][0]
    n, d = map(int, v['avg_frame_rate'].split('/')); w, h = v['width'], v['height']
    if any(abs(int(s.get('rotation', 0))) % 180 == 90 for s in v.get('side_data_list', [])): w, h = h, w
    return dict(dur=float(v.get('duration') or p['format']['duration']), fps=n / d, w=w, h=h, hdr=v.get('color_transfer') in ('arib-std-b67', 'smpte2084'))
def face_x(f, s, e):
    import cv2; from dig import model
    xs = []
    for t in np.linspace(s + .2, e - .2, 5):
        b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', f, '-frames:v', '1', '-vf', 'scale=640:-2', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
        if not b: continue
        im = cv2.imdecode(np.frombuffer(b, np.uint8), 1); h, w = im.shape[:2]
        _, fs = cv2.FaceDetectorYN.create(model('yunet.onnx'), '', (w, h), .7).detect(im)
        if fs is not None: q = max(fs, key=lambda z: z[2] * z[3]); xs.append((q[0] + q[2] / 2) / w)
    return float(np.median(xs)) if xs else .5
ap = argparse.ArgumentParser(); ap.add_argument('plan'); ap.add_argument('out'); ap.add_argument('--picks'); ap.add_argument('--song'); ap.add_argument('--start', type=float, default=0)
ap.add_argument('--beats', type=int, default=8); ap.add_argument('--fps', type=int, default=0); a = ap.parse_args()
P = json.load(open(a.plan))
if 'moments' in P:
    if not (a.picks and a.song): sys.exit('With moments.json, give --picks and --song.')
    M = {m['n']: m for m in P['moments']}; P = dict(song=a.song, start=a.start, shots=[dict(clip=M[int(n)]['clip'], **{'in': M[int(n)].get('best_look', M[int(n)]['in'])}, beats=a.beats) for n in a.picks.split(',')])
W, H = P.get('size', [1080, 1920]); FPS = a.fps or P.get('fps', 30)
import librosa
y, sr = librosa.load(P['song'], sr=22050, mono=True); _, b = librosa.beat.beat_track(y=y, sr=sr, units='time', tightness=200)
k = int(np.argmin(abs(b - P.get('start', 0)))); t0 = t = b[k]; tmp = tempfile.mkdtemp(); parts = []; frames = 0
for i, s in enumerate(P['shots']):
    v = info(s['clip']); n = s.get('beats', 8); left = v['dur'] - s.get('in', 0) - .05
    while n > 1 and (k + n >= len(b) or b[k + n] - t > left): n -= 1
    if k + n >= len(b) or b[k + n] - t > left: print(f"shot {i + 1} skipped: too short"); continue
    if n != s.get('beats', 8): print(f"shot {i + 1}: clip only covers {n} beats, not {s.get('beats', 8)}")
    k += n; t = b[k]; nf = round((t - t0) * FPS) - frames; frames += nf
    x = s['x'] if 'x' in s else face_x(s['clip'], s.get('in', 0), s.get('in', 0) + nf / FPS) if v['w'] / v['h'] > W / H * 1.05 else .5
    f = []
    if v['hdr']: f.append('zscale=t=linear:npl=400,tonemap=mobius:desat=0,zscale=p=bt709:t=bt709:m=bt709:r=tv')
    if v['fps'] < FPS * .95: f.append(f'minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none')
    f += [f'fps={FPS}', f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos', f"crop={W}:{H}:'min(max(iw*{x:.3f}-ow/2,0),iw-ow)':(ih-oh)/2", 'setsar=1,format=yuv420p']
    p = os.path.join(tmp, f'{i:03d}.mp4')
    r = sh('ffmpeg', '-y', '-v', 'error', '-ss', f"{s.get('in', 0):.3f}", '-i', s['clip'], '-an', '-vf', ','.join(f), '-frames:v', str(nf), '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', p)
    got = int(sh('ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', p).stdout.strip().strip(',') or 0)
    if got != nf: sys.exit(f'shot {i + 1}: wanted {nf} frames, got {got}. {r.stderr[-300:]}')
    parts.append(p); print(f"shot {i + 1}: {nf / FPS:.2f} s, {n} beats, {os.path.basename(s['clip'])}", flush=True)
if not parts: sys.exit('Nothing to cut.')
L = frames / FPS; open(tmp + '/l.txt', 'w').writelines(f"file '{p}'\n" for p in parts)
r = sh('ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', tmp + '/l.txt', '-ss', f'{t0:.3f}', '-t', f'{L:.3f}', '-i', P['song'], '-map', '0:v', '-map', '1:a',
       '-af', f'afade=t=in:d=0.03,afade=t=out:st={L - .25:.3f}:d=0.25,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
       '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', a.out)
if r.returncode: sys.exit(r.stderr)
print(f'{a.out}: {len(parts)} shots, {L:.1f} s at {FPS} fps')
