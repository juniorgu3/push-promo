import subprocess, sys
sys.path.insert(0,'/home/claude/push-promo/kit'); import reel_kit as K
from PIL import Image, ImageDraw, ImageFont
A="2026-12-02 Fan My house - IMG_3742.mov"; B="2026-12-02 Fan My house - IMG_3744.mov"; C="2026-12-02 Fan My house - IMG_3745.mov"
BASE="scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,eq=contrast=1.08:saturation=1.12"
PUNCH="scale=w='trunc(1080*(1+0.10*max(0\\,1-t/0.3))/2)*2':h=-2:eval=frame,crop=1080:1920"
FLASH="fade=t=in:st=0:d=0.13:color=white"
# (name, src, ss, srcdur, outdur, keep_audio, extra)
segs=[("A",A,0.45,4.0,4.0,True,""),
      ("X",C,72.8,1.7,1.7,False,"scale=1120:-2,crop=1080:1920:x='(iw-1080)/2+10*sin(t*80)*lt(t\\,0.35)':y='(ih-1920)/2+8*cos(t*90)*lt(t\\,0.35)',"),
      ("K",C,80.2,2.1,1.7,False,""),
      ("B1",C,5.25,1.6,1.6,True,""),
      ("B2",C,9.5,3.6,3.6,True,""),
      ("E",B,13.3,3.8,3.8,False,"eq=brightness=-0.10:saturation=0.9,")]
subprocess.run(f"ffmpeg -v error -y -loop 1 -t 0.5 -i rig_cover.jpg -f lavfi -t 0.5 -i anullsrc=r=48000:cl=stereo -vf scale=1080:1920,fps=30,format=yuv420p -c:v libx264 -preset veryfast -crf 17 -c:a aac -shortest w_0.mp4",shell=True,check=True)
t=0.5; starts={}
for i,(n,f,ss,sd,od,ka,ex) in enumerate(segs,1):
    sp=od/sd; starts[n]=(t,ss)
    af=f"-af aresample=48000,afade=t=in:d=0.03,afade=t=out:st={od-0.05}:d=0.05" if ka else ""
    ain="" if ka else "-f lavfi -t %s -i anullsrc=r=48000:cl=stereo"%od
    amap="-map 0:v -map 0:a" if ka else "-map 0:v -map 1:a"
    cmd=f'ffmpeg -v error -y -ss {ss} -t {sd} -i "{f}" {ain} {amap} -vf "{BASE},setpts={sp}*(PTS-STARTPTS),{PUNCH},{ex}{FLASH},trim=0:{od},setpts=PTS-STARTPTS,format=yuv420p" {af} -ac 2 -r 30 -c:v libx264 -preset veryfast -crf 17 -c:a aac -t {od} w_{i}.mp4'
    subprocess.run(cmd,shell=True,check=True); t+=od
total=t; print('total',total, starts)
open('w.txt','w').write(''.join(f"file 'w_{i}.mp4'\n" for i in range(len(segs)+1)))
subprocess.run("ffmpeg -v error -y -f concat -safe 0 -i w.txt -c:v copy -c:a aac w_all.mp4",shell=True,check=True)
# captions: (text, src_start, src_end, seg)
caps=[("IT LOOKS LIKE",0.5,1.62,"A"),("WE BACKED THE TRAILER",1.62,3.3,"A"),("UP HERE",3.3,3.68,"A"),("AND THREW UP.",3.68,4.45,"A"),
      ("BOY, THIS IS FUN.",5.4,6.85,"B1"),("YEAH, YOU'RE JUST",9.6,10.62,"B2"),("SO EXCITED ABOUT THIS.",10.62,11.9,"B2"),("AT LEAST IT'S NOT SATURDAY.",12.0,13.1,"B2")]
CY={"A":640,"B1":1190,"B2":1190}
def cap_png(txt,fn,cy):
    f=ImageFont.truetype(K.F+'/itight900.ttf',66); d=ImageDraw.Draw(Image.new('RGBA',(1,1)))
    # wrap to <=820px
    words=txt.split(); lines=[]; cur=''
    for w in words:
        trial=(cur+' '+w).strip()
        if d.textlength(trial,font=f)>760 and cur: lines.append(cur); cur=w
        else: cur=trial
    lines.append(cur)
    im=Image.new('RGBA',(1080,1920),(0,0,0,0)); dd=ImageDraw.Draw(im); lh=80; y0=cy-lh*len(lines)//2
    for j,l in enumerate(lines):
        tw=dd.textlength(l,font=f); x=(1080-tw)/2
        dd.text((x+5,y0+j*lh+6),l,font=f,fill=K._rgba(K.ACT['band'])); dd.text((x,y0+j*lh),l,font=f,fill=(255,255,255,255),stroke_width=4,stroke_fill=(12,12,14,255))
    im.save(fn); return im
