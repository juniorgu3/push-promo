"""Dec 13 2026 label run (adapted from 2026-12-06-label/build_song.py, + look.py + filmify.py). Junior Guthrie song spotlight reel (no rembg needed): cover card 0.5 s, then the stage photo on a
blurred fill with a slow push-in, reel_kit titles, the song hook underneath (audio delayed 0.5 s)."""
import subprocess, sys, os
sys.path.insert(0, '/home/claude/push-promo/kit'); import reel_kit as K
from look import vf
K.ACT['junior'] = '#B8862B'  # Junior's act color is gold (prompt rule); deeper gold so white text reads
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
A = '/home/claude/push-promo/kit/assets/'; HERE = os.path.dirname(os.path.abspath(__file__))
BSD = '/home/claude/push-promo/kit/fonts/fontsource-big-shoulders-display-5.3.0/files/big-shoulders-display-latin-800-normal.woff2'
TMP = '/tmp/claude-0/-home-claude/db97329a-2683-5614-91f4-0c50a0238f27/scratchpad/work'; os.makedirs(TMP, exist_ok=True)
NAME = 'junior-the-one-id-pick'; SONG = '/home/claude/push-promo/songs/the-one-id-pick-hook.m4a'; GOLD = (217, 154, 30)
photo = Image.open(A + 'junior-acoustic.jpg').convert('RGB')

def fill():
    bg = photo.resize((int(photo.width * 1920 / photo.height), 1920), Image.LANCZOS)
    x = (bg.width - 1080) // 2; bg = bg.crop((x, 0, x + 1080, 1920)).filter(ImageFilter.GaussianBlur(30))
    return ImageEnhance.Brightness(bg).enhance(0.38)

def spaced(d, txt, f, y, col, tr=8):
    ws = [d.textlength(c, font=f) for c in txt]; x = (1080 - (sum(ws) + tr * (len(txt) - 1))) / 2
    for c, w in zip(txt, ws): d.text((x, y), c, font=f, fill=col); x += w + tr

# cover card: logo + descriptor
cov = fill().convert('RGBA'); logo = Image.open(A + 't-junior-logo.png').convert('RGBA')
w = 620; logo = logo.resize((w, int(logo.height * w / logo.width)), Image.LANCZOS)
if logo.height > 340: logo = logo.resize((int(logo.width * 340 / logo.height), 340), Image.LANCZOS)
cov.alpha_composite(logo, ((1080 - logo.width) // 2, 760 - logo.height // 2))
d = ImageDraw.Draw(cov); spaced(d, 'SINGER · SONGWRITER · GUITARIST', ImageFont.truetype(BSD, 48), 990, GOLD, 6)
spaced(d, "THE ONE I'D PICK", ImageFont.truetype(BSD, 64), 1090, (241, 234, 219), 4)
print('cover logo bbox', ((1080 - logo.width) // 2, 760 - logo.height // 2, (1080 + logo.width) // 2, 760 + logo.height // 2))
cov.convert('RGB').save(os.path.join(HERE, NAME + '-cover.jpg'), quality=93)

# main frame: blurred fill + sharp photo 860 wide inside the safe band
main = fill(); pw = 860; ph = int(photo.height * pw / photo.width); main.paste(photo.resize((pw, ph), Image.LANCZOS), (110, 910 - ph // 2))
main.save(os.path.join(TMP, NAME + '-main.png'))
print('photo box', (110, 910 - ph // 2, 970, 910 + ph // 2))

titles = [K.pill('JUNIOR GUTHRIE', 44, 492, act='junior', rot=-3, text='#111111'), K.hero("THE ONE I'D PICK", 96, '#FFFFFF', 576, act='junior'),
          K.small('FEAT. JUNIOR AND THE PUSH', 26, 1228), K.small("SOLO · WED DEC 23 · THE RIVER'S EDGE", 21, 1280, color='#E8B64A')]
times = [(0.6, 15), (0.8, 15), (1.1, 15), (1.3, 15)]; pngs = []
for k, fr in enumerate(titles):
    K.check_safe(fr, f't{k}'); fn = os.path.join(TMP, f'{NAME}-t{k}.png'); fr.save(fn); pngs.append(fn)
cys = [492, 576, 1228, 1280]
total = 14.5
inp = f'-loop 1 -t 0.5 -i {HERE}/{NAME}-cover.jpg -loop 1 -t 14 -i {TMP}/{NAME}-main.png -i {SONG}'
p = ["[0:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[c]",
     "[1:v]scale=2160:3840,zoompan=z='1+0.03*on/420':x='iw/2-(iw/zoom/2)':y='1740-(1740/zoom)':d=420:s=1080x1920:fps=30,setsar=1,format=yuv420p[m]",
     "[c][m]concat=n=2:v=1:a=0," + vf() + ",format=yuv420p[v0]"]
last = 'v0'
for i, fn in enumerate(pngs):
    t0, t1 = times[i]; cy = cys[i]; inp += f' -loop 1 -t {total} -i {fn}'; j = i + 3
    p.append(f"[{j}:v]format=rgba,fade=t=in:st={t0}:d=0.10:alpha=1,scale=w='trunc(1080*(1+0.12*max(0\\,1-(t-{t0})/0.18))/2)*2':h=-2:eval=frame[q{i}]")
    p.append(f"[{last}][q{i}]overlay=x='540-540*w/1080':y='{cy}-{cy}*w/1080':enable='between(t,{t0},{t1})':eval=frame[o{i}]"); last = f'o{i}'
p.append(f"[{last}]format=yuv420p[v]")
p.append("[2:a]aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=in:d=0.3,afade=t=out:st=13.2:d=0.8,adelay=500|500,apad[a]")
fc = os.path.join(TMP, NAME + '-fc.txt'); open(fc, 'w').write(';'.join(p))
subprocess.run(f'ffmpeg -v error -y {inp} -filter_complex_script {fc} -map [v] -map [a] -t {total} -r 30 -c:v libx264 -preset veryfast -crf 19 -c:a aac -b:a 192k -ac 2 -movflags +faststart {TMP}/{NAME}-raw.mp4', shell=True, check=True)
subprocess.run(['python3', '/home/claude/push-promo/kit/filmify.py', f'{TMP}/{NAME}-raw.mp4', f'{HERE}/{NAME}.mp4'], check=True)
print('built', NAME)
