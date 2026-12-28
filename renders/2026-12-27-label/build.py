"""Dec 27 2026 label run: band reel 'Steelers Sunday' (Stage AE tailgate, Dec 20). Fan footage @kmetzjj (approved). Track: Pittsburgh, PA."""
import sys, subprocess, numpy as np, os
sys.path.insert(0, '/home/claude/push-promo/kit'); import reel_kit as K
from look import vf
from PIL import Image
A = '/home/claude/push-promo/kit/assets/'; D = '/home/claude/work/r2/'; O = D + 'out/'; N = 'band-steelers-sunday'
def sh(*a): subprocess.run(a, check=True)
# 1) house look, with the blown-out mascot shot pulled down first
seg = sorted(float(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (7.55, 9.1)
sh('ffmpeg','-v','error','-y','-i',D+'cut.mp4','-vf',f"curves=all='0/0 0.5/0.36 1/0.88':enable='between(t,{seg[0]},{seg[1]})',"+vf()+',format=yuv420p',
   '-c:v','libx264','-preset','veryfast','-crf','15','-c:a','copy',D+'look.mp4')
# 2) titles: each element pops in on its own beat (1.12 -> 1.0 over 0.18 s), then fades out together
els = [('pill', K.pill('STAGE AE', 52, 905, rot=-4), 0.10), ('t1', K.hero('STEELERS', 180, '#FFFFFF', 1040), 0.30), ('t2', K.hero('SUNDAY.', 180, '#FFFFFF', 1215), 0.48)]
for n, e, _ in els: assert K.check_safe(e, n), n
OUT_T = 2.15
W, H, FPS = 1080, 1920, 30
dec = subprocess.Popen(['ffmpeg','-v','error','-i',D+'look.mp4','-f','rawvideo','-pix_fmt','rgb24','-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i',D+'look.mp4','-map','0:v','-map','1:a',
   '-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-c:a','copy',D+'titled.mp4'], stdin=subprocess.PIPE)
k = 0
while True:
    b = dec.stdout.read(W*H*3)
    if len(b) < W*H*3: break
    t = k / FPS; fr = Image.frombytes('RGB', (W, H), b).convert('RGBA')
    for n, e, t0 in els:
        if t < t0 or t > OUT_T: continue
        q = min((t - t0) / 0.18, 1); s = 1.12 - 0.12 * (1 - (1 - q) ** 3); a = min((t - t0) / 0.08, 1) * (1 if t < OUT_T - 0.15 else max(0, (OUT_T - t) / 0.15))
        bb = e.getbbox(); cx, cy = (bb[0]+bb[2])/2, (bb[1]+bb[3])/2; crop = e.crop(bb)
        cs = crop.resize((max(1,int(crop.width*s)), max(1,int(crop.height*s))), Image.LANCZOS)
        if a < 1: cs.putalpha(cs.getchannel('A').point(lambda v: int(v*a)))
        fr.alpha_composite(cs, (int(cx - cs.width/2), int(cy - cs.height/2)))
    enc.stdin.write(fr.convert('RGB').tobytes()); k += 1
enc.stdin.close(); enc.wait()
# 3) cover card: graded stadium frame, darkened in the middle, title + band logo
sh('ffmpeg','-v','error','-y','-ss','10.6','-i',D+'look.mp4','-frames:v','1',D+'g.png')
im = Image.open(D+'g.png').convert('RGB'); a = np.asarray(im).astype(np.float32); y = np.arange(1920)[:,None,None]
m = np.clip(1-np.abs(y-900)/700,0,1)*.58; card = Image.fromarray((a*(1-m)).astype('uint8')).convert('RGBA')
lg = Image.open(A+'t-jatp-logo-silver.png').convert('RGBA'); lg = lg.crop(lg.getbbox()); lg = lg.resize((300, round(lg.height*300/lg.width)), Image.LANCZOS)
cel = [('pill', K.pill('STEELERS TAILGATE', 46, 560, rot=-3)), ('t1', K.hero('STAGE', 230, '#FFFFFF', 740)), ('t2', K.hero('AE', 230, '#FFFFFF', 950)), ('logo', K._place(lg, 1170, 0))]
for n, e in cel: assert K.check_safe(e, n), n; card.alpha_composite(e)
card.convert('RGB').save(O+N+'-cover.jpg', quality=95)
# 4) cover held 0.5 s in front, audio shifted 0.5 s to match, then film dirt last
sh('ffmpeg','-v','error','-y','-loop','1','-t','0.5','-r','30','-i',O+N+'-cover.jpg','-i',D+'titled.mp4','-filter_complex',
   '[0:v]format=yuv420p,setsar=1[c];[1:v]setsar=1[b];[c][b]concat=n=2:v=1:a=0[v];[1:a]adelay=500|500,apad=pad_dur=0.1[a]','-map','[v]','-map','[a]','-shortest',
   '-c:v','libx264','-preset','veryfast','-crf','16','-r','30','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k',D+'pre.mp4')
sh(sys.executable,'/home/claude/push-promo/kit/filmify.py',D+'pre.mp4',O+N+'.mp4')
print('ok')
