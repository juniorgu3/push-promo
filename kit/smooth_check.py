#!/usr/bin/env python3
"""Smoothness check for any cut video. Finds what makes an edit feel rough, with the time of each problem.

  python3 kit/smooth_check.py video.mp4 [--song]     (--song: music leads, so cuts should land on the beat)

STUTTER  the picture repeats frames (24 fps clips dropped into 30 fps, or footage stretched to fit)
FREEZE   the picture holds still for 0.25 s or more while the shot should be moving
OFF BEAT a cut lands more than 80 ms from a beat
JOLT     the loudness jumps 9 dB or more right at a cut
Exit code is 1 if anything is flagged. It can't judge whether a shot is good, only whether the edit is clean.
"""
import argparse, subprocess, sys, warnings
import numpy as np
warnings.filterwarnings('ignore'); W, H = 160, 90
ap = argparse.ArgumentParser(); ap.add_argument('f'); ap.add_argument('--song', action='store_true'); a = ap.parse_args()
num, den = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=avg_frame_rate', '-of', 'csv=p=0', a.f], capture_output=True, text=True).stdout.strip().strip(',').split('/')); fps = num / den
g = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a.f, '-vf', f'scale={W}:{H},format=gray', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], capture_output=True).stdout, np.uint8).reshape(-1, H, W)
d = np.array([np.abs(g[i + 1].astype(np.int16) - g[i]).mean() for i in range(len(g) - 1)])
cuts = [i + 1 for i in range(1, len(d) - 1) if d[i] > 12 and d[i] > 3 * max(d[i - 1], d[i + 1], .3)]
y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a.f, '-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
bad = []; t = lambda i: f'{int(i / fps // 60)}:{i / fps % 60:04.1f}'
B = [0] + cuts + [len(g)]; shots = list(zip(B, B[1:]))
for s, e in shots:
    q = d[s:e - 1]
    if len(q) < fps * .8 or np.median(q) < .25: continue                      # cards and still shots are allowed to sit
    low = q < max(.15, .12 * np.median(q)); run = best = at = 0
    for k, v in enumerate(low):
        run = run + 1 if v else 0
        if run > best: best, at = run, k - run + 1
    if best / fps >= .25: bad.append((s + at, 'FREEZE', f'holds still for {best / fps:.1f} s'))
    iso = np.sum(low[1:-1] & ~low[:-2] & ~low[2:]) / max(len(q) - 2, 1)
    if iso > .08: bad.append((s, 'STUTTER', f'{iso * 100:.0f}% repeated frames, through {t(e)}'))
off = 0
if a.song and len(y) and cuts:
    import librosa
    _, b = librosa.beat.beat_track(y=y, sr=22050, units='time', tightness=200)
    if len(b) > 3:
        gap = np.median(np.diff(b)); c = np.array(cuts) / fps; inside = (c > b[0] - gap / 2) & (c < b[-1] + gap / 2)
        for x in np.array(cuts)[inside]:
            o = x / fps - b[np.argmin(abs(b - x / fps))]
            if abs(o) > .08: off += 1; bad.append((x, 'OFF BEAT', f"{abs(o) * 1000:.0f} ms {'late' if o > 0 else 'early'}"))
db = lambda p, q: 20 * np.log10(np.sqrt(np.mean(y[max(int(p * 22050), 0):int(q * 22050)] ** 2) + 1e-9) + 1e-6)
if len(y):
    for x in cuts:
        if x < fps * .7: continue                                                # sound is meant to start after the cover card
        j = db(x / fps, x / fps + .25) - db(x / fps - .25, x / fps)
        if abs(j) >= 9 and max(db(x / fps, x / fps + .25), db(x / fps - .25, x / fps)) > -45: bad.append((x, 'JOLT', f'sound jumps {j:+.0f} dB'))
for i, k, m in sorted(bad): print(f'{t(i):>7}  {k:9} {m}')
n = {k: sum(b[1] == k for b in bad) for k in ('STUTTER', 'FREEZE', 'OFF BEAT', 'JOLT')}
print(f"\n{len(shots)} shots, {len(cuts)} cuts, typical shot {np.median([e - s for s, e in shots]) / fps:.1f} s | " + ', '.join(f'{v} {k.lower()}' for k, v in n.items()))
print('CLEAN' if not bad else 'NEEDS WORK'); sys.exit(bool(bad))
