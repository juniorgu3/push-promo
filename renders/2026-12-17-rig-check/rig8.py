import subprocess
from covers import K,look,logo
from PIL import Image,ImageDraw,ImageFont
sh=lambda c:subprocess.run(c,shell=True,check=True)
BASE="scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,"+look.vf()
PUNCH="scale=w='trunc(1080*(1+0.10*max(0\\,1-t/0.3))/2)*2':h=-2:eval=frame,crop=1080:1920"
FL="fade=t=in:st=0:d=0.13:color=white"
DK="drawbox=x=0:y=1080:w=1080:h=840:color=black@0.0:t=fill,"
END="scale=1296:-2,crop=1080:1920:100:384,"
from PIL import Image as I
import numpy as np
g=np.zeros((1920,1080,4),"uint8"); g[...,3]=(np.clip((np.arange(1920)-760)/260,0,1)*150)[:,None]; I.fromarray(g).save("Lsh.png")
segs=[("A1","A.mov",1.10,1.65,1),("A2","A.mov",4.18,3.50,1),("X","C.mov",72.4,2.05,0),("B","C.mov",9.5,3.6,1),("E","C.mov",79.75,2.7,0)]
sh(f"ffmpeg -v error -y -loop 1 -t 0.5 -i out/rig-check-cover.jpg -f lavfi -t 0.5 -i anullsrc=r=48000:cl=stereo -vf fps=30,format=yuv420p -c:v libx264 -preset veryfast -crf 15 -c:a pcm_s16le -shortest w0.mov")
t=.5;S={}
for i,(n,f,ss,d,ka) in enumerate(segs,1):
    S[n]=(t,ss)
    a=f"-map 0:v -map 0:a -af aresample=48000,afade=t=in:d=0.03,afade=t=out:st={d-.2}:d=0.2" if ka else "-map 0:v -map 1:a"
    sh(f'ffmpeg -v error -y -ss {ss} -t {d} -i {f} -f lavfi -t {d} -i anullsrc=r=48000:cl=stereo {a} -vf "{BASE},{END if n=='E' else ''}{PUNCH},{FL},format=yuv420p" -ac 2 -ar 48000 -frames:v {round(d*30)} -c:v libx264 -preset veryfast -crf 15 -c:a pcm_s16le -t {d} w{i}.mov'); t+=d
T=round(t,3); print(T,S)
open('w.txt','w').write(''.join(f"file 'w{i}.mov'\n" for i in range(len(segs)+1)))
sh("ffmpeg -v error -y -f concat -safe 0 -i w.txt -c copy w_all.mov")
caps=[("WHAT ON GOD'S GREEN EARTH?",1.2,2.72,"A1",620),("LOOKS LIKE WE BACKED",4.2,5.54,"A2",620),("THE TRAILER UP HERE",5.54,6.72,"A2",620),("AND THREW UP.",6.72,7.66,"A2",620),
 ("YEAH, YOU'RE JUST",9.6,10.5,"B",1190),("SO EXCITED ABOUT THIS.",10.5,11.95,"B",1190),("AT LEAST IT'S NOT SATURDAY.",12.05,13.08,"B",1190)]
def cap(txt,fn,cy):
    f=ImageFont.truetype(K.F+'/itight900.ttf',68); im=Image.new('RGBA',(1080,1920)); d=ImageDraw.Draw(im); L=[];c=''
    for w in txt.split():
        if d.textlength((c+' '+w).strip(),font=f)>760 and c: L.append(c);c=w
        else:c=(c+' '+w).strip()
    L.append(c)
    for j,l in enumerate(L):
        x=(1080-d.textlength(l,font=f))/2;y=cy-41*len(L)+82*j
        d.text((x+5,y+6),l,font=f,fill=K._rgba(K.ACT['band'])); d.text((x,y),l,font=f,fill='white',stroke_width=4,stroke_fill=(12,12,14,255))
    K.check_safe(im,txt); im.save(fn)
