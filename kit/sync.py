#!/usr/bin/env python3
"""Board sync: lines phone and Fan Drop clips up with the X32 board recording by sound,
then gives each clip the clean board mix with a little of the phone's crowd noise under it.

  python3 kit/sync.py board.wav clips/*.mp4 --out synced/              # find where each clip sits
  python3 kit/sync.py board.wav clips/*.mp4 --out synced/ --render     # also make the new-audio videos
  python3 kit/sync.py board.wav clips/*.mp4 --out synced/ --render --crowd 0.35

How it works: both sounds are turned into a "hit map" (drum hits, strums, claps, cheers), the
clip's map is slid along the whole board recording to find where it fits, then the spot is
tightened to the exact millisecond on the raw sound.

What it writes to --out:
- sync.json: for every clip, where it starts in the board recording (seconds), a match score, and ok/LOOK
- with --render: <clip>-board.mp4 = the same picture, sound = board mix + phone crowd (--crowd, default 0.25),
  loudness -14 LUFS, same length as the clip. Picture is copied, not re-encoded, so look.py/filmify.py
  and the other kit steps still run after this.

Rules:
- LOOK means the match is weak (clip from another night, mostly talking over a quiet board, or the
  board wasn't recording then). Never use a LOOK clip's board audio without checking it by eye and ear.
- The board recording must cover the clip. A clip hanging off the start or end is marked LOOK.
- The board 2-track from the X32 front USB is a WAV; any length works (the X32 caps a file at about 3 hours).
- Board mixes only hold what's miked. If amps aren't miked in a small room, raise --crowd so the phone fills in.

Needs: ffmpeg, numpy, scipy.
"""
import argparse, json, os, subprocess, sys
import numpy as np
from scipy.signal import fftconvolve

SR = 8000          # analysis sample rate
HOP = 80           # 10 ms frames for the hit map


def load(path, sr=SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True).stdout
    if not raw:
        raise SystemExit(f'No sound found in {path}')
    return np.frombuffer(raw, np.float32)


