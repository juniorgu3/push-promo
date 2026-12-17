"""Twinkle Toes story reel: verse 1 (Rudolph had a son), 9:16, from the 1080p lyric video. Run from repo root: python3 renders/2026-12-16-twinkle-story/build.py ART.jpg"""
import sys, subprocess, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
R=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(R,'../../kit'))
import reel_kit as K
V=os.path.join(R,'../2026-12-12-lyric/band-twinkle-toes-lyric-video.mp4'); ART=sys.argv[1]; SM=sys.argv[2];  # SM = output of smooth.py
LOGO=os.path.join(R,'../../kit/assets/jatp-logo-silver.png')
W,H=1080,1920; FPS=30; A0,A1,A2=9.6,34.4,38.75; PRE=.5; CROP=934; CW=1261; PH=800; PY=325; CX=520
def cx(t): # crop centre per shot, fraction of width
    for a,c in((16.08,.47),(22.48,.43),(25.9,.5),(28.95,.57),(34.45,.5),(99,.48)):
        if t<a: return c
L=[(9.9,12.6,'RUDOLPH|AND VIXEN'),(12.6,14.0,'HAD A SON'),(14.0,16.05,"LAST NEW|YEAR'S EVE"),(16.15,18.2,"AND WHEN|OLE' SANTA"),(18.2,19.55,'LOOKED|AT HIM'),
(19.55,22.45,'HE HARDLY|COULD BELIEVE'),(22.75,23.9,'FOR IN EACH'),(23.9,26.3,'TINY LITTLE|HOOF'),(26.3,27.8,'HE HAD|A LIGHT'),(27.8,28.95,'THAT GLOWED'),
(29.05,30.75,'SO SANTA|LAUGHED'),(30.75,31.9,'AND SAID'),(31.9,32.9,"“LET'S CALL|HIM"),(32.9,34.4,'LITTLE|TWINKLE TOES”')]
def shift(im,dx=CX-540):
    o=Image.new('RGBA',im.size,(0,0,0,0)); o.paste(im,(dx,0)); return o
def cap(txt):  # lyrics live on the dark strip BELOW the picture, never on a face
    ls=txt.split('|'); o=Image.new('RGBA',(W,H),(0,0,0,0)); ys=(1174,1264) if len(ls)==2 else (1219,)
    for l,y in zip(ls,ys): o.alpha_composite(K.hero(l,78 if len(ls)==2 else 104,'#FFFFFF',y,off=6))
    assert o.getbbox()[1]>=PY+PH, txt
    return shift(o)
