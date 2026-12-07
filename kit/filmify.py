"""Film dirt for Push video: subtle dust specks, a rare hair, a rare scratch, and soft crackle/pops under the audio.
Approved Dec 3 2026 ("subtle film cracks and pops") and used on every band video with the Kodachrome look (look.py).

Usage:  python3 filmify.py in.mp4 out.mp4
Builds its overlay (assets/film/dust.mov) and crackle (assets/film/crackle.wav) once, from fixed seeds, then caches them.
Crackle sits at volume 0.6: you mostly hear it in quiet spots. Sync was checked Dec 3 (no audio shift).
Run it LAST, after titles, captions and the audio mix; it re-encodes video (crf 18) and audio (aac 192k).
"""
import os, sys, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FILM = os.path.join(HERE, 'assets', 'film')
DUST, CRACKLE = os.path.join(FILM, 'dust.mov'), os.path.join(FILM, 'crackle.wav')
W, H, N = 1080, 1920, 240


def build_assets():
    os.makedirs(FILM, exist_ok=True)
    random.seed(8); np.random.seed(8)
    if not os.path.exists(DUST):
        tmp = os.path.join(FILM, '_dust'); os.makedirs(tmp, exist_ok=True); scr = None
        for f in range(N):
            im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            for _ in range(np.random.poisson(1.2)):
                x, y = random.randint(0, W), random.randint(0, H); r = random.choice([1, 2, 2, 3, 4, 6])
                c = random.choice([(255, 250, 235), (20, 16, 12)]); a = random.randint(110, 190)
                d.polygon([(x + random.randint(-r, r), y + random.randint(-r, r)) for _ in range(6)], fill=c + (a,))
            if random.random() < 0.025:
                x, y = random.randint(100, W - 100), random.randint(200, H - 200); c = random.choice([(255, 250, 235), (20, 16, 12)])
                d.line([(x + int(25 * np.sin(k / 6 + random.random())), y + k * 3) for k in range(random.randint(15, 45))], fill=c + (150,), width=2)
            if scr is None and random.random() < 0.012:
                scr = [random.randint(80, W - 80), random.randint(6, 14), random.choice([(255, 248, 230), (25, 20, 15)])]
            if scr:
                x = scr[0] + random.randint(-2, 2); d.line([(x, 0), (x + random.randint(-6, 6), H)], fill=scr[2] + (70,), width=random.choice([1, 2])); scr[1] -= 1
                if scr[1] <= 0: scr = None
            im.filter(ImageFilter.GaussianBlur(0.6)).save(f'{tmp}/{f:04d}.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', f'{tmp}/%04d.png', '-c:v', 'qtrle', DUST], check=True)
        subprocess.run(['rm', '-rf', tmp])
    if not os.path.exists(CRACKLE):
        sr, T = 48000, 40; x = np.zeros((T * sr, 2), np.float32)
        def pop(amp):
            n = random.randint(20, 140); t = np.arange(n)
            return (np.random.randn(n) * np.exp(-t / (n / 4)) * amp).astype(np.float32)
        for _ in range(int(T * 5)):
            i = random.randint(0, T * sr - 200); p = pop(10 ** (random.uniform(-44, -34) / 20)); ch = random.randint(0, 1)
            x[i:i + len(p), ch] += p; x[i:i + len(p), 1 - ch] += p * 0.6
        for _ in range(int(T * 0.35)):
            i = random.randint(0, T * sr - 400); p = pop(10 ** (random.uniform(-30, -26) / 20)); x[i:i + len(p), :] += p[:, None]
        x += (np.random.randn(*x.shape) * 10 ** (-60 / 20)).astype(np.float32)
        raw = os.path.join(FILM, '_crackle_raw.wav'); y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
        w = wave.open(raw, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes()); w.close()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'highpass=f=700,lowpass=f=9000', CRACKLE], check=True)
        os.remove(raw)


def filmify(src, out):
    build_assets()
    D = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    has_audio = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip()
    fc = "[1:v]format=rgba[d];[0:v][d]overlay=0:0:shortest=0:eof_action=repeat,format=yuv420p[v]"
    if has_audio:
        fc += ";[2:a]volume=0.6,atrim=0:%.3f[c];[0:a][c]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]" % D
    tmp = out + '.part.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-stream_loop', '-1', '-i', DUST, '-stream_loop', '-1', '-i', CRACKLE,
           '-filter_complex', fc, '-map', '[v]'] + (['-map', '[a]', '-c:a', 'aac', '-b:a', '192k'] if has_audio else []) + \
          ['-t', '%.3f' % D, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp]
    subprocess.run(cmd, check=True); os.replace(tmp, out)


if __name__ == '__main__':
    filmify(sys.argv[1], sys.argv[2])