def hitmap(x):
    """Spectral-flux onset strength, 10 ms frames, normalized. Robust to EQ and level differences.
    Worked in 1-minute chunks so a 3-hour board recording fits in memory."""
    n = 512
    frames = 1 + max(0, (len(x) - n) // HOP)
    win = np.hanning(n).astype(np.float32)
    out = np.empty(frames, np.float32); prev = None; step = 6000
    for f0 in range(0, frames, step):
        f1 = min(frames, f0 + step)
        idx = np.arange(n)[None, :] + HOP * np.arange(f0, f1)[:, None]
        spec = np.abs(np.fft.rfft(x[idx] * win, axis=1))
        bands = np.log1p(100 * spec[:, 2:200].reshape(f1 - f0, -1, 6).mean(axis=2))
        first = bands[:1] if prev is None else prev
        out[f0:f1] = np.maximum(np.diff(bands, axis=0, prepend=first), 0).sum(axis=1)
        prev = bands[-1:]
    flux = out.astype(np.float64)
    flux -= np.convolve(flux, np.ones(50) / 50, 'same')   # remove slow loudness swings
    flux = np.maximum(flux, 0)
    return (flux - flux.mean()) / (flux.std() + 1e-9)


def locate(board, clip):
    hb, hc = hitmap(board), hitmap(clip)
    if len(hc) < 100:
        return None, 0.0, 0.0
    corr = fftconvolve(hb, hc[::-1], 'valid') / len(hc)
    if len(corr) == 0:
        return None, 0.0, 0.0
    k = int(np.argmax(corr))
    # score = how closely the two hit maps line up at the best spot (0 = no match, 1 = identical)
    score = float(np.corrcoef(hb[k:k + len(hc)], hc)[0, 1])
    # runner-up: the best spot at least 0.5 s away. A close runner-up means a repeated part could fool it
    mask = np.ones(len(corr), bool); mask[max(0, k - 50):k + 50] = False
    margin = float(corr[k] / corr[mask].max()) if mask.any() and corr[mask].max() > 0 else 9.0
    # tighten to the sample on raw (high-passed, whitened) sound within +-40 ms
    coarse = k * HOP
    pad = int(0.04 * SR)
    lo = max(0, coarse - pad); hi = min(len(board), coarse + len(clip) + pad)
    def white(s):
        f = np.fft.rfft(s); return np.fft.irfft(f / (np.abs(f) + 1e-6), len(s))
    seg = min(len(clip), 20 * SR)
    c = white(clip[:seg]); b = white(board[lo:hi])
    fine = fftconvolve(b, c[::-1], 'valid')
    if len(fine):
        start = lo + int(np.argmax(np.abs(fine)))
    else:
        start = coarse
    return start / SR, score, margin


def dur(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def loudness(path):
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float(json.loads(err[err.rindex('{'):err.rindex('}') + 1])['input_i'])


def render(board_path, clip_path, start, out, crowd):
    d = dur(clip_path)
    lead = max(0.0, -start)                  # clip starts before the board did
    bstart = max(0.0, start)
    mix = out + '.mix.wav'
    fc = (f'[0:a]aresample=48000,atrim=start={bstart:.4f}:duration={d - lead:.4f},asetpts=PTS-STARTPTS,'
          f'adelay={int(lead * 1000)}:all=1,apad,atrim=0:{d:.4f}[b];'
          f'[1:a]aresample=48000,highpass=f=150,volume={crowd}[c];'
          f'[b][c]amix=inputs=2:normalize=0:duration=first[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', board_path, '-i', clip_path, '-filter_complex', fc,
                    '-map', '[a]', '-ac', '2', mix], check=True)
    gain = -14.0 - loudness(mix)             # measure, set to -14 LUFS under a -1 dB ceiling, re-check (limiter eats some)
    for _ in range(3):
        af = (f'volume={gain:.2f}dB,alimiter=limit=0.89:level=disabled,'
              f'afade=t=in:d=0.05,afade=t=out:st={max(0, d - 0.3):.3f}:d=0.3')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', clip_path, '-i', mix, '-map', '0:v:0', '-map', '1:a:0',
                        '-af', af, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
                        '-movflags', '+faststart', '-t', f'{d:.4f}', out], check=True)
        miss = -14.0 - loudness(out)
        if abs(miss) < 0.5:
            break
        gain += miss
    os.remove(mix)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board'); ap.add_argument('clips', nargs='+'); ap.add_argument('--out', required=True)
    ap.add_argument('--render', action='store_true'); ap.add_argument('--crowd', type=float, default=0.25)
    ap.add_argument('--min-score', type=float, default=0.3, help='match score (0-1) below this is LOOK')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    board = load(a.board); blen = len(board) / SR
    rows = []
    for c in a.clips:
        clip = load(c); clen = len(clip) / SR
        start, score, margin = locate(board, clip)
        status = 'ok'
        why = ''
        if start is None:
            status, why = 'LOOK', 'clip too short (under 1 s of sound)'
        elif score < a.min_score:
            status, why = 'LOOK', 'weak match: maybe another night, talking over a quiet board, or the board was off'
        elif margin < 1.02:
            status, why = 'LOOK', 'another spot fits almost as well (a repeated part); check it lines up'
        elif start < -0.05 or start + clen > blen + 0.05:
            status, why = 'LOOK', 'clip runs past the start or end of the board recording'
        mm = f'{int(start // 60)}:{start % 60:06.3f}' if start is not None else '-'
        print(f'{status:4}  {os.path.basename(c):40} board {mm:>10}  score {score:4.2f}  {why}')
        row = dict(clip=c, start=None if start is None else round(start, 4), score=round(score, 2), margin=round(margin, 3), status=status, why=why)
        if a.render and status == 'ok':
            out = os.path.join(a.out, os.path.splitext(os.path.basename(c))[0] + '-board.mp4')
            render(a.board, c, start, out, a.crowd); row['render'] = out
        rows.append(row)
    json.dump(dict(board=a.board, crowd=a.crowd, clips=rows), open(os.path.join(a.out, 'sync.json'), 'w'), indent=1)
    bad = sum(r['status'] != 'ok' for r in rows)
    print(f'{len(rows) - bad} ok, {bad} LOOK -> {os.path.join(a.out, "sync.json")}')


if __name__ == '__main__':
    main()