ov=[]
for k,(x,a,b,s,cy) in enumerate(caps):
    cap(x,f'c{k}.png',cy); o,ss=S[s]; ov.append((f'c{k}.png',o+a-ss,o+b-ss,None))
xs,es=S['X'][0],S['E'][0]
for n,im in (('rig',K.hero('RIG',270,'#FFFFFF',985)),('chk',K.hero('CHECK',270,'#C42A1E',1185)),('end',logo(1105,560)),('tag',K.small('ALMOST LEGENDARY',40,1272,track=9))):
    if n=='chk':   # two-tone pair: red word, white shadow
        K.ACT['w']='#FFFFFF'; im=K.hero('CHECK',270,'#C42A1E',1185,act='w')
    K.check_safe(im,n); im.save(f'L{n}.png')
ov+=[('Lrig.png',xs+.10,es and S['B'][0],985),('Lchk.png',xs+.50,S['B'][0],1185),('Lsh.png',es,T,None),('Lend.png',es+.25,T,1105),('Ltag.png',es+.65,T,1272)]
inp='';p=[f"[0:v]drawbox=x=0:y=1040:w=1080:h=880:color=black@0.45:t=fill:enable='gte(t,{es})'[z]"] if 0 else [];last='0:v'
for i,(fn,a,b,cy) in enumerate(ov,1):
    inp+=f' -loop 1 -framerate 30 -t {T} -i {fn}';en=f"enable='between(t,{a:.3f},{b-.001:.3f})'"
    if cy: p+= [f"[{i}:v]format=rgba,fade=t=in:st={a:.3f}:d=0.10:alpha=1,scale=w='trunc(1080*(1+0.12*max(0\\,1-(t-{a:.3f})/0.18))/2)*2':h=-2:eval=frame[q{i}]",f"[{last}][q{i}]overlay=x='540-540*w/1080':y='{cy}-{cy}*w/1080':eval=frame:{en}[o{i}]"]
    else: p.append(f"[{last}][{i}:v]overlay=0:0:{en}[o{i}]")
    last=f'o{i}'
p.append(f"[{last}]format=yuv420p[v]"); n=len(ov)+1
talk=[(S['A1'][0],S['A2'][0]+3.5),(S['B'][0],S['B'][0]+3.6)]
# smooth 0.15 s ramps so the song never jumps
d='+'.join(f"min(1\\,max(0\\,(t-{a-.45:.2f})/0.45))*min(1\\,max(0\\,({b+.35:.2f}-t)/0.35))" for a,b in talk)
p.append("[0:a]highpass=f=75,afftdn=nr=10:nf=-45,equalizer=f=180:t=q:w=1:g=-2,equalizer=f=400:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=4,equalizer=f=9000:t=q:w=1:g=2,dynaudnorm=f=120:g=11:p=0.9,acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=3,loudnorm=I=-15:TP=-1.5:LRA=7,aresample=48000,apad[sp]")
p.append(f"[{n}:a]atrim=0:14,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,volume='1-0.74*({d})':eval=frame,afade=t=in:d=0.3,apad[mu]")
p.append(f"[sp][mu]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.84,atrim=0:{T}[a]")
open('fc.txt','w').write(';'.join(p))
sh(f"ffmpeg -v error -y -i w_all.mov{inp} -i /home/claude/push-promo/songs/guitars-whiskey-and-women-hook.m4a -filter_complex_script fc.txt -map [v] -map [a] -t {T} -r 30 -c:v libx264 -preset veryfast -crf 16 -c:a aac -b:a 192k pre.mp4")
sh("python3 /home/claude/push-promo/kit/filmify.py pre.mp4 film.mp4")
import re
e=subprocess.run("ffmpeg -hide_banner -nostats -i film.mp4 -af ebur128 -f null -",shell=True,capture_output=True,text=True).stderr; L=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1]); print('LUFS',L)
sh(f"ffmpeg -v error -y -i film.mp4 -c:v copy -af volume={-14-L}dB,alimiter=limit=0.84:level=false -c:a aac -b:a 192k -movflags +faststart out/band-rig-check-evergreen.mp4")
