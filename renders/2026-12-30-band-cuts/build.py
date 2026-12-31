"""Four band-first Reels (Generations Dec 5, Stage AE Dec 20, Tequila Cowboy Dec 26 2026). python3 build.py toe|load|cowboy|gen"""
import sys,os,subprocess,json,re,wave
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
K='/home/claude/juniorgu3/push-promo/'; sys.path.insert(0,K+'kit'); os.chdir(K); import studio as S
from look import vf as look
R=K+'renders/2026-12-30-band-cuts/'; W,H,FPS,SR=1080,1920,30,48000; LEAD=15; F='/home/claude/foot/new/10000'
lg0=Image.open('kit/assets/t-jatp-logo-silver.png').convert('RGBA'); lg0=lg0.crop(lg0.getbbox()); lg=lambda w: np.array(lg0.resize((w,int(w*lg0.height/lg0.width)),Image.LANCZOS))
T=lambda s,z,hot=-1: S.text_img([s] if hot!=-2 else s.split(),-1 if hot==-2 else hot,'rig',z)
def tag(txt,size,track):
    f=ImageFont.truetype(S.F('big-shoulders-display'),size); w=int(sum(f.getlength(c)+track for c in txt)); im=Image.new('RGBA',(w+20,size*2),(0,0,0,0)); d=ImageDraw.Draw(im); x=10
    for c in txt: d.text((x,size*.4),c,font=f,fill=(245,245,245,255)); x+=f.getlength(c)+track
    return np.array(im)
def rd(clip,a,n,vf):
    p=subprocess.Popen(['ffmpeg','-v','error','-ss',f'{a:.4f}','-i',clip,'-frames:v',str(n),'-vf',f'fps={FPS},{vf}format=bgr24','-f','rawvideo','-'],stdout=subprocess.PIPE); return p
def one(clip,t,vf,w=W,h=H): return np.frombuffer(rd(clip,t,1,vf).stdout.read(w*h*3),np.uint8).reshape(h,w,3).copy()
def grade(fr):                                    # titles sit on already-graded pictures, so the look never tints the lettering
    b=subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-i','-','-vf',look()+',format=bgr24','-f','rawvideo','-'],input=fr.tobytes(),capture_output=True).stdout
    return np.frombuffer(b,np.uint8).reshape(H,W,3).copy()
def pop(f,im,y,k,x=520): q=k/5; S.stamp(f,im,x,y,1.14-.14*S.ease(q),min(1,.35+q))
class Enc:
    def __init__(s,o): s.o=o; s.p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',o],stdin=subprocess.PIPE); s.n=0
    def w(s,f): s.p.stdin.write(f.tobytes()); s.n+=1
