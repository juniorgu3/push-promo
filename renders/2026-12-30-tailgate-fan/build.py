"""Two Stage AE Steelers Tailgate Reels from the Dec 30 Fan Drop batch (filmed Dec 20 2026).
python3 build.py scores | space     (space needs kit/cut.py planB.json /home/claude/rawB.mp4 first)"""
import sys,os,subprocess,json,re,wave
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
K='/home/claude/juniorgu3/push-promo/'; sys.path.insert(0,K+'kit'); os.chdir(K); import studio as S
from look import vf as look
R=K+'renders/2026-12-30-tailgate-fan/'; W,H,FPS,SR=1080,1920,30,48000; LEAD=15; F='/home/claude/foot/new/10000'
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
    for i,(t,z) in enumerate(rows): S.stamp(c,T(t,z,0 if i==len(rows)-1 else -1),520,y); y+=int(z*1.12)
    S.stamp(c,lg(270),520,y-8); S.stamp(c,tag('ALMOST LEGENDARY',30,6),520,y+72); return c
crop9=lambda x: f"scale=-2:{H}:flags=lanczos,crop={W}:{H}:'min(max(iw*{x}-ow/2,0),iw-ow)':0,"

def scores():
    C=F+'29720.mp4'; hat=json.load(open('/home/claude/hat.json'))
    Q=lambda t: ('big',t)
    seg=[(139.75,142.95,139.4,[(139.85,141.55,'Can we get a score prediction today?'),(141.75,142.9,'Anybody got a score?')]),
         (145.75,150.95,145.5,[(145.85,147.25,Q('42-0')),(147.5,149.1,Q('42-0')),(149.4,150.9,"I assume that's Black and Gold up")]),
         (151.35,152.55,145.5,[(151.4,152.5,Q('24-12'))]),
         (154.45,156.0,154.2,[(154.5,155.95,Q('42-0'))]),
         (159.85,162.15,159.6,[(159.95,161.2,Q('27-7')),(161.3,162.1,"We'll take that")]),
         (172.75,175.1,172.6,[(172.85,174.2,Q('23-17')),(174.35,175.05,'That works too')]),
         (258.55,261.5,None,[(258.65,259.95,Q('210 TO -2')),(260.05,261.45,'from the drum riser')])]
    st=cv2.warpAffine(one(C,92.6,crop9(.43)),np.float32([[1,0,0],[0,1,190]]),(W,H),borderMode=cv2.BORDER_REFLECT); st=(st*np.interp(np.arange(H),[0,190,300,H],[.15,.5,1,1])[:,None,None]).astype(np.uint8)
    cv=cover(st,[('SCORE',145),('PREDICTIONS',150)],950,(780,960))
    E=Enc('/tmp/s.mp4'); [E.w(cv) for _ in range(LEAD)]; pos=LEAD; tot=LEAD+sum(round((b-a)*FPS) for a,b,_,_ in seg)+96; A=np.zeros((tot*SR//FPS+SR,2),np.float32); cards={}
    for a,b,h,L in seg:
        n=round((b-a)*FPS)
        if h: q=np.array([x[:3] for x in hat[str(h)] if x[2]<430]); w=500; hh=889
        else: w=480; hh=853
        ts=a+np.arange(n)/FPS
        if h:
            ker=np.hanning(31); ker/=ker.sum(); sm=lambda v: np.convolve(np.pad(v,15,'edge'),ker,'valid')
            cx=sm(np.interp(ts,q[:,0],q[:,1])); cy=sm(np.interp(ts,q[:,0],q[:,2])); y0=np.clip(cy-215,0,1080-hh)
        else: cx=np.interp(ts,[258.3,260,261.7],[1010,1045,1180]); y0=np.full(n,227.)
        p=rd(C,a,n,''); raw=[]
        for k in range(n):
            d=p.stdout.read(1920*1080*3)
            f=np.frombuffer(d,np.uint8).reshape(1080,1920,3) if len(d)==1920*1080*3 else f
            z=1+.05*k/n; s=W/w*z; x=np.clip(cx[k]-w/z/2,0,1920-w/z); y=y0[k]+(hh-hh/z)*.4
            g=cv2.warpAffine(f,np.float32([[s,0,-x*s],[0,s,-y*s]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
            g=cv2.addWeighted(g,1.5,cv2.GaussianBlur(g,(0,0),2.2),-.5,0); raw.append(g)
        p=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-vf',look()+',format=bgr24','-f','rawvideo','/tmp/g.raw','-y'],stdin=subprocess.PIPE)
        for g in raw: p.stdin.write(g.tobytes())
        p.stdin.close(); p.wait(); G=np.memmap('/tmp/g.raw',np.uint8,'r').reshape(-1,H,W,3)
        for k in range(n):
            g=np.array(G[min(k,len(G)-1)]); t=ts[k]
            for s0,e0,tx in L:
                if s0<=t<e0:
                    big=isinstance(tx,tuple); j=int((t-s0)*FPS+.01)
                    if tx not in cards: cards[tx]=T(tx[1].replace('-','\u2013') if '-2' not in tx[1] or tx[1][0:3]!='210' else '210 TO \u22122',230 if len(tx[1])<7 else 190,0) if big else S.text_img(tx.split(),-1,'rig',88 if len(tx)!=19 else 92)
                    pop(g,cards[tx],1150 if h else 520,j)
            E.w(g)
        y=S.sound(C,a,b,True); r=int(.03*SR); env=np.ones(len(y),np.float32); env[:r]*=np.linspace(0,1,r); env[-r:]*=np.linspace(1,0,r)
        lv=np.percentile(np.sqrt(np.convolve(y.mean(1)**2,np.ones(4800)/4800,'same')),85)+1e-5; i=pos*SR//FPS; A[i:i+len(y)]+=np.tanh(y*np.clip(.13/lv,.35,3.5)*1.1)/1.1*env[:,None]; pos+=n
    # the punchline: what really happened
    bg=(cv2.GaussianBlur(grade(one(C,92.6,crop9(.43))),(0,0),24)*.34).astype(np.uint8)
    for k in range(96):
        f=bg.copy()
        if k>=5: pop(f,T('FINAL SCORE',120),660,k-5)
        if k>=17: pop(f,T('13\u201313',330,0),900,k-17)
        if k>=36: pop(f,lg(330),1165,k-36)
        E.w(f)
    y=S.sound(C,156.45,159.65,True); y=y*(.055/(np.sqrt((y**2).mean())+1e-5)); r=int(.05*SR); y[:r]*=np.linspace(0,1,r)[:,None]; i=pos*SR//FPS; A[i:i+len(y)]+=np.tanh(y)   # the real crowd, waiting
    for nm,fr,v in (('cinematic-drum-big.wav',pos+17,.5),('impact-heavy-firm.wav',pos+17,.6),('whoosh-fast-medium.wav',LEAD,.3)):
        y=S.sound('kit/sfx/'+nm); pk=int(np.argmax(np.abs(y).max(1))); i=fr*SR//FPS-pk; c=max(0,-i); y=y[c:]; i=max(i,0); m=min(len(y),len(A)-i); A[i:i+m]+=y[:m]*v
    E.p.stdin.close(); E.p.wait(); finish('/tmp/s.mp4',A[:E.n*SR//FPS],'score-predictions',cv)

def space():
    RAW='/home/claude/rawB.mp4'; n=int(cv2.VideoCapture(RAW).get(7)); END=66
    cv=cover(one(F+'29944.mp4',2.55,f'scale={W}:{H}:flags=lanczos,'),[('PERSONAL',170),('SPACE',195)],915,(640,860))
    E=Enc('/tmp/p.mp4'); [E.w(cv) for _ in range(LEAD)]
    p=subprocess.Popen(['ffmpeg','-v','error','-i',RAW,'-vf',look()+',format=bgr24','-f','rawvideo','-'],stdout=subprocess.PIPE); hook=S.text_img('NOT IN THIS BAND'.split(),3,'rig',120)
    for k in range(n):
        f=np.frombuffer(p.stdout.read(W*H*3),np.uint8).reshape(H,W,3).copy()
        if 4<=k<42: pop(f,hook,1225,k-4)
        E.w(f)
    bg=(cv2.GaussianBlur(f,(0,0),26)*.36).astype(np.uint8)
    for k in range(END):
        g=bg.copy(); pop(g,lg(700),800,k)
        if k>=8: pop(g,tag('ALMOST LEGENDARY',58,10),1080,k-8)
        E.w(g)
    A=np.zeros((E.n*SR//FPS,2),np.float32); b0=float(sys.argv[2]); y=S.sound('songs/my-brother-and-me-hook.m4a')[int(b0*SR):]; i=LEAD*SR//FPS; m=min(len(y),len(A)-i); A[i:i+m]=y[:m]; r=int(.5*SR); A[i+m-r:i+m]*=np.linspace(1,0,r)[:,None]
    print('song covers',(i+m)/SR,'of',len(A)/SR); E.p.stdin.close(); E.p.wait(); finish('/tmp/p.mp4',A,'personal-space',cv)
globals()[sys.argv[1]]()