ov=[]
for k,(txt,s0,s1,sg) in enumerate(caps):
    st,ss=starts[sg]; o0=st+(s0-ss); o1=st+(s1-ss)
    im=cap_png(txt,f'c_{k}.png',CY[sg]); K.check_safe(im,txt); ov.append((f'c_{k}.png',round(o0,2),round(o1,2),CY[sg],False))
xs=starts["X"][0]; es=starts["E"][0]
L=[('L_pill1.png',xs+0.05,xs+1.7,870),('L_rig.png',xs+0.25,xs+1.7,1005),('L_check.png',xs+0.45,xs+1.7,1175),
   ('L_sat.png',es+0.02,99,540),('L_logo.png',es+0.44,99,820),('L_time.png',es+0.86,99,1080),('L_town.png',es+1.28,99,1235)]

# PASS 1: captions (static PNGs, cheap)
inp='';p=[];last='0:v'
for i,(fn,o0,o1,cy,_) in enumerate(ov,1):
    inp+=f' -loop 1 -t {total} -i {fn}'; p.append(f"[{last}][{i}:v]overlay=0:0:enable='between(t,{o0},{o1})'[c{i}]"); last=f'c{i}'
p.append(f"[{last}]format=yuv420p[v]")
open('fcA.txt','w').write(';'.join(p))
subprocess.run(f"ffmpeg -v error -y -threads 2 -i w_all.mp4{inp} -filter_complex_script fcA.txt -map [v] -map 0:a -c:v libx264 -preset veryfast -crf 16 -c:a copy pass1.mp4",shell=True,check=True)
# PASS 2: titles with pop
inp='';p=[];last='0:v'
for i,(fn,o0,o1,cy) in enumerate(L,1):
    o0=round(o0,2);o1=round(min(o1,total),2)
    inp+=f' -loop 1 -t {total} -i {fn}'
    p.append(f"[{i}:v]format=rgba,fade=t=in:st={o0}:d=0.10:alpha=1,scale=w='trunc(1080*(1+0.12*max(0\\,1-(t-{o0})/0.18))/2)*2':h=-2:eval=frame[q{i}]")
    p.append(f"[{last}][q{i}]overlay=x='540-540*w/1080':y='{cy}-{cy}*w/1080':enable='between(t,{o0},{o1})':eval=frame[o{i}]"); last=f'o{i}'
p.append(f"[{last}]noise=alls=5:allf=t+u,format=yuv420p[v]")
talk=[(starts['A'][0],starts['A'][0]+4.0),(starts['B1'][0],starts['B2'][0]+3.6)]
duck='+'.join(f"between(t,{a:.2f},{b:.2f})" for a,b in talk)
song_start=round(total-14.0,2); n=len(L)+1
p.append("[0:a]highpass=f=90,afftdn=nr=10:nf=-45,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=4,dynaudnorm=f=120:g=11:p=0.9,acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=3,loudnorm=I=-15:TP=-1.5:LRA=7[sp]")
p.append(f"[{n}:a]afade=t=in:d=0.4,afade=t=out:st=12.6:d=1.4,loudnorm=I=-14:TP=-1.5:LRA=9,adelay={int(song_start*1000)}|{int(song_start*1000)},apad,volume='if({duck},0.16,1)':eval=frame[mu]")
p.append("[sp][mu]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]")
open('fcB.txt','w').write(';'.join(p))
subprocess.run(f"ffmpeg -v error -y -threads 2 -i pass1.mp4{inp} -i /home/claude/push-promo/songs/guitars-whiskey-and-women-hook.m4a -filter_complex_script fcB.txt -map [v] -map [a] -t {total} -c:v libx264 -preset veryfast -crf 18 -c:a aac -b:a 192k -movflags +faststart band-rig-check-reel-v6.mp4",shell=True,check=True)
print('done',song_start)