def finish(v,A,name,cover):
    pk=max(1,np.abs(A).max()); w=wave.open('/tmp/a.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(A/pk,-1,1)*32767).astype('<i2').tobytes()); w.close()
    subprocess.run([sys.executable,'kit/filmify.py',v,v+'.f.mp4'],check=True)
    lu=lambda f: float(re.findall(r'I:\s+(-?[\d.]+) LUFS',subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',f,'-vn','-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr)[-1])
    g=-14-lu('/tmp/a.wav')
    for _ in range(3):
        subprocess.run(['ffmpeg','-y','-v','error','-i',v+'.f.mp4','-i','/tmp/a.wav','-map','0:v','-map','1:a','-c:v','copy','-af',f'volume={g:.2f}dB,aresample=192000,alimiter=limit=0.8:level=false,aresample=48000','-c:a','aac','-b:a','256k','-movflags','+faststart',R+name+'.mp4'],check=True)
        e=-14-lu(R+name+'.mp4'); g+=e
        if abs(e)<.3: break
    cv2.imwrite(R+name+'-cover.jpg',cover,[1,94]); print(name,lu(R+name+'.mp4'),'LUFS')
def cover(fr,rows,y,shade=(700,980)):
    g=np.interp(np.arange(H),[0,shade[0],shade[1],H],[1,1,.42,.3])[:,None,None]; c=(grade(fr)*g).astype(np.uint8)
    for i,(t,z) in enumerate(rows): S.stamp(c,T(t,z,0 if i==len(rows)-1 else -1),520,y); y+=int(max(z*1.12,(z+rows[i+1][1])*.545 if i<len(rows)-1 else 0))
    S.stamp(c,lg(270),520,y-8); S.stamp(c,tag('ALMOST LEGENDARY',30,6),520,y+72); return c
crop9=lambda x: f"scale=-2:{H}:flags=lanczos,crop={W}:{H}:'min(max(iw*{x}-ow/2,0),iw-ow)':0,"


from cut_info import info
P='/home/claude/foot/'; AE=P+'ae/'; TC=P+'tc/kmetzjj_A001_12262137_C024.mov'; G='/home/claude/foot/gen/kmetzjj_IMG_'
C16=AE+'A001_12201128_C016.mov'; C17=AE+'A001_12201129_C017.mov'
HDR='zscale=t=linear:npl=400,tonemap=mobius:desat=0,zscale=p=bt709:t=bt709:m=bt709:r=tv,'
def vfz(c,z=1,cx=.5,cy=.5): return (HDR if info(c)['hdr'] else '')+f"scale={int(W*z)//2*2}:{int(H*z)//2*2}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}:'min(max(iw*{cx}-ow/2,0),iw-ow)':'min(max(ih*{cy}-oh/2,0),ih-oh)',"
def put(A,y,i,v=1): m=min(len(y),len(A)-i); A[i:i+m]+=y[:m]*v
def song(name,shots,rows,cshot,ylab,titles,END,endf,cy=930,shade=(700,980)):
    pl={'song':f'/home/claude/songs/{name}-hook.wav','start':0,'size':[W,H],'fps':30,'shots':[dict(zip(('clip','in','beats','x'),q)) for q in shots]}
    k=sys.argv[1]; json.dump(pl,open(f'/tmp/{k}.json','w')); raw=f'/tmp/{k}raw.mp4'
    o=subprocess.run([sys.executable,'kit/cut.py',f'/tmp/{k}.json',raw],capture_output=True,text=True); print(o.stdout,o.stderr[-300:])
    ln=[round(float(q)*30) for q in re.findall(r': ([\d.]+) s,',o.stdout)]; st=np.cumsum([0]+ln)
    c,t,z,cx,cyy=cshot; cv=cover(one(c,t,vfz(c,z,cx,cyy)),rows,cy,shade)
    v=f'/tmp/{k}v.mp4'; E=Enc(v); [E.w(cv) for _ in range(LEAD)]
    p=subprocess.Popen(['ffmpeg','-v','error','-i',raw,'-vf',look()+',format=bgr24','-f','rawvideo','-'],stdout=subprocess.PIPE)
    for n in range(st[-1]):
        d=p.stdout.read(W*H*3)
        if len(d)<W*H*3: break
        f=np.frombuffer(d,np.uint8).reshape(H,W,3).copy(); i=int(np.searchsorted(st,n,'right')-1); j=n-st[i]-3
        if i in titles and 0<=j and n<st[i+1]-2:
            for q,(im,y) in enumerate(titles[i]):
                if j>=q*5: pop(f,im,y,j-q*5)
        E.w(f)
    bg=(cv2.GaussianBlur(f,(0,0),26)*.34).astype(np.uint8)
    for k2 in range(END): g=bg.copy(); endf(g,k2); E.w(g)
    A=np.zeros((E.n*SR//FPS,2),np.float32); import librosa; y,sr=librosa.load(pl['song'],sr=22050); b0=librosa.beat.beat_track(y=y,sr=sr,units='time',tightness=200)[1]; b0=b0[int(np.argmin(abs(b0)))]
    y=S.sound(pl['song'])[int(b0*SR):]; i=LEAD*SR//FPS; m=min(len(y),len(A)-i); A[i:i+m]=y[:m]; r=int(.5*SR); A[i+m-r:i+m]*=np.linspace(1,0,r)[:,None]
    print('song covers',(i+m)/SR,'of',len(A)/SR); E.p.stdin.close(); E.p.wait(); finish(v,A,sys.argv[2],cv)
def logoend(g,k):
    pop(g,lg(700),800,k)
    if k>=8: pop(g,tag('ALMOST LEGENDARY',58,10),1080,k-8)
def load():
    a=lambda n: AE+f'IMG_{n}.mov'
    song('pittsburgh-pa',[(a(3002),.2,4),(a(3039),4.4,3),(a(3954),18.0,3),(a(3026),1.0,3),(C16,7.2,3,.66),(a(3031),2.0,4),(a(3055),1.4,4),(C17,47.9,7,.485)],
         [('LOAD-IN',185),('TO LOUD',185)],(a(3039),5.0,1,.5,.5),0,{0:[(T('LOAD-IN',150),1235)],2:[(T('SOUNDCHECK',135),1240)],6:[(T('SHOWTIME',160,0),1225)]},64,logoend,930,(700,900))
def cowboy():
    def e(g,k):
        pop(g,T('BACK AT',100),560,k)
        if k>=5: pop(g,T('TEQUILA COWBOY',125),690,k-5)
        if k>=12: pop(g,T('JAN 8 + 9',230,0),880,k-12)
        if k>=20: pop(g,tag('FRIDAY + SATURDAY  7\u201310 PM',52,4),1045,k-20)
        if k>=26: pop(g,lg(330),1190,k-26)
    song('the-one-id-pick',[(TC,25.0,3,.51),(TC,53.8,3,.33),(TC,65.4,3,.52),(TC,59.4,2,.30),(TC,41.2,2,.40),(TC,73.6,2,.36),(TC,80.2,3,.36)],
         [('TEQUILA COWBOY',118),('JAN 8 + 9',210)],(TC,25.4,1,.51,.5),0,{},84,e,765,(560,770))
def gen():
    n=lambda a,b,y: [(T(a,105,0),y),(tag(b,40,6),y+72)]
    song('guitars-whiskey-and-women',[(G+'4064.mov',22.7,5),(G+'4064.mov',10.2,4),(G+'4064.mov',16.5,5),(G+'4063.mov',29.0,4),(G+'4064.mov',28.7,3),(G+'4063.mov',72.4,3),(G+'4061.mov',14.0,4)],
         [('SATURDAY',165),('NIGHT',200)],(G+'4064.mov',24.0,1,.5,.5),0,{0:n('DAVE','KEYS + VOCALS',1228),1:n('JEFF','BASS + VOCALS',1228),2:n('JUNIOR','GUITAR + VOCALS',1228),3:n('RYAN','DRUMS',1228)},64,logoend,985,(820,1010))
def toe():
    a=lambda n: AE+f'IMG_{n}.mov'
    L=[(a(3044),0,1.2,1.05,.5,.4,[(0,1.2,'10 minutes to show!')]),
       (a(3041),36.85,41.65,1.08,.52,.45,[(36.9,38.6,"You don't want to go"),(38.65,41.6,"Alaska trekking in Chuck T's")]),
       (a(3041),42.35,44.25,1.2,.52,.42,[(42.4,43.3,'I will promise you'),(43.3,44.2,'your feet will be cold')]),
       (a(3956),31.0,41.5,1,.5,.5,[(31.1,32.6,'And by the way'),(32.65,34.4,'you put them on top'),(34.5,36.95,'What technique. I had no idea'),(37.0,38.6,'I got mine on the bottom'),(38.75,41.4,"Then you don't have to walk like Frankenstein")]),
       (a(3042),0,3.85,1.5,.62,.47,[(.05,2.2,'So Jeff just schooled me'),(2.25,3.8,'on toe warmers')]),
       (a(3042),16.2,19.0,1.45,.60,.55,[(16.3,17.7,'Oh yeah!'),(17.75,18.95,'That does work')]),
       (a(3043),10.6,12.35,1.45,.62,.54,[(10.7,12.3,"I think I just broke 'em open")]),
       (a(3044),7.65,12.45,1,.5,.45,[(7.7,9.35,'Needed to replace this one'),(9.4,12.4,'Apparently it was made by Firestone')]),
       (a(3045),40.0,41.75,1,.5,.5,[(40.05,41.7,'I think that completes our lesson')])]
    cv=cover(one(a(3041),38.5,vfz(a(3041),1.08,.52,.45)),[('TOE WARMERS',165),('101',260)],880,(620,880))
    PAY,END=66,54; v='/tmp/toe.mp4'; E=Enc(v); [E.w(cv) for _ in range(LEAD)]; tot=LEAD+sum(round((q[2]-q[1])*FPS) for q in L)+PAY+END; A=np.zeros((tot*SR//FPS+SR,2),np.float32); pos=LEAD; cc={}; seen=set()
    tags={1:('JEFF','THE EXPERT'),4:('DAVE','THE STUDENT')}
    for si,(c,s,e,z,cx,cy,cap) in enumerate(L):
        n=round((e-s)*FPS); p=rd(c,s,n,vfz(c,z,cx,cy)+look()+','); 
        for k in range(n):
            d=p.stdout.read(W*H*3)
            if len(d)==W*H*3: f=np.frombuffer(d,np.uint8).reshape(H,W,3)
            g=f.copy(); t=s+k/FPS
            for s0,e0,tx in cap:
                if s0<=t<e0:
                    if tx not in cc:
                        im=S.text_img(tx.split(),-1,'rig',100); cc[tx]=im
                    pop(g,cc[tx],1040,int((t-s0)*FPS+.01))
            if si in tags and k<48:
                pop(g,T(', '.join(tags[si]),72,0),1240,k)
            E.w(g)
        y=S.sound(c,s,e,True); r=int(.03*SR); env=np.ones(len(y),np.float32); env[:r]=np.linspace(0,1,r); env[-r:]=np.linspace(1,0,r)
        lv=np.percentile(np.sqrt(np.convolve(y.mean(1)**2,np.ones(4800)/4800,'same')),85)+1e-5; put(A,np.tanh(y*np.clip(.13/lv,.35,3.5)*1.1)/1.1*env[:,None],pos*SR//FPS); pos+=n
    C55=a(3055); p=rd(C55,1.5,PAY,vfz(C55,1,.5,.5)+look()+','); s0=pos
    for k in range(PAY):
        f=np.frombuffer(p.stdout.read(W*H*3),np.uint8).reshape(H,W,3).copy(); g=f.copy()
        if k>=6: pop(g,T('WARM FEET',150,0),1235,k-6)
        E.w(g)
    bg=(cv2.GaussianBlur(f,(0,0),26)*.34).astype(np.uint8)
    for k in range(END): g=bg.copy(); logoend(g,k); E.w(g)
    m=(PAY+END)*SR//FPS; y=S.sound('/home/claude/songs/my-brother-and-me-hook.wav')[int(.16*SR):][:m].copy(); r=int(.5*SR); y[-r:]*=np.linspace(1,0,r)[:,None]; rms=np.sqrt((y**2).mean()); put(A,y,s0*SR//FPS,.13/rms)
    E.p.stdin.close(); E.p.wait(); finish(v,np.tanh(A[:E.n*SR//FPS]),sys.argv[2],cv)
globals()[sys.argv[1]]()
