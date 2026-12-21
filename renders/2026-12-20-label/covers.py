"""Dec 20 2026 label run: titled cover cards (Dec 17 rule) for the two reels carried over from Dec 13.
Background = a graded frame from the finished reel (house look already on it), darkened under the title.
Then the new card replaces the first 0.5 s of the reel (audio untouched)."""
import sys, subprocess
sys.path.insert(0, '/home/claude/push-promo/kit'); import reel_kit as K
from PIL import Image, ImageFilter
import numpy as np
A = '/home/claude/push-promo/kit/assets/'
def grab(src, t):
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',src,'-frames:v','1','g.png'],check=True)
    return Image.open('g.png').convert('RGB')
def shade(im, amt=.55):
    a = np.asarray(im).astype(np.float32); y = np.arange(1920)[:,None,None]
    m = np.clip(1-np.abs(y-900)/700,0,1)*amt; return Image.fromarray((a*(1-m)).astype('uint8'))
def logo(path, cy, w):
    im = Image.open(path).convert('RGBA'); im = im.crop(im.getbbox()); im = im.resize((w, round(im.height*w/im.width)), Image.LANCZOS)
    return K._place(im, cy, 0)
def put(im, els):
    im = im.convert('RGBA')
    for n, e in els: assert K.check_safe(e, n); im.alpha_composite(e)
    return im.convert('RGB')
def apply(name, card):
    card.save(f'{name}-cover.jpg', quality=95)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'../2026-12-13-label/{name}.mp4','-loop','1','-t','0.5','-i',f'{name}-cover.jpg',
      '-filter_complex',"[1:v]format=yuv420p,setsar=1[c];[0:v][c]overlay=0:0:enable='lt(t,0.5)'[v]",
      '-map','[v]','-map','0:a','-c:v','libx264','-preset','veryfast','-crf','18','-r','30','-pix_fmt','yuv420p','-c:a','copy',
      '-movflags','+faststart',f'{name}-new.mp4'],check=True)
    subprocess.run(['mv',f'{name}-new.mp4',f'{name}.mp4'],check=True)
b = shade(grab('../2026-12-13-label/band-first-time.mp4', 3.6))
apply('band-first-time', put(b, [('pill', K.pill('A FAN AT GENERATIONS', 44, 560, rot=-3)),
    ('t1', K.hero('FIRST', 215, '#FFFFFF', 720)), ('t2', K.hero('TIME', 215, '#FFFFFF', 925)),
    ('logo', logo(A+'t-jatp-logo-silver.png', 1175, 320))]))