caps=[]
for a,b,t in L:
    f=cap(t); K.check_safe(f,t); bb=f.getbbox(); m=f.crop(bb)
    g=Image.new('RGBA',(m.width+80,m.height+80),(0,0,0,0)); g.alpha_composite(m,(40,40)); sh=Image.new('RGBA',g.size,(0,0,0,0)); sh.putalpha(g.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v:v*150//255)); sh.alpha_composite(g); caps.append((a,b,sh,((bb[0]+bb[2])//2,(bb[1]+bb[3])//2)))
m=np.ones((PH,1080),np.float32); f=np.linspace(0,1,70)**1.2; m[:70]*=f[:,None]; m[-40:]*=np.linspace(1,0,40)[:,None]; MASK=Image.fromarray((m*255).astype('uint8'))
def stage(img,t,y=PY):
    x=int(min(max(cx(t)*1920-CW/2,0),1920-CW)); sq=img.crop((x,0,x+CW,CROP))
    bg=sq.resize((90,160)).filter(ImageFilter.GaussianBlur(9)).resize((W,H),Image.BICUBIC).point(lambda v:int(v*.34))
    bg.paste(sq.resize((1080,PH),Image.LANCZOS),(0,y),MASK); return bg
def grab(t):
    r=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',V,'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return Image.frombytes('RGB',(1920,1080),r)
# cover card
c=stage(grab(13.9),13.9,725).convert('RGBA')
els=[shift(K.image(LOGO,250,516)),shift(K.hero('RUDOLPH HAD A SON.',106,'#FFFFFF',728,off=7)),shift(K.small('ALMOST LEGENDARY',30,590))]
for e in els:
    K.check_safe(e,'cover'); s=Image.new('RGBA',e.size,(0,0,0,0)); s.putalpha(e.split()[3].filter(ImageFilter.GaussianBlur(16)).point(lambda v:v*170//255)); c.alpha_composite(s); c.alpha_composite(e)
COVER=c.convert('RGB'); COVER.save(os.path.join(R,'band-rudolph-had-a-son-cover.jpg'),quality=95)
# end card
art=Image.open(ART).convert('RGB'); e=art.resize((1920,1920)).crop((420,0,1500,1920)).filter(ImageFilter.GaussianBlur(40)).point(lambda v:int(v*.42)).convert('RGBA')
EBG=e.copy(); e=Image.new('RGBA',(W,H),(0,0,0,0))
rng=np.random.default_rng(4); SN=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(1.5,4.5),rng.uniform(1.2,3.2),rng.uniform(0,6.28)) for _ in range(110)]
def endf(i):  # snow falls behind the art and the words
    o=EBG.copy(); d=ImageDraw.Draw(o)
    for x,y,r,v,p in SN:
        X=(x+14*np.sin(i/22+p))%W; Y=(y+v*i)%H; d.ellipse((X-r,Y-r,X+r,Y+r),fill=(214,224,245,255))
    o.alpha_composite(e); return o.convert('RGB')
A=500; e.paste((243,236,220),(CX-A//2-8,442,CX+A//2+8,442+A+16)); e.paste(art.resize((A,A),Image.LANCZOS),(CX-A//2,450))
for x in (K.hero('TWINKLE TOES',124,'#FFFFFF',1062,off=8),K.pill('OUT NOW',56,1180),K.small('SPOTIFY · APPLE MUSIC · AMAZON',32,1278,track=3)):
    x=shift(x); K.check_safe(x,'end'); e.alpha_composite(x)
n1=round((A1-A0)*FPS); ntot=round((A2-A0+PRE)*FPS)
p=subprocess.Popen(['ffmpeg','-v','error','-i',SM,'-vf','fps=30,pad=1920:1080:0:0','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
OUT=os.path.join(R,'band-rudolph-had-a-son.mp4'); D=A2-A0
q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-ss',str(A0),'-t',str(D),'-i',V,'-filter_complex',
 f'[1:a]afade=t=in:d=0.06,loudnorm=I=-14:TP=-1.2:LRA=11,aresample=48000,afade=t=out:st={D-0.8}:d=0.8:curve=qsin,adelay=500|500[a]','-map','0:v','-map','[a]','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-t',str(ntot/FPS),'-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for i in range(round(PRE*FPS)): q.stdin.write(COVER.tobytes())
last=None
for i in range(n1):
    b=p.stdout.read(1920*1080*3)
    if len(b)==1920*1080*3: last=Image.frombytes('RGB',(1920,1080),b)
    t=A0+i/FPS; fr=stage(last,t)
    for a,bb,g,(gx,gy) in caps:
        if a<=t<bb:
            k=min((t-a)/.16,1); s=1.1-.1*k; gg=g if k==1 else g.resize((int(g.width*s),int(g.height*s)),Image.BICUBIC)
            if k<1: gg.putalpha(gg.split()[3].point(lambda v:int(v*min(1,k*1.6))))
            fr.paste(gg,(gx-gg.width//2,gy-gg.height//2),gg)
    q.stdin.write(fr.tobytes())
for i in range(ntot-n1-round(PRE*FPS)): q.stdin.write(endf(i).tobytes())  # hard cut, nothing dissolves over a face
q.stdin.close(); q.wait()
